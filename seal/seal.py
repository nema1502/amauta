#!/usr/bin/env python3
"""Amauta seal (sello): the record that travels with every lesson.

A seal says which files make up a lesson, which curriculum objective it
covers, which cultural profile it was made from, which automatic auditors it
passed and which person approved exactly that content.

    python seal/seal.py create  examples/fractions/valle-ejemplo/manifest.json
    python seal/seal.py approve examples/fractions/valle-ejemplo/seal.json --role teacher
    python seal/seal.py verify  examples/fractions/valle-ejemplo/seal.json

`verify` reports two separate things:

  INTEGRITY    do the files, the profile and the approval still match what was
               sealed? A single changed byte breaks it.
  PUBLISHABLE  may this lesson go to students? It needs intact integrity,
               passed auditors, a person's approval of exactly this content, an
               approved profile, and nothing marked fictitious.

Format 0.1 is a traceability and integrity record, NOT a cryptographic
signature: anyone with write access to the repository can edit a seal and its
hashes together. Signing seals is on the roadmap.

Standard library only.
"""

import argparse
import datetime
import hashlib
import importlib.util
import json
import re
import shlex
import subprocess
import sys
from pathlib import Path

SEAL_VERSION = "0.1"
# Text files are hashed with line endings normalised to LF, so a seal made on
# Windows (where git may check files out with CRLF) still verifies on Linux.
TEXT_SUFFIXES = {".py", ".md", ".json", ".txt", ".yml", ".yaml", ".svg",
                 ".csv", ".html", ".css", ".js", ".toml"}
AUDIT_LINE = re.compile(r"(APROBADO|RECHAZADO): (\d+) errores?, (\d+) avisos?")
DEFAULT_AUDIT_TIMEOUT = 900   # seconds


# ---------------------------------------------------------------- helpers --
def sha256_file(path):
    data = Path(path).read_bytes()
    if Path(path).suffix.lower() in TEXT_SUFFIXES:
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def now_utc():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read_json(path):
    # utf-8-sig: Windows editors often save JSON with a BOM
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write_json(path, data):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def load_profile_validator():
    path = Path(__file__).resolve().parent.parent / "profiles" / "validate.py"
    spec = importlib.util.spec_from_file_location("amauta_profile_validate", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def lesson_digest(files, profile_sha):
    """One hash for the whole lesson: its files plus the profile it used.

    A person's approval is bound to this digest, so approving means approving
    exactly these files with exactly this profile.
    """
    h = hashlib.sha256()
    for entry in sorted(files, key=lambda e: e["path"]):
        h.update(f"file\0{entry['path']}\0{entry['sha256']}\n".encode("utf-8"))
    h.update(f"profile\0{profile_sha}\n".encode("utf-8"))
    return h.hexdigest()


def _rel(path):
    return str(path).replace("\\", "/")


# ----------------------------------------------------------------- audits --
def run_audit(audit, root):
    """Run one auditor command from `root` and record what happened."""
    tokens = shlex.split(audit["command"])
    if tokens and tokens[0] in ("python", "python3"):
        tokens[0] = sys.executable
    tool = next((t for t in tokens[1:] if t.endswith(".py")), None)
    tool_path = (root / tool) if tool else None
    try:
        proc = subprocess.run(
            tokens, cwd=root, capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=audit.get("timeout", DEFAULT_AUDIT_TIMEOUT))
        code, output = proc.returncode, (proc.stdout or "") + (proc.stderr or "")
    except (OSError, subprocess.TimeoutExpired) as exc:
        code, output = 1, f"could not run: {exc}"

    record = {
        "name": audit["name"],
        "command": audit["command"],
        "tool": tool,
        "tool_sha256": sha256_file(tool_path) if tool_path and tool_path.is_file() else None,
        "exit_code": code,
        "passed": code == 0,
        "ran_at": now_utc(),
    }
    found = AUDIT_LINE.search(output)
    if found:
        record["verdict"] = found.group(1)
        record["errors"] = int(found.group(2))
        record["warnings"] = int(found.group(3))
        record["summary"] = (f"{found.group(1)}: {found.group(2)} errores, "
                             f"{found.group(3)} avisos")
    else:
        lines = [l.strip() for l in output.splitlines() if l.strip()]
        record["summary"] = (lines[-1][:160] if lines else "no output")
    return record


# ----------------------------------------------------------------- create --
MANIFEST_TEXT = ("id", "title", "language", "format", "profile")


def create(manifest_path, out=None, skip_audits=False, log=print):
    manifest_path = Path(manifest_path).resolve()
    base = manifest_path.parent
    manifest = read_json(manifest_path)

    for key in MANIFEST_TEXT:
        if not (isinstance(manifest.get(key), str) and manifest[key].strip()):
            raise SystemExit(f"manifest: '{key}' is required")
    curriculum = manifest.get("curriculum")
    if not (isinstance(curriculum, dict) and all(
            isinstance(curriculum.get(k), str) and curriculum[k].strip()
            for k in ("objective_id", "objective", "source"))):
        raise SystemExit("manifest: 'curriculum' needs objective_id, objective and source")
    if not isinstance(manifest.get("files"), list) or not manifest["files"]:
        raise SystemExit("manifest: 'files' must list at least one lesson file")
    if not isinstance(manifest.get("sources"), list):
        raise SystemExit("manifest: 'sources' must be a list")
    if not isinstance(manifest.get("audits"), list):
        raise SystemExit("manifest: 'audits' must be a list")

    root_rel = manifest.get("root", ".")
    root = (base / root_rel).resolve()

    files = []
    for rel in manifest["files"]:
        path = base / rel
        if not path.is_file():
            raise SystemExit(f"manifest: file not found: {rel}")
        files.append({"path": _rel(rel), "sha256": sha256_file(path)})

    profile_path = base / manifest["profile"]
    if not profile_path.is_file():
        raise SystemExit(f"manifest: profile not found: {manifest['profile']}")
    profile = read_json(profile_path)
    result = load_profile_validator().validate(profile)
    if result.errors:
        raise SystemExit("the cultural profile is invalid:\n  " + "\n  ".join(result.errors))
    profile_sha = sha256_file(profile_path)

    audits = []
    for audit in manifest["audits"]:
        if skip_audits:
            log(f"  skipped audit: {audit['name']}")
            continue
        log(f"  running audit '{audit['name']}' ...")
        record = run_audit(audit, root)
        log(f"    {'passed' if record['passed'] else 'FAILED'}: {record['summary']}")
        audits.append(record)

    seal = {
        "seal_version": SEAL_VERSION,
        "fictitious": bool(manifest.get("fictitious")) or profile.get("fictitious") is True,
        "lesson": {
            "id": manifest["id"],
            "title": manifest["title"],
            "language": manifest["language"],
            "format": manifest["format"],
            "files": files,
            "digest": lesson_digest(files, profile_sha),
        },
        "curriculum": {k: curriculum[k] for k in ("objective_id", "objective", "source")},
        "sources": manifest["sources"],
        "cultural_profile": {
            "id": profile["id"],
            "version": profile["version"],
            "status": profile["status"],
            "fictitious": profile["fictitious"],
            "path": _rel(manifest["profile"]),
            "sha256": profile_sha,
        },
        "root": _rel(root_rel),
        "audits": audits,
        "approval": {"status": "pending"},
        "created_at": now_utc(),
    }
    out = Path(out).resolve() if out else base / "seal.json"
    write_json(out, seal)
    return out


# ------------------------------------------------------------------ check --
class Report:
    """Lines to print plus the two verdicts."""

    def __init__(self):
        self.lines = []        # (level, text); level: OK WARN FAIL BLOCK
        self.intact = True
        self.blockers = []

    def ok(self, text):
        self.lines.append(("OK", text))

    def warn(self, text):
        self.lines.append(("WARN", text))

    def fail(self, text):
        self.intact = False
        self.lines.append(("FAIL", text))

    def block(self, text):
        self.lines.append(("BLOCK", text))
        self.blockers.append(text)

    @property
    def publishable(self):
        return self.intact and not self.blockers


def structure_problems(seal):
    if not isinstance(seal, dict):
        return ["the seal must be a JSON object"]
    problems = []
    if seal.get("seal_version") != SEAL_VERSION:
        problems.append(f'seal_version must be "{SEAL_VERSION}"')
    if not isinstance(seal.get("fictitious"), bool):
        problems.append("fictitious must be true or false")

    def section(name, keys):
        value = seal.get(name)
        if not isinstance(value, dict):
            problems.append(f"{name} is missing")
            return {}
        for key in keys:
            if key not in value:
                problems.append(f"{name}.{key} is missing")
        return value

    lesson = section("lesson", ("id", "title", "files", "digest"))
    section("curriculum", ("objective_id", "objective", "source"))
    section("cultural_profile", ("id", "version", "status", "fictitious", "path", "sha256"))
    if not isinstance(lesson.get("files"), list) or not lesson.get("files"):
        problems.append("lesson.files must list at least one file")
    else:
        for entry in lesson["files"]:
            if not (isinstance(entry, dict) and "path" in entry and "sha256" in entry):
                problems.append("every lesson file needs path and sha256")
                break
    if not isinstance(seal.get("sources"), list):
        problems.append("sources must be a list")
    if not isinstance(seal.get("audits"), list):
        problems.append("audits must be a list")
    approval = seal.get("approval")
    if not (isinstance(approval, dict) and approval.get("status") in ("pending", "approved")):
        problems.append('approval.status must be "pending" or "approved"')
    return problems


def check(seal, base):
    """Verify a parsed seal against the files next to it."""
    r = Report()
    problems = structure_problems(seal)
    if problems:
        for p in problems:
            r.fail(f"structure: {p}")
        return r
    r.ok("structure is valid")

    root = (base / seal.get("root", ".")).resolve()
    lesson = seal["lesson"]

    for entry in lesson["files"]:
        path = base / entry["path"]
        if not path.is_file():
            r.fail(f"file {entry['path']}: missing")
        elif sha256_file(path) != entry["sha256"]:
            r.fail(f"file {entry['path']}: changed since it was sealed (hash differs)")
        else:
            r.ok(f"file {entry['path']}  sha256 {entry['sha256'][:12]}")

    cp = seal["cultural_profile"]
    profile_path = base / cp["path"]
    profile_sha = None
    if not profile_path.is_file():
        r.fail(f"profile {cp['path']}: missing")
    else:
        profile_sha = sha256_file(profile_path)
        if profile_sha != cp["sha256"]:
            r.fail(f"profile {cp['id']}: changed since it was sealed (hash differs)")
        else:
            data = read_json(profile_path)
            result = load_profile_validator().validate(data)
            tags = [data.get("status", "?")] + (["fictitious"] if data.get("fictitious") else [])
            if result.errors:
                for e in result.errors:
                    r.fail(f"profile {cp['id']}: {e}")
            else:
                r.ok(f"profile {cp['id']} v{data.get('version')} "
                     f"[{', '.join(tags)}]  hash matches and it validates")
            if data.get("status") != "approved":
                r.block(f'profile "{cp["id"]}" is {data.get("status")}, not approved')
            if data.get("fictitious") is True:
                r.block(f'profile "{cp["id"]}" is fictitious (a demo)')

    if profile_sha is not None:
        if lesson_digest(lesson["files"], cp["sha256"]) != lesson["digest"]:
            r.fail("lesson digest does not match its files and profile")
        else:
            r.ok("lesson digest matches")

    if seal["fictitious"]:
        r.block("the seal is marked fictitious (a demo)")

    for audit in seal["audits"]:
        name = audit.get("name", "?")
        summary = audit.get("summary", "")
        if audit.get("passed") is True:
            tool = audit.get("tool")
            tool_path = (root / tool) if tool else None
            if tool_path is None or not tool_path.is_file():
                r.warn(f"audit {name}: {summary}  (auditor file not found, cannot compare)")
            elif sha256_file(tool_path) != audit.get("tool_sha256"):
                r.warn(f"audit {name}: {summary}  (the auditor changed since; re-run it)")
            else:
                r.ok(f"audit {name}: {summary}  (auditor unchanged)")
        else:
            r.block(f"audit {name} did not pass: {summary}")
    if not seal["audits"]:
        r.block("no auditor ran on this lesson")

    approval = seal["approval"]
    if approval["status"] == "pending":
        r.block("no person has approved this content yet")
    else:
        who = approval.get("role", "?")
        if not (isinstance(approval.get("role"), str) and approval["role"].strip()
                and approval.get("approved_at")):
            r.fail("approval: needs a role and a date")
        elif approval.get("digest") != lesson["digest"]:
            r.fail("approval is stale: the content changed after it was approved")
        else:
            r.ok(f"approval: {who} on {approval['approved_at']} "
                 "(approved content = current content)")
    return r


def print_report(seal, report, path):
    print(f"Seal: {path}")
    if isinstance(seal, dict) and isinstance(seal.get("lesson"), dict):
        lesson = seal["lesson"]
        print(f"  lesson     {lesson.get('id')}  \"{lesson.get('title')}\"")
        curriculum = seal.get("curriculum", {})
        print(f"  objective  {curriculum.get('objective_id')}")
    print()
    for level, text in report.lines:
        print(f"  {level:<5}  {text}")
    print()
    print(f"INTEGRITY:    {'intact' if report.intact else 'BROKEN'}")
    if report.publishable:
        print("PUBLISHABLE:  yes")
    else:
        print("PUBLISHABLE:  no")
        for reason in report.blockers:
            print(f"  - {reason}")


# ---------------------------------------------------------------- approve --
def approve(seal_path, role, name=None, note=None):
    seal_path = Path(seal_path).resolve()
    seal = read_json(seal_path)
    report = check(seal, seal_path.parent)
    if not report.intact:
        print_report(seal, report, seal_path)
        raise SystemExit("\nrefusing to approve: the seal is not intact. "
                         "Re-create it with `seal.py create`.")
    failed = [a.get("name", "?") for a in seal["audits"] if a.get("passed") is not True]
    if failed or not seal["audits"]:
        raise SystemExit("refusing to approve: every auditor must pass first "
                         f"(not passed: {', '.join(failed) or 'none ran'})")
    if not role.strip():
        raise SystemExit("--role is required: say who is approving")
    approval = {
        "status": "approved",
        "role": role.strip(),
        "approved_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d"),
        "digest": seal["lesson"]["digest"],
    }
    if name:
        approval["name"] = name.strip()
    if note:
        approval["note"] = note.strip()
    seal["approval"] = approval
    write_json(seal_path, seal)
    return seal_path


# ------------------------------------------------------------------- main --
def main(argv=None):
    ap = argparse.ArgumentParser(description="Create, approve and verify Amauta seals")
    sub = ap.add_subparsers(dest="command", required=True)

    p = sub.add_parser("create", help="hash the lesson, run the auditors, write seal.json")
    p.add_argument("manifest")
    p.add_argument("--out", help="where to write the seal (default: next to the manifest)")
    p.add_argument("--skip-audits", action="store_true",
                   help="do not run the auditors (the seal cannot be approved)")

    p = sub.add_parser("approve", help="record that a person approved exactly this content")
    p.add_argument("seal")
    p.add_argument("--role", required=True, help="who approves, e.g. teacher")
    p.add_argument("--name", help="optional: their name, only if they agree to it")
    p.add_argument("--note", help="optional: a short note")

    p = sub.add_parser("verify", help="check a seal against the files next to it")
    p.add_argument("seal")
    p.add_argument("--production", action="store_true",
                   help="also exit 1 when the lesson is not publishable")

    args = ap.parse_args(argv)

    if args.command == "create":
        out = create(args.manifest, out=args.out, skip_audits=args.skip_audits)
        print(f"seal written: {out}")
        return 0
    if args.command == "approve":
        out = approve(args.seal, args.role, args.name, args.note)
        print(f"approval recorded in {out}")
        return 0

    seal_path = Path(args.seal).resolve()
    try:
        seal = read_json(seal_path)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"cannot read the seal: {exc}", file=sys.stderr)
        return 1
    report = check(seal, seal_path.parent)
    print_report(seal, report, args.seal)
    if not report.intact:
        return 1
    if args.production and not report.publishable:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

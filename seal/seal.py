#!/usr/bin/env python3
"""Amauta seal (sello): the record that travels with every lesson.

A seal says which files make up a lesson, which curriculum objective it covers,
which cultural profile it was made from, which model drafted it (if any), which
automatic auditors it passed and which person approved exactly that.

    python seal/seal.py create  examples/fractions/valle-ejemplo/manifest.json
    python seal/seal.py approve path/to/seal.json --role teacher \\
        --video lesson.mp4 --key ~/.ssh/id_ed25519 --signer teacher-1
    python seal/seal.py verify  path/to/seal.json --video lesson.mp4

`verify` reports two separate things:

  INTEGRITY    does everything still match what was sealed? The files, the
               profile, the record itself and, when signed, the signature.
  PUBLISHABLE  may this lesson go to students? It needs intact integrity, the
               required auditors passed by the same auditor code as yours, an
               approved profile with consent still in force, nothing marked
               fictitious, and an approval of exactly this record and video,
               signed by someone on your list of authorized reviewers.

The record hash catches casual or accidental edits; only the signature stops
someone who rewrites a seal on purpose. The list of authorized reviewers is
yours (`--signers`, by default `seal/allowed_signers`), never taken from the
seal. Verifying a seal runs none of its commands.

Standard library only; signatures use OpenSSH's `ssh-keygen -Y`.
"""

import argparse
import datetime
import hashlib
import importlib.util
import json
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SEAL_VERSION = "0.2"
SIGNING_NAMESPACE = "amauta-seal"
REPO = Path(__file__).resolve().parent.parent
AUDITOR_ROOT = REPO      # where your copy of the auditors lives
DEFAULT_SIGNERS = Path(__file__).resolve().parent / "allowed_signers"

# The auditors this repository ships, and which ones each format needs.
AUDITORS = {
    "script": "engine/auditor/auditar_guion.py",
    "numbers": "engine/auditor/auditar_numeros.py",
    "layout": "engine/auditor/auditar.py",
}
REQUIRED_AUDITS = {"vertical-capsule": ("script", "numbers", "layout")}
DEFAULT_REQUIRED = ("script", "numbers")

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


def canonical(value):
    """One byte string for one JSON value, identical on every machine."""
    return json.dumps(value, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":")).encode("utf-8")


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def content_of(seal):
    """What a person approves: the whole record except the approval itself."""
    return {k: v for k, v in seal.items()
            if k not in ("approval", "record_sha256")}


def record_digest(seal):
    return digest({k: v for k, v in seal.items() if k != "record_sha256"})


def signed_payload(seal, approval):
    stated = {k: v for k, v in approval.items() if k != "signature"}
    return canonical({"content": content_of(seal), "approval": stated})


def today_utc():
    return datetime.datetime.now(datetime.timezone.utc).date()


def now_utc():
    return datetime.datetime.now(datetime.timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")


def read_json(path):
    # utf-8-sig: Windows editors often save JSON with a BOM
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write_json(path, data):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def write_seal(path, seal):
    seal["record_sha256"] = record_digest(seal)
    write_json(path, seal)


def load_profile_validator():
    path = REPO / "profiles" / "validate.py"
    spec = importlib.util.spec_from_file_location("amauta_profile_validate", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _rel(path):
    return str(path).replace("\\", "/")


# ------------------------------------------------------------- signatures --
def _ssh_keygen(args, payload):
    return subprocess.run(["ssh-keygen", *args], input=payload,
                          capture_output=True)


def ssh_sign(payload, key):
    if shutil.which("ssh-keygen") is None:
        raise SystemExit("signing needs ssh-keygen (part of OpenSSH)")
    proc = _ssh_keygen(["-Y", "sign", "-f", str(key),
                        "-n", SIGNING_NAMESPACE], payload)
    if proc.returncode != 0 or b"BEGIN SSH SIGNATURE" not in proc.stdout:
        raise SystemExit("could not sign: "
                         + proc.stderr.decode(errors="replace").strip())
    return proc.stdout.decode("ascii").replace("\r\n", "\n")


def ssh_check(payload, signature, signer, signers):
    """'valid', 'unauthorized', 'invalid' or 'unavailable'."""
    if shutil.which("ssh-keygen") is None:
        return "unavailable"
    with tempfile.TemporaryDirectory() as tmp:
        sig = Path(tmp, "approval.sig")
        sig.write_bytes(signature.encode("utf-8"))
        matches = _ssh_keygen(["-Y", "check-novalidate",
                               "-n", SIGNING_NAMESPACE, "-s", str(sig)], payload)
        if matches.returncode != 0:
            return "invalid"
        if not Path(signers).is_file():
            return "unauthorized"
        allowed = _ssh_keygen(["-Y", "verify", "-f", str(signers),
                               "-I", signer, "-n", SIGNING_NAMESPACE,
                               "-s", str(sig)], payload)
        return "valid" if allowed.returncode == 0 else "unauthorized"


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


def _ai_record(ai):
    """Which model drafted the lesson, or None when a person wrote it."""
    if ai is None:
        return None
    if not (isinstance(ai, dict) and all(
            isinstance(ai.get(k), str) and ai[k].strip()
            for k in ("model", "tool"))):
        raise SystemExit("manifest: 'ai' needs the model and the tool used")
    record = {"model": ai["model"], "tool": ai["tool"]}
    if isinstance(ai.get("attempts"), int):
        record["attempts"] = ai["attempts"]
    if isinstance(ai.get("prompt_sha256"), str):
        record["prompt_sha256"] = ai["prompt_sha256"]
    return record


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
    ai = _ai_record(manifest.get("ai"))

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
    result = load_profile_validator().validate(profile, check_dates=False)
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
        },
        "curriculum": {k: curriculum[k] for k in ("objective_id", "objective", "source")},
        "sources": manifest["sources"],
        "ai": ai,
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
    write_seal(out, seal)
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


def _has_float(value):
    if isinstance(value, float):
        return True
    if isinstance(value, dict):
        return any(_has_float(v) for v in value.values())
    if isinstance(value, list):
        return any(_has_float(v) for v in value)
    return False


def structure_problems(seal):
    if not isinstance(seal, dict):
        return ["the seal must be a JSON object"]
    problems = []
    if seal.get("seal_version") != SEAL_VERSION:
        problems.append(f'seal_version must be "{SEAL_VERSION}"')
    if not isinstance(seal.get("fictitious"), bool):
        problems.append("fictitious must be true or false")
    if not isinstance(seal.get("record_sha256"), str):
        problems.append("record_sha256 is missing")
    if _has_float(seal):
        problems.append("numbers in a seal must be whole numbers")

    def section(name, keys):
        value = seal.get(name)
        if not isinstance(value, dict):
            problems.append(f"{name} is missing")
            return {}
        for key in keys:
            if key not in value:
                problems.append(f"{name}.{key} is missing")
        return value

    lesson = section("lesson", ("id", "title", "format", "files"))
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
    if not (isinstance(seal.get("audits"), list)
            and all(isinstance(a, dict) for a in seal.get("audits", []))):
        problems.append("audits must be a list of records")
    if seal.get("ai") is not None and not isinstance(seal.get("ai"), dict):
        problems.append("ai must be null or an object")
    approval = seal.get("approval")
    if not (isinstance(approval, dict) and approval.get("status") in ("pending", "approved")):
        problems.append('approval.status must be "pending" or "approved"')
    return problems


def _audit_problem(audit, ours, seal, base, root):
    """Why a passing audit does not count, or None."""
    tool = _rel(audit.get("tool") or "")
    if not tool.endswith(ours):
        return f"was not run with {ours}"
    if audit.get("tool_sha256") != sha256_file(AUDITOR_ROOT / ours):
        return "ran with a different auditor than yours: re-create the seal"
    if audit.get("verdict") != "APROBADO":
        return "left no verdict, so there is nothing to show it looked"
    try:
        tokens = shlex.split(audit.get("command", ""))
    except ValueError:
        return "has a command that cannot be read"
    after = tokens[tokens.index(audit["tool"]) + 1:] if audit["tool"] in tokens else []
    sealed = {(base / entry["path"]).resolve() for entry in seal["lesson"]["files"]}
    if not after or (root / after[0]).resolve() not in sealed:
        return "did not look at the sealed files"
    if audit["name"] in ("script", "layout"):
        profile = (base / seal["cultural_profile"]["path"]).resolve()
        given = after[after.index("--perfil") + 1:][:1] if "--perfil" in after else []
        if not given or (root / given[0]).resolve() != profile:
            return "did not check the avoid list of this lesson's profile"
    return None


def _check_audits(r, seal, base, root):
    for audit in seal["audits"]:
        name = audit.get("name", "?")
        summary = audit.get("summary", "")
        if audit.get("passed") is not True:
            r.block(f"audit {name} did not pass: {summary}")
            continue
        ours = AUDITORS.get(name)
        if ours is None:
            r.warn(f"audit {name}: {summary}  (not one of the standard auditors)")
            continue
        problem = _audit_problem(audit, ours, seal, base, root)
        if problem:
            r.block(f"audit {name} {problem}")
        else:
            r.ok(f"audit {name}: {summary}  (same auditor as yours)")
    present = {a.get("name") for a in seal["audits"]}
    format_name = seal["lesson"].get("format")
    for name in REQUIRED_AUDITS.get(format_name, DEFAULT_REQUIRED):
        if name not in present:
            r.block(f"the required '{name}' audit is missing")


def _check_approval(r, seal, signers, video, need_video):
    approval = seal["approval"]
    bound = approval.get("video") if isinstance(approval.get("video"), dict) else None
    if approval["status"] == "pending":
        r.block("no person has approved this content yet")
        return
    who = approval.get("role", "?")
    if not (isinstance(approval.get("role"), str) and approval["role"].strip()
            and approval.get("approved_at")):
        r.fail("approval: needs a role and a date")
    elif approval.get("digest") != digest(content_of(seal)):
        r.fail("approval is stale: the record changed after it was approved")
    else:
        r.ok(f"approval: {who} on {approval['approved_at']}")

    signature = approval.get("signature")
    signer = approval.get("signer")
    if not (signature and signer):
        r.block("the approval is not signed by an authorized reviewer")
    else:
        state = ssh_check(signed_payload(seal, approval), signature, signer, signers)
        if state == "valid":
            r.ok(f"signature: {signer} is on your list of reviewers")
        elif state == "invalid":
            r.fail("the signature does not match this record")
        elif state == "unauthorized":
            r.block(f'signed by "{signer}", who is not on your list of reviewers')
        else:
            r.block("cannot check the signature: ssh-keygen is not installed")

    if bound is None:
        if seal["lesson"].get("format") == "vertical-capsule":
            r.block("the approval does not name the video that was reviewed")
    elif video is None:
        missing = (f"video {bound.get('name')} was approved but not checked here "
                   "(add --video)")
        (r.block if need_video else r.warn)(missing)
    if video is not None:
        if bound is None:
            r.warn("no video was approved, so there is nothing to compare")
        elif not Path(video).is_file():
            r.fail(f"video not found: {video}")
        elif sha256_file(video) != bound.get("sha256"):
            r.fail("this is not the video that was approved")
        else:
            r.ok("video: the exact file that was approved")


def check(seal, base, signers=None, video=None, today=None, need_video=False):
    """Verify a parsed seal against the files next to it.

    With `need_video`, as before publishing, the approved file itself has to be
    checked: an approval of one video says nothing about another.
    """
    r = Report()
    problems = structure_problems(seal)
    if problems:
        for p in problems:
            r.fail(f"structure: {p}")
        return r
    r.ok("structure is valid")
    if seal["record_sha256"] != record_digest(seal):
        r.fail("the seal itself was edited after it was written")
    else:
        r.ok(f"seal record  sha256 {seal['record_sha256'][:12]}")

    for entry in seal["lesson"]["files"]:
        path = base / entry["path"]
        if not path.is_file():
            r.fail(f"file {entry['path']}: missing")
        elif sha256_file(path) != entry["sha256"]:
            r.fail(f"file {entry['path']}: changed since it was sealed (hash differs)")
        else:
            r.ok(f"file {entry['path']}  sha256 {entry['sha256'][:12]}")

    cp = seal["cultural_profile"]
    profile_path = base / cp["path"]
    if not profile_path.is_file():
        r.fail(f"profile {cp['path']}: missing")
    elif sha256_file(profile_path) != cp["sha256"]:
        r.fail(f"profile {cp['id']}: changed since it was sealed (hash differs)")
    else:
        validator = load_profile_validator()
        data = read_json(profile_path)
        result = validator.validate(data, check_dates=False)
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
        consent = validator.consent_problem(data, today or today_utc())
        if consent:
            r.block(f'profile "{cp["id"]}": {consent}')

    if seal["fictitious"]:
        r.block("the seal is marked fictitious (a demo)")
    _check_audits(r, seal, base, (base / seal.get("root", ".")).resolve())
    _check_approval(r, seal, signers or DEFAULT_SIGNERS, video, need_video)
    return r


def print_report(seal, report, path):
    print(f"Seal: {path}")
    if isinstance(seal, dict) and isinstance(seal.get("lesson"), dict):
        lesson = seal["lesson"]
        print(f"  lesson     {lesson.get('id')}  \"{lesson.get('title')}\"")
        curriculum = seal.get("curriculum") or {}
        print(f"  objective  {curriculum.get('objective_id')}")
        ai = seal.get("ai")
        if isinstance(ai, dict):
            print(f"  drafted by {ai.get('model')} with {ai.get('tool')}")
        else:
            print("  drafted by a person (no AI model recorded)")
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
def approve(seal_path, role, name=None, note=None, video=None, key=None,
            signer=None):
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
    if key and not (signer and signer.strip()):
        raise SystemExit("--signer is required with --key: your id on the list "
                         "of reviewers")
    approval = {
        "status": "approved",
        "role": role.strip(),
        "approved_at": today_utc().isoformat(),
        "digest": digest(content_of(seal)),
    }
    if name:
        approval["name"] = name.strip()
    if note:
        approval["note"] = note.strip()
    if video:
        if not Path(video).is_file():
            raise SystemExit(f"video not found: {video}")
        approval["video"] = {"name": Path(video).name,
                             "sha256": sha256_file(video)}
    if key:
        approval["signer"] = signer.strip()
        approval["signature"] = ssh_sign(signed_payload(seal, approval), key)
    seal["approval"] = approval
    write_seal(seal_path, seal)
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
    p.add_argument("--video", help="the video that was watched and approved")
    p.add_argument("--key", help="SSH private key that signs the approval")
    p.add_argument("--signer", help="your id on the list of authorized reviewers")

    p = sub.add_parser("verify", help="check a seal against the files next to it")
    p.add_argument("seal")
    p.add_argument("--video", help="also check this is the approved video")
    p.add_argument("--signers", help="your list of authorized reviewers "
                                     "(default: seal/allowed_signers)")
    p.add_argument("--production", action="store_true",
                   help="for a publishing step: needs --video for a video lesson "
                        "and exits 1 unless the lesson is publishable")

    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")

    if args.command == "create":
        out = create(args.manifest, out=args.out, skip_audits=args.skip_audits)
        print(f"seal written: {out}")
        return 0
    if args.command == "approve":
        out = approve(args.seal, args.role, args.name, args.note, args.video,
                      args.key, args.signer)
        print(f"approval recorded in {out}")
        if not args.key:
            print("unsigned: it will not be publishable until an authorized "
                  "reviewer signs it (--key and --signer)")
        return 0

    seal_path = Path(args.seal).resolve()
    try:
        seal = read_json(seal_path)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"cannot read the seal: {exc}", file=sys.stderr)
        return 1
    report = check(seal, seal_path.parent, signers=args.signers,
                   video=args.video, need_video=args.production)
    print_report(seal, report, args.seal)
    if not report.intact:
        return 1
    if args.production and not report.publishable:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

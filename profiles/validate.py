#!/usr/bin/env python3
"""Validate Amauta cultural profiles (format 0.1).

A cultural profile is a JSON file that a school or region keeps about its own
language, curriculum adaptations, places, festivals, crops and ways of
explaining. Teachers and community members write and review it; the lesson
agent only reads it. This script checks the structure and enforces the
governance rules: a profile can only be `approved` when a teacher AND a
community member have approved it, with a consent statement that says what it
covers and that has neither expired nor been withdrawn.

Standard library only.

    python profiles/validate.py profiles/valle-ejemplo/profile.json
    python profiles/validate.py profiles/              # every profile.json below
    python profiles/validate.py --require-approved profiles/my-school/profile.json

Exit code 1 if any profile has errors (or, with --require-approved, is not
approved). Warnings never change the exit code.
"""

import argparse
import datetime
import json
import re
import sys
from pathlib import Path

PROFILE_VERSION = "0.1"
STATUSES = ("draft", "in_review", "approved")
# Creative Commons licences cannot be revoked. A community that does not want
# that can keep its profile under its own terms, written in `license_terms`.
LICENSES = ("CC BY 4.0", "CC BY-SA 4.0", "CC0 1.0", "community-terms")
LANGUAGE_ROLES = ("instruction", "narration", "subtitles")
REVIEW_ROLES = ("teacher", "community_member", "community_authority",
                "language_speaker", "curriculum_specialist")
COMMUNITY_ROLES = ("community_member", "community_authority", "language_speaker")
DECISIONS = ("approved", "changes_requested", "commented")
SOURCE_TYPES = ("interview", "workshop", "document", "observation", "invented")

KNOWN_KEYS = {
    "profile_version", "id", "fictitious", "name", "summary", "version",
    "status", "license", "license_terms", "languages", "curriculum", "places",
    "festivals",
    "crops", "ways_of_explaining", "everyday_examples", "avoid", "consent",
    "sources", "review",
}

SLUG = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
LANG_CODE = re.compile(r"^[a-z]{2,3}(-[A-Za-z0-9]{2,8})*$")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE = re.compile(r"(?:\d[\s().-]?){9,}")


class Result:
    def __init__(self):
        self.errors = []
        self.warnings = []

    def error(self, where, message):
        self.errors.append(f"{where}: {message}" if where else message)

    def warn(self, where, message):
        self.warnings.append(f"{where}: {message}" if where else message)


def _is_text(value):
    return isinstance(value, str) and value.strip() != ""


def _valid_date(value):
    if not (isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value)):
        return False
    try:
        datetime.date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _text(r, obj, key, where=""):
    value = obj.get(key)
    if not _is_text(value):
        r.error(f"{where}{key}", "required, must be non-empty text")
        return None
    return value


def _list(r, obj, key, where="", minimum=0):
    value = obj.get(key)
    if not isinstance(value, list):
        r.error(f"{where}{key}", "required, must be a list")
        return []
    if len(value) < minimum:
        r.error(f"{where}{key}", f"needs at least {minimum} item(s)")
    return value


def _strings(value, path=""):
    """Every string in a JSON value, with its path."""
    if isinstance(value, str):
        yield path, value
    elif isinstance(value, dict):
        for k, v in value.items():
            yield from _strings(v, f"{path}.{k}" if path else k)
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from _strings(v, f"{path}[{i}]")


def _named_items(r, data, key):
    """places / festivals / crops: a list of objects that each have a name."""
    for i, item in enumerate(_list(r, data, key)):
        where = f"{key}[{i}]."
        if not isinstance(item, dict):
            r.error(f"{key}[{i}]", "must be an object")
            continue
        _text(r, item, "name", where)


def _latest_reviews(reviews):
    """The most recent valid review of each role (by date, then position)."""
    latest = {}
    for i, rv in enumerate(reviews):
        if not (isinstance(rv, dict) and rv.get("role") in REVIEW_ROLES
                and _valid_date(rv.get("date"))):
            continue
        order = (rv["date"], i)
        if rv["role"] not in latest or order > latest[rv["role"]][0]:
            latest[rv["role"]] = (order, rv)
    return {role: rv for role, (_, rv) in latest.items()}


def consent_problem(data, today=None):
    """Why the community's consent no longer holds, or None."""
    consent = data.get("consent") if isinstance(data, dict) else None
    if not isinstance(consent, dict):
        return None   # validate() reports the missing section
    today = today or datetime.date.today()
    withdrawn = consent.get("withdrawn")
    if withdrawn:
        return f"the community withdrew its consent on {withdrawn}"
    expires = consent.get("expires")
    if expires and _valid_date(expires) and datetime.date.fromisoformat(expires) < today:
        return f"the community's consent expired on {expires}"
    return None


def validate(data, today=None, check_dates=True):
    """Check a parsed profile. Returns a Result with errors and warnings.

    With check_dates=False, expiry and withdrawal are left to the caller (the
    seal reports them as reasons not to publish, not as a broken profile).
    """
    r = Result()
    if not isinstance(data, dict):
        r.error("", "the profile must be a JSON object")
        return r

    # --- identity -------------------------------------------------------
    if data.get("profile_version") != PROFILE_VERSION:
        r.error("profile_version", f'must be "{PROFILE_VERSION}"')
    pid = _text(r, data, "id")
    if pid and not SLUG.match(pid):
        r.error("id", "must be a slug: lowercase letters, digits and hyphens")
    if not isinstance(data.get("fictitious"), bool):
        r.error("fictitious", "required, must be true or false")
    _text(r, data, "name")
    if "summary" in data and not _is_text(data["summary"]):
        r.error("summary", "if present, must be non-empty text")
    version = _text(r, data, "version")
    if version and not SEMVER.match(version):
        r.error("version", "must look like 1.2.3")
    status = data.get("status")
    if status not in STATUSES:
        r.error("status", f"must be one of: {', '.join(STATUSES)}")
    if data.get("license") not in LICENSES:
        r.error("license", f"must be one of: {', '.join(LICENSES)}")
    if data.get("license") == "community-terms":
        _text(r, data, "license_terms")
    for key in data:
        if key not in KNOWN_KEYS and not key.startswith("x_"):
            r.warn(key, 'unknown field (use an "x_" prefix for your own fields)')

    # --- languages ------------------------------------------------------
    languages = _list(r, data, "languages", minimum=1)
    for i, lang in enumerate(languages):
        where = f"languages[{i}]."
        if not isinstance(lang, dict):
            r.error(f"languages[{i}]", "must be an object")
            continue
        code = _text(r, lang, "code", where)
        if code and not LANG_CODE.match(code):
            r.error(f"{where}code", "must be a language code such as es, qu or ay")
        _text(r, lang, "name", where)
        if lang.get("role") not in LANGUAGE_ROLES:
            r.error(f"{where}role", f"must be one of: {', '.join(LANGUAGE_ROLES)}")
    if languages and not any(isinstance(l, dict) and l.get("role") == "instruction"
                             for l in languages):
        r.error("languages", 'at least one language needs role "instruction"')

    # --- curriculum -----------------------------------------------------
    curriculum = data.get("curriculum")
    if not isinstance(curriculum, dict):
        r.error("curriculum", "required, must be an object")
    else:
        _text(r, curriculum, "level", "curriculum.")
        _text(r, curriculum, "framework", "curriculum.")

    # --- local knowledge ------------------------------------------------
    for key in ("places", "festivals", "crops"):
        _named_items(r, data, key)
    for i, line in enumerate(_list(r, data, "ways_of_explaining", minimum=1)):
        if not _is_text(line):
            r.error(f"ways_of_explaining[{i}]", "must be non-empty text")

    seen = set()
    for i, ex in enumerate(_list(r, data, "everyday_examples", minimum=1)):
        where = f"everyday_examples[{i}]."
        if not isinstance(ex, dict):
            r.error(f"everyday_examples[{i}]", "must be an object")
            continue
        ex_id = _text(r, ex, "id", where)
        if ex_id:
            if not SLUG.match(ex_id):
                r.error(f"{where}id", "must be a slug")
            if ex_id in seen:
                r.error(f"{where}id", f'duplicate id "{ex_id}"')
            seen.add(ex_id)
        tags = _list(r, ex, "tags", where, minimum=1)
        if not all(_is_text(t) for t in tags):
            r.error(f"{where}tags", "every tag must be non-empty text")
        _text(r, ex, "description", where)
        for k, v in ex.items():
            if isinstance(v, (dict, list)) and k != "tags":
                r.error(f"{where}{k}", "lesson fields must be plain text")

    # --- what the community asks to avoid --------------------------------
    for i, item in enumerate(_list(r, data, "avoid")):
        where = f"avoid[{i}]."
        if not isinstance(item, dict):
            r.error(f"avoid[{i}]", "must be an object")
            continue
        _text(r, item, "topic", where)
        _text(r, item, "reason", where)
        keywords = item.get("keywords", [])
        if not (isinstance(keywords, list) and all(_is_text(k) for k in keywords)):
            r.error(f"{where}keywords", "must be a list of non-empty words")

    # --- consent, sources, review ----------------------------------------
    consent = data.get("consent")
    consent_text = ""
    if not isinstance(consent, dict) or not isinstance(consent.get("statement"), str):
        r.error("consent", 'required, must be an object with a "statement" text')
    else:
        consent_text = consent["statement"].strip()
        for key in ("expires", "withdrawn"):
            value = consent.get(key, "")
            if value and not _valid_date(value):
                r.error(f"consent.{key}", "must be empty or a date written YYYY-MM-DD")

    sources = _list(r, data, "sources")
    real_sources = 0
    for i, src in enumerate(sources):
        where = f"sources[{i}]."
        if not isinstance(src, dict):
            r.error(f"sources[{i}]", "must be an object")
            continue
        if src.get("type") not in SOURCE_TYPES:
            r.error(f"{where}type", f"must be one of: {', '.join(SOURCE_TYPES)}")
        elif src["type"] != "invented":
            real_sources += 1
        _text(r, src, "description", where)

    reviews = _list(r, data, "review")
    for i, rv in enumerate(reviews):
        where = f"review[{i}]."
        if not isinstance(rv, dict):
            r.error(f"review[{i}]", "must be an object")
            continue
        if rv.get("role") not in REVIEW_ROLES:
            r.error(f"{where}role", f"must be one of: {', '.join(REVIEW_ROLES)}")
        if not _valid_date(rv.get("date")):
            r.error(f"{where}date", "must be a real date written YYYY-MM-DD")
        if rv.get("decision") not in DECISIONS:
            r.error(f"{where}decision", f"must be one of: {', '.join(DECISIONS)}")

    # --- governance: what each status requires ---------------------------
    fictitious = data.get("fictitious") is True
    if status in ("in_review", "approved"):
        if not consent_text:
            r.error("consent.statement",
                    f'a profile in "{status}" needs a statement of how the '
                    "community consented to publishing it")
        elif not _is_text(consent.get("scope")):
            r.error("consent.scope",
                    f'a profile in "{status}" needs to say what the consent '
                    "covers, for example school lessons only or open publication")
        if not sources:
            r.error("sources", f'a profile in "{status}" needs at least one source')
        elif not fictitious and real_sources == 0:
            r.error("sources", "a real profile cannot rest only on invented sources")
    if status == "approved":
        problem = consent_problem(data, today) if check_dates else None
        if problem:
            r.error("consent", problem)
        latest = _latest_reviews(reviews)
        blocking = sorted(role for role, rv in latest.items()
                          if rv.get("decision") == "changes_requested")
        if blocking:
            r.error("review", "changes are still requested by: " + ", ".join(blocking))
        approved_roles = {role for role, rv in latest.items()
                          if rv.get("decision") == "approved"}
        if "teacher" not in approved_roles:
            r.error("review", 'an "approved" profile needs an approval from a teacher')
        if not approved_roles & set(COMMUNITY_ROLES):
            r.error("review", 'an "approved" profile needs an approval from the community '
                    f"({', '.join(COMMUNITY_ROLES)})")

    # --- privacy ----------------------------------------------------------
    for path, text in _strings(data):
        if EMAIL.search(text):
            r.error(path, "contains an email address: profiles must not hold personal data")
        elif PHONE.search(text):
            r.warn(path, "looks like it contains a phone number")

    # --- warnings that matter to whoever uses the profile -----------------
    if status == "draft":
        r.warn("status", "draft: lessons must not be produced from this profile yet")
    if status == "in_review":
        r.warn("status", "in review: wait for approval before producing lessons")
    if fictitious:
        r.warn("fictitious", "demo profile: never use it for a real school")
    return r


def find_profiles(paths):
    files = []
    for p in map(Path, paths):
        files.extend(sorted(p.rglob("profile.json")) if p.is_dir() else [p])
    return files


def main(argv=None):
    ap = argparse.ArgumentParser(description="Validate Amauta cultural profiles")
    ap.add_argument("paths", nargs="+", help="profile.json files or folders")
    ap.add_argument("--require-approved", action="store_true",
                    help="also fail when a profile is not approved")
    args = ap.parse_args(argv)

    files = find_profiles(args.paths)
    if not files:
        print("no profile.json found", file=sys.stderr)
        return 1

    failed = False
    for path in files:
        try:
            # utf-8-sig: Windows editors often save JSON with a BOM
            data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"{path}\n  ERROR  cannot read it as JSON: {exc}")
            failed = True
            continue
        result = validate(data)
        info = data if isinstance(data, dict) else {}
        tags = [info.get("status", "?")]
        if info.get("fictitious") is True:
            tags.append("fictitious")
        print(f"{path}\n  {info.get('id', '?')} v{info.get('version', '?')} "
              f"[{', '.join(tags)}]")
        errors = list(result.errors)
        if args.require_approved and info.get("status") != "approved":
            errors.append('--require-approved: the status is not "approved"')
        for e in errors:
            print(f"  ERROR  {e}")
        for w in result.warnings:
            print(f"  WARN   {w}")
        if errors:
            failed = True
        else:
            print("  OK     valid")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

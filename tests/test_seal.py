import contextlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from helpers import approved_real_profile, load_module

seal_tool = load_module("amauta_seal", "seal/seal.py")

PASSING = "python -c \"print('-> APROBADO: 0 errores, 1 avisos')\""
FAILING = "python -c \"import sys; print('-> RECHAZADO: 2 errores, 0 avisos'); sys.exit(1)\""


def quiet(*_args, **_kwargs):
    pass


class SealCase(unittest.TestCase):
    """Builds a small lesson in a temp folder: a script, a profile, a manifest."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        (self.tmp / "lesson.py").write_text("print('lesson')\n", encoding="utf-8")
        (self.tmp / "script.md").write_text("# Script\n", encoding="utf-8")
        self.write_profile(approved_real_profile())

    def write_profile(self, profile):
        (self.tmp / "profile.json").write_text(
            json.dumps(profile, ensure_ascii=False), encoding="utf-8")

    def make_seal(self, audits=None, fictitious=False):
        manifest = {
            "id": "demo-lesson", "title": "Demo", "language": "es",
            "format": "vertical-capsule", "fictitious": fictitious,
            "profile": "profile.json", "root": ".",
            "curriculum": {"objective_id": "OBJ-1", "objective": "Learn it.", "source": "Test"},
            "sources": [],
            "files": ["lesson.py", "script.md"],
            "audits": [{"name": "layout", "command": PASSING}] if audits is None else audits,
        }
        (self.tmp / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        return seal_tool.create(self.tmp / "manifest.json", log=quiet)

    def check(self):
        seal = json.loads((self.tmp / "seal.json").read_text(encoding="utf-8"))
        return seal_tool.check(seal, self.tmp)


class CreateAndVerify(SealCase):
    def test_a_new_seal_is_intact_but_waits_for_a_person(self):
        self.make_seal()
        report = self.check()
        self.assertTrue(report.intact)
        self.assertFalse(report.publishable)
        self.assertTrue(any("no person has approved" in b for b in report.blockers))

    def test_approval_makes_a_real_lesson_publishable(self):
        path = self.make_seal()
        seal_tool.approve(path, role="teacher")
        report = self.check()
        self.assertTrue(report.intact, report.lines)
        self.assertTrue(report.publishable, report.blockers)

    def test_audit_results_are_recorded_from_the_real_run(self):
        self.make_seal()
        audit = json.loads((self.tmp / "seal.json").read_text(encoding="utf-8"))["audits"][0]
        self.assertTrue(audit["passed"])
        self.assertEqual((audit["errors"], audit["warnings"]), (0, 1))

    def test_fictitious_lessons_are_never_publishable(self):
        path = self.make_seal(fictitious=True)
        seal_tool.approve(path, role="teacher")
        report = self.check()
        self.assertTrue(report.intact)
        self.assertFalse(report.publishable)
        self.assertTrue(any("fictitious" in b for b in report.blockers))

    def test_a_draft_profile_blocks_publication(self):
        profile = approved_real_profile()
        profile["status"] = "draft"
        self.write_profile(profile)
        path = self.make_seal()
        seal_tool.approve(path, role="teacher")
        report = self.check()
        self.assertFalse(report.publishable)
        self.assertTrue(any("not approved" in b for b in report.blockers))

    def test_no_auditors_means_not_publishable(self):
        self.make_seal(audits=[])
        self.assertTrue(any("no auditor" in b for b in self.check().blockers))


class Tampering(SealCase):
    def test_changing_a_lesson_file_breaks_integrity(self):
        path = self.make_seal()
        seal_tool.approve(path, role="teacher")
        (self.tmp / "script.md").write_text("# Script\nsneaky edit\n", encoding="utf-8")
        report = self.check()
        self.assertFalse(report.intact)
        self.assertTrue(any("script.md" in text and "changed" in text
                            for level, text in report.lines if level == "FAIL"))

    def test_changing_the_profile_breaks_integrity(self):
        self.make_seal()
        profile = approved_real_profile()
        profile["name"] = "Otro nombre"
        self.write_profile(profile)
        self.assertFalse(self.check().intact)

    def test_a_deleted_file_breaks_integrity(self):
        self.make_seal()
        (self.tmp / "lesson.py").unlink()
        self.assertFalse(self.check().intact)

    def test_an_approval_for_other_content_is_stale(self):
        path = self.make_seal()
        seal_tool.approve(path, role="teacher")
        seal = json.loads(path.read_text(encoding="utf-8"))
        seal["approval"]["digest"] = "0" * 64
        path.write_text(json.dumps(seal), encoding="utf-8")
        report = self.check()
        self.assertFalse(report.intact)
        self.assertTrue(any("stale" in text for level, text in report.lines))

    def test_recreating_a_seal_resets_the_approval(self):
        path = self.make_seal()
        seal_tool.approve(path, role="teacher")
        (self.tmp / "script.md").write_text("# Script, revised\n", encoding="utf-8")
        self.make_seal()
        report = self.check()
        self.assertTrue(report.intact)
        self.assertFalse(report.publishable)

    def test_garbage_is_reported_not_crashed(self):
        report = seal_tool.check({"seal_version": "9"}, self.tmp)
        self.assertFalse(report.intact)


class Approval(SealCase):
    def test_cannot_approve_when_an_auditor_failed(self):
        path = self.make_seal(audits=[{"name": "layout", "command": FAILING}])
        with self.assertRaises(SystemExit):
            seal_tool.approve(path, role="teacher")

    def test_cannot_approve_without_a_role(self):
        path = self.make_seal()
        with self.assertRaises(SystemExit):
            seal_tool.approve(path, role="  ")

    def test_cannot_approve_a_tampered_lesson(self):
        path = self.make_seal()
        (self.tmp / "lesson.py").write_text("print('changed')\n", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit):
            seal_tool.approve(path, role="teacher")

    def test_a_name_is_optional_and_only_stored_when_given(self):
        path = self.make_seal()
        seal_tool.approve(path, role="teacher")
        approval = json.loads(path.read_text(encoding="utf-8"))["approval"]
        self.assertNotIn("name", approval)


class Hashing(unittest.TestCase):
    def test_line_endings_do_not_change_the_hash_of_text_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            lf, crlf = Path(tmp, "a.md"), Path(tmp, "b.md")
            lf.write_bytes(b"one\ntwo\n")
            crlf.write_bytes(b"one\r\ntwo\r\n")
            self.assertEqual(seal_tool.sha256_file(lf), seal_tool.sha256_file(crlf))

    def test_binary_files_are_hashed_as_they_are(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp, "a.bin"), Path(tmp, "b.bin")
            a.write_bytes(b"one\ntwo\n")
            b.write_bytes(b"one\r\ntwo\r\n")
            self.assertNotEqual(seal_tool.sha256_file(a), seal_tool.sha256_file(b))


if __name__ == "__main__":
    unittest.main()

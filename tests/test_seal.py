"""The seal: what it must catch, and what may never come out as publishable.

The auditors are stand-ins that only print a verdict, placed where the real
ones live inside a temporary folder, so the policy is tested without Manim.
"""

import contextlib
import datetime
import io
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from helpers import approved_real_profile, load_module

seal_tool = load_module("amauta_seal", "seal/seal.py")

PASSES = "print('-> APROBADO: 0 errores, 1 avisos')\n"
FAILS = ("import sys\nprint('-> RECHAZADO: 2 errores, 0 avisos')\n"
         "sys.exit(1)\n")
AUDITS = [
    {"name": "script", "command": "python engine/auditor/auditar_guion.py "
                                  "script.md --perfil profile.json"},
    {"name": "numbers", "command": "python engine/auditor/auditar_numeros.py "
                                   "script.md"},
    {"name": "layout", "command": "python engine/auditor/auditar.py lesson.py "
                                  "Scene --perfil profile.json"},
]
SSH = shutil.which("ssh-keygen")
needs_ssh = unittest.skipUnless(SSH, "signatures need ssh-keygen")


def quiet(*_args, **_kwargs):
    pass


def new_key(folder, name):
    path = folder / name
    subprocess.run([SSH, "-q", "-t", "ed25519", "-N", "", "-C", "test",
                    "-f", str(path)], check=True, capture_output=True)
    return path, Path(str(path) + ".pub").read_text(encoding="utf-8").strip()


class SealCase(unittest.TestCase):
    """A small lesson in a temp folder: files, profile, auditors, manifest."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        (self.tmp / "lesson.py").write_text("print('lesson')\n", encoding="utf-8")
        (self.tmp / "script.md").write_text("# Script\n", encoding="utf-8")
        self.video = self.tmp / "lesson.mp4"
        self.video.write_bytes(b"the exact frames a person watched")
        self.tools = self.tmp / "engine" / "auditor"
        self.tools.mkdir(parents=True)
        for name in seal_tool.AUDITORS.values():
            (self.tmp / name).write_text(PASSES, encoding="utf-8")
        self.addCleanup(setattr, seal_tool, "AUDITOR_ROOT", seal_tool.AUDITOR_ROOT)
        seal_tool.AUDITOR_ROOT = self.tmp
        self.signers = self.tmp / "allowed_signers"
        self.write_profile(approved_real_profile())

    def write_profile(self, profile):
        (self.tmp / "profile.json").write_text(
            json.dumps(profile, ensure_ascii=False), encoding="utf-8")

    def make_seal(self, audits=None, fictitious=False, **extra):
        manifest = {
            "id": "demo-lesson", "title": "Demo", "language": "es",
            "format": "vertical-capsule", "fictitious": fictitious,
            "profile": "profile.json", "root": ".",
            "curriculum": {"objective_id": "OBJ-1", "objective": "Learn it.",
                           "source": "Test"},
            "sources": [],
            "files": ["lesson.py", "script.md"],
            "audits": AUDITS if audits is None else audits,
        }
        manifest.update(extra)
        (self.tmp / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        return seal_tool.create(self.tmp / "manifest.json", log=quiet)

    def read(self):
        return json.loads((self.tmp / "seal.json").read_text(encoding="utf-8"))

    def check(self, seal=None, **options):
        options.setdefault("signers", self.signers)
        return seal_tool.check(seal or self.read(), self.tmp, **options)

    def assertBlocked(self, report, words):
        self.assertFalse(report.publishable)
        self.assertTrue(any(words in b for b in report.blockers),
                        f"no blocker says {words!r}: {report.blockers}")


class CreateAndVerify(SealCase):
    def test_a_new_seal_is_intact_but_waits_for_a_person(self):
        self.make_seal()
        report = self.check()
        self.assertTrue(report.intact, report.lines)
        self.assertBlocked(report, "no person has approved")

    def test_audit_results_are_recorded_from_the_real_run(self):
        self.make_seal()
        audit = self.read()["audits"][0]
        self.assertTrue(audit["passed"])
        self.assertEqual((audit["errors"], audit["warnings"]), (0, 1))

    def test_an_unsigned_approval_is_not_enough(self):
        path = self.make_seal()
        seal_tool.approve(path, role="teacher", video=self.video)
        report = self.check()
        self.assertTrue(report.intact, report.lines)
        self.assertBlocked(report, "not signed")

    def test_the_model_that_drafted_is_recorded(self):
        self.make_seal(ai={"model": "qwen3:4b", "tool": "studio/agent.py",
                           "attempts": 2, "prompt_sha256": "ab"})
        self.assertEqual(self.read()["ai"]["model"], "qwen3:4b")
        with self.assertRaises(SystemExit):
            self.make_seal(ai={"tool": "studio/agent.py"})


@needs_ssh
class SignedApprovals(SealCase):
    @classmethod
    def setUpClass(cls):
        cls.keys = Path(tempfile.mkdtemp())
        cls.addClassCleanup(shutil.rmtree, cls.keys, ignore_errors=True)
        cls.key, cls.public = new_key(cls.keys, "reviewer")
        cls.stranger, _ = new_key(cls.keys, "stranger")

    def setUp(self):
        super().setUp()
        self.signers.write_text(
            f'reviewer-1 namespaces="amauta-seal" {self.public}\n', encoding="utf-8")

    def approved(self, key=None, signer="reviewer-1", **options):
        path = self.make_seal(**options)
        seal_tool.approve(path, role="teacher", video=self.video,
                          key=key or self.key, signer=signer)
        return path

    def test_a_listed_reviewer_makes_a_real_lesson_publishable(self):
        self.approved()
        report = self.check(video=self.video)
        self.assertTrue(report.intact, report.lines)
        self.assertTrue(report.publishable, report.blockers)

    def test_a_key_that_is_not_on_the_list_does_not_count(self):
        self.approved(key=self.stranger)
        self.assertBlocked(self.check(), "not on your list")

    def test_no_list_of_reviewers_means_no_publication(self):
        self.approved()
        self.assertBlocked(self.check(signers=self.tmp / "nobody"), "not on your list")

    def test_fictitious_lessons_are_never_publishable(self):
        self.approved(fictitious=True)
        report = self.check()
        self.assertTrue(report.intact, report.lines)
        self.assertBlocked(report, "fictitious")

    def test_a_draft_profile_blocks_publication(self):
        profile = approved_real_profile()
        profile["status"] = "draft"
        self.write_profile(profile)
        self.approved()
        self.assertBlocked(self.check(), "not approved")

    def test_expired_consent_blocks_publication_later(self):
        self.approved()
        self.assertTrue(self.check().publishable)
        self.assertBlocked(self.check(today=datetime.date(2030, 1, 1)), "expired")

    def test_editing_who_approved_breaks_the_signature(self):
        self.approved()
        seal = self.read()
        seal["approval"]["role"] = "Ministry inspector"
        seal["record_sha256"] = seal_tool.record_digest(seal)   # a careful forger
        report = self.check(seal)
        self.assertFalse(report.intact)
        self.assertTrue(any("signature does not match" in t for _, t in report.lines))

    def test_publishing_needs_the_approved_video_itself(self):
        path = self.approved()
        verify = ["verify", str(path), "--signers", str(self.signers),
                  "--production"]
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(seal_tool.main(verify), 1)
            self.assertEqual(seal_tool.main(
                verify + ["--video", str(self.video)]), 0)

    def test_another_video_is_not_the_approved_one(self):
        self.approved()
        other = self.tmp / "other.mp4"
        other.write_bytes(b"something else")
        report = self.check(video=other)
        self.assertFalse(report.intact)

    def test_an_approval_without_the_video_is_not_enough(self):
        path = self.make_seal()
        seal_tool.approve(path, role="teacher", key=self.key, signer="reviewer-1")
        self.assertBlocked(self.check(), "does not name the video")


class Forgery(SealCase):
    """Edits a reviewer of this repository made to show the old seal trusted them."""

    def edited(self, change, recompute=False):
        path = self.make_seal()
        seal_tool.approve(path, role="teacher", video=self.video)
        seal = self.read()
        change(seal)
        if recompute:
            seal["record_sha256"] = seal_tool.record_digest(seal)
        return self.check(seal)

    def change_the_story(self, seal):
        seal["lesson"]["title"] = "Historia: otra cosa"
        seal["curriculum"]["objective_id"] = "OFICIAL-001"
        seal["approval"]["role"] = "Ministry of Education inspector"

    def test_editing_the_record_breaks_integrity(self):
        report = self.edited(self.change_the_story)
        self.assertFalse(report.intact)

    def test_recomputing_the_record_hash_leaves_the_approval_stale(self):
        report = self.edited(self.change_the_story, recompute=True)
        self.assertFalse(report.intact)
        self.assertTrue(any("stale" in t for _, t in report.lines))

    def test_hand_written_audits_and_approval_are_not_publishable(self):
        self.make_seal(audits=[])
        seal = self.read()
        seal["audits"] = [{"name": n, "passed": True, "summary": "APROBADO"}
                          for n in ("script", "numbers", "layout")]
        seal["approval"] = {"status": "approved", "role": "teacher",
                            "approved_at": "2026-01-01",
                            "digest": seal_tool.digest(seal_tool.content_of(seal))}
        seal["record_sha256"] = seal_tool.record_digest(seal)
        report = self.check(seal)
        self.assertBlocked(report, "was not run with")
        self.assertBlocked(report, "not signed")

    def test_an_auditor_that_did_not_look_at_the_lesson_does_not_count(self):
        audits = [dict(a) for a in AUDITS]
        audits[2]["command"] = "python engine/auditor/auditar.py --help"
        self.make_seal(audits=audits)
        self.assertBlocked(self.check(), "did not look at the sealed files")

    def test_an_auditor_that_skipped_the_avoid_list_does_not_count(self):
        audits = [dict(a) for a in AUDITS]
        audits[0]["command"] = "python engine/auditor/auditar_guion.py script.md"
        self.make_seal(audits=audits)
        self.assertBlocked(self.check(), "avoid list")

    def test_a_different_auditor_does_not_count(self):
        self.make_seal()
        (self.tmp / seal_tool.AUDITORS["layout"]).write_text(
            PASSES + "# changed\n", encoding="utf-8")
        self.assertBlocked(self.check(), "different auditor")

    def test_a_missing_required_audit_blocks(self):
        self.make_seal(audits=AUDITS[:2])
        self.assertBlocked(self.check(), "'layout' audit is missing")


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
        (self.tmp / seal_tool.AUDITORS["layout"]).write_text(FAILS, encoding="utf-8")
        path = self.make_seal()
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
        self.assertNotIn("name", self.read()["approval"])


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

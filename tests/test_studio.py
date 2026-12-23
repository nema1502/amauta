"""The capsule format and the lesson agent, without a model: answers are canned.

What matters here: a draft with wrong arithmetic or with something the community
asked to avoid goes back to the model, the profile never leaves the machine
unless someone says so, and nothing the agent writes can be approved as it is.
"""

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from helpers import ROOT, approved_real_profile, load_module, read_json

sys.path.insert(0, str(ROOT / "studio"))
import capsule  # noqa: E402

agent = load_module("amauta_agent", "studio/agent.py")
seal_tool = load_module("amauta_seal_for_studio", "seal/seal.py")

SAMPLE = read_json("studio/sample/lesson.json")
VALLE = ROOT / "profiles" / "valle-ejemplo" / "profile.json"


def quiet(*_args, **_kwargs):
    pass


def read_lesson(folder):
    return json.loads((folder / "lesson.json").read_text(encoding="utf-8"))


def answer(change=None):
    """What a model would send: the hand-written sample, maybe damaged."""
    lesson = copy.deepcopy(SAMPLE)
    if change:
        change(lesson)
    return json.dumps(lesson, ensure_ascii=False)


def wrong_sum(lesson):
    lesson["beats"][1]["below"] = "4 + 4 + 4 = 13"


def avoided_word(lesson):
    lesson["beats"][0]["key"] = "Es un ritual de todos."


class Capsule(unittest.TestCase):
    def test_the_sample_is_valid(self):
        self.assertEqual(capsule.validate(SAMPLE), [])

    def test_five_moments_in_order(self):
        lesson = copy.deepcopy(SAMPLE)
        del lesson["beats"][3]
        self.assertIn("los momentos deben ser exactamente",
                      capsule.validate(lesson)[0])

    def test_text_that_would_not_fit_is_rejected(self):
        lesson = copy.deepcopy(SAMPLE)
        lesson["beats"][0]["lines"] = ["a" * (capsule.MAX_LINE + 1)]
        self.assertIn("caracteres", capsule.validate(lesson)[0])
        lesson["beats"][0]["lines"] = ["muchas palabras juntas " * 2,
                                       "y otras tantas de nuevo " * 2]
        self.assertIn("demasiado texto", capsule.validate(lesson)[0])

    def test_the_pause_asks_a_question(self):
        lesson = copy.deepcopy(SAMPLE)
        lesson["beats"][3]["lines"] = ["Son veinte papas."]
        self.assertIn("pregunta", capsule.validate(lesson)[0])

    def test_a_drawing_cannot_shade_more_parts_than_it_has(self):
        lesson = copy.deepcopy(SAMPLE)
        lesson["beats"][0]["visual"] = {"type": "pie", "parts": 4, "shaded": 5}
        self.assertIn("es mayor", capsule.validate(lesson)[0])

    def test_rows_never_split_an_equation(self):
        rows = capsule.wrap("Entonces sumamos 1/4 + 1/4 = 2/4 de torta")
        self.assertEqual(len(rows), 2)
        self.assertTrue(any("1/4 + 1/4 = 2/4" in row for row in rows), rows)

    def test_nothing_gives_the_answer_away(self):
        lesson = copy.deepcopy(SAMPLE)
        lesson["beats"][3]["below"] = "Son veinte papas."
        self.assertNotIn("Son veinte papas.", capsule.screen_text(lesson))
        script = [shows for _, _, _, shows in capsule.timeline(lesson)]
        self.assertFalse(any("veinte" in shows for shows in script))
        self.assertEqual(capsule.clean(lesson)["beats"][3]["below"], "")

    def test_the_prompt_example_is_a_valid_capsule(self):
        self.assertEqual(capsule.validate(agent.style_example()), [])

    def test_clean_drops_what_the_format_does_not_define(self):
        lesson = copy.deepcopy(SAMPLE)
        lesson["beats"][0]["voice"] = "unreviewed narration"
        lesson["beats"][3]["key"] = "5 × 4 = 20"    # would give it away
        kept = capsule.clean(lesson)
        self.assertNotIn("voice", kept["beats"][0])
        self.assertEqual(kept["beats"][3]["key"], "")


class Agent(unittest.TestCase):
    def setUp(self):
        drafts = ROOT / "drafts"       # ignored by git; same drive as the repo
        drafts.mkdir(exist_ok=True)
        folder = tempfile.TemporaryDirectory(dir=drafts)
        self.addCleanup(folder.cleanup)
        self.tmp = Path(folder.name)

    def args(self, *extra, profile=VALLE):
        return agent.parse_args([
            "--profile", str(profile), "--objective-id", "OBJ-1",
            "--objective", "Multiplicar como sumar grupos iguales.",
            "--source", "Referencia de prueba.",
            "--out", str(self.tmp / "draft"), *extra])

    def draft(self, *answers, extra=()):
        with mock.patch.object(agent, "call_model",
                               side_effect=list(answers)) as model:
            ok, out, attempts = agent.draft(self.args(*extra), log=quiet)
        return ok, out, attempts, model

    def test_what_fails_goes_back_to_the_model(self):
        ok, out, attempts, model = self.draft(
            answer(wrong_sum), answer(avoided_word), answer())
        self.assertTrue(ok)
        self.assertEqual(model.call_count, 3)
        self.assertEqual(len(attempts[0]["problems"]), 1, attempts[0])
        self.assertIn("13", attempts[0]["problems"][0])
        self.assertIn("ritual", attempts[1]["problems"][0])
        self.assertEqual(attempts[2]["problems"], [])
        # the rejected answers stay on record
        record = json.loads((out / "run.json").read_text(encoding="utf-8"))
        self.assertEqual(len(record["attempts"]), 3)

    def test_nothing_is_written_when_no_answer_passes(self):
        ok, out, attempts, _ = self.draft(*[answer(wrong_sum)] * 2,
                                          extra=("--repairs", "1"))
        self.assertFalse(ok)
        self.assertEqual(len(attempts), 2)
        self.assertFalse((out / "lesson.json").exists())
        self.assertFalse((out / "manifest.json").exists())

    def test_a_draft_cannot_be_approved_as_it_comes(self):
        _, out, _, _ = self.draft(answer())
        script = (out / "script.md").read_text(encoding="utf-8")
        self.assertIn("Borrador sin revisar", script)
        # the seven questions wait for a person
        audit = subprocess.run(
            [sys.executable, str(ROOT / "engine/auditor/auditar_guion.py"),
             str(out / "script.md"), "--perfil", str(VALLE)],
            capture_output=True)
        self.assertEqual(audit.returncode, 1)
        sealed = seal_tool.create(out / "manifest.json", skip_audits=True,
                                  log=quiet)
        record = json.loads(sealed.read_text(encoding="utf-8"))
        self.assertTrue(read_lesson(out)["draft"])   # stamps the video
        self.assertEqual(record["ai"]["model"], agent.DEFAULT_MODEL)
        self.assertTrue(record["fictitious"])
        with self.assertRaises(SystemExit):
            seal_tool.approve(sealed, "teacher")

    def test_the_manifest_asks_for_every_standard_auditor(self):
        _, out, _, _ = self.draft(answer())
        manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
        commands = {a["name"]: a["command"] for a in manifest["audits"]}
        self.assertEqual(set(commands), set(seal_tool.AUDITORS))
        for name in ("script", "layout"):
            self.assertIn("--perfil", commands[name])
        for listed in manifest["files"]:
            self.assertTrue((out / listed).is_file(), listed)

    def test_the_profile_stays_on_this_machine(self):
        with mock.patch.object(agent, "call_model") as model:
            with self.assertRaises(agent.Stop):
                agent.draft(self.args("--url", "https://api.example.com/v1"),
                            log=quiet)
        model.assert_not_called()

    def test_what_counts_as_local(self):
        for url in ("http://localhost:11434/v1", "http://127.0.0.1:8080/v1",
                    "http://[::1]:8080/v1", "http://192.168.1.20:11434/v1",
                    "http://ollama:11434/v1"):
            self.assertTrue(agent.is_local(url), url)
        for url in ("https://api.example.com/v1", "http://8.8.8.8/v1",
                    "api.example.com/v1"):
            self.assertFalse(agent.is_local(url), url)

    def test_refuses_a_profile_that_is_not_approved_or_lost_consent(self):
        unreviewed = approved_real_profile()
        unreviewed["status"] = "in_review"
        withdrawn = approved_real_profile()
        withdrawn["consent"]["withdrawn"] = "2026-06-01"
        for profile in (unreviewed, withdrawn):
            path = self.tmp / "profile.json"
            path.write_text(json.dumps(profile), encoding="utf-8")
            with mock.patch.object(agent, "call_model") as model:
                with self.assertRaises(agent.Stop):
                    agent.draft(self.args(profile=path), log=quiet)
            model.assert_not_called()


if __name__ == "__main__":
    unittest.main()

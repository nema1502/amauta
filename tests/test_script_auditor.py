import tempfile
import unittest
from pathlib import Path

from helpers import ROOT, load_module

auditor = load_module("amauta_script_auditor", "engine/auditor/auditar_guion.py")

QUESTIONS = [
    "¿Cubre un objetivo del currículo, citado con su referencia?",
    "¿Parte de algo que el estudiante ya vive? (el ancla)",
    "¿Habla desde el perfil cultural? (idioma, lugares, formas de explicar)",
    "¿Respeta lo que el perfil pide evitar?",
    "¿Cada dato y cada imagen tiene fuente y licencia?",
    "¿Tiene una pausa para comprobar que entendieron?",
    "¿Se entiende sin sonido y en una pantalla pequeña? (accesibilidad)",
]
REASON = "Una explicación suficientemente larga para que cuente como porqué."


def script(body="Texto de la lección.", verdicts=None, reasons=None):
    verdicts = verdicts or ["SÍ"] * 7
    reasons = reasons or [REASON] * 7
    rows = "\n".join(f"| {i + 1} | {q} | {v} | {r} |"
                     for i, (q, v, r) in enumerate(zip(QUESTIONS, verdicts, reasons)))
    return (f"# Guion\n\n{body}\n\n## Lista de revisión (7 preguntas)\n\n"
            f"| # | Pregunta | Veredicto | Por qué |\n|---|---|---|---|\n{rows}\n")


class ScriptAuditor(unittest.TestCase):
    def audit(self, text, profile=None):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "guion.md")
            path.write_text(text, encoding="utf-8")
            return auditor.auditar(path, profile)

    def test_a_complete_checklist_passes(self):
        errors, warnings = self.audit(script())
        self.assertEqual((errors, warnings), ([], []))

    def test_missing_checklist_fails(self):
        errors, _ = self.audit("# Guion\n\nSolo texto.\n")
        self.assertTrue(any("falta la sección" in e for e in errors))

    def test_an_unanswered_question_fails(self):
        # a question is unanswered when its row is simply not there
        rows = [l for l in script().splitlines() if QUESTIONS[5] not in l]
        errors, _ = self.audit("\n".join(rows))
        self.assertTrue(any("no está respondida" in e and "6 ·" in e for e in errors))

    def test_rows_are_identified_by_their_number(self):
        # renaming a question does not unanswer it: the row number is what counts
        text = script().replace(QUESTIONS[5], "La pausa, dicho de otra manera")
        errors, _ = self.audit(text)
        self.assertEqual(errors, [])

    def test_a_no_blocks_the_lesson(self):
        errors, _ = self.audit(script(verdicts=["SÍ", "SÍ", "NO", "SÍ", "SÍ", "SÍ", "SÍ"]))
        self.assertTrue(any("tiene un NO" in e for e in errors))

    def test_dudoso_is_a_warning_for_a_person_to_decide(self):
        errors, warnings = self.audit(script(verdicts=["SÍ"] * 5 + ["DUDOSO", "SÍ"]))
        self.assertEqual(errors, [])
        self.assertTrue(any("DUDOSO" in w for w in warnings))

    def test_a_verdict_without_a_reason_fails(self):
        reasons = [REASON] * 7
        reasons[1] = "Sí."
        errors, _ = self.audit(script(reasons=reasons))
        self.assertTrue(any("no explica por qué" in e for e in errors))

    def test_a_missing_verdict_fails(self):
        errors, _ = self.audit(script(verdicts=["SÍ"] * 3 + ["quizá"] + ["SÍ"] * 3))
        self.assertTrue(any("no tiene veredicto" in e for e in errors))

    def test_bold_verdicts_are_accepted(self):
        errors, _ = self.audit(script(verdicts=["**SÍ**"] * 7))
        self.assertEqual(errors, [])

    def test_questions_three_and_four_are_not_mixed_up(self):
        # both mention the profile; row numbers tell them apart
        verdicts = ["SÍ", "SÍ", "SÍ", "NO", "SÍ", "SÍ", "SÍ"]
        errors, _ = self.audit(script(verdicts=verdicts))
        self.assertTrue(any("4 ·" in e and "tiene un NO" in e for e in errors))
        self.assertFalse(any("3 ·" in e for e in errors))


class AgainstTheProfile(unittest.TestCase):
    PROFILE = str(ROOT / "profiles" / "valle-ejemplo" / "profile.json")

    def audit(self, body):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "guion.md")
            path.write_text(script(body=body), encoding="utf-8")
            return auditor.auditar(path, self.PROFILE)

    def test_a_clean_script_passes(self):
        errors, _ = self.audit("Se reparte una torta entre cuatro familias.")
        self.assertEqual(errors, [])

    def test_something_the_community_asked_to_avoid_fails(self):
        errors, _ = self.audit("La torta se lleva a la ceremonia del pueblo.")
        self.assertTrue(any("ceremonia" in e and "evitar" in e for e in errors))

    def test_matching_is_by_word_start_and_ignores_accents_and_case(self):
        errors, _ = self.audit("Las CEREMONIAS son importantes.")
        self.assertTrue(any("ceremonia" in e for e in errors))

    def test_the_checklist_itself_may_mention_what_is_avoided(self):
        # question 4 explains the answer with the very word it is checking
        reasons = [REASON] * 7
        reasons[3] = "No aparece ninguna ceremonia ni ritual en el guion."
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "guion.md")
            path.write_text(script(reasons=reasons), encoding="utf-8")
            errors, _ = auditor.auditar(path, self.PROFILE)
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()

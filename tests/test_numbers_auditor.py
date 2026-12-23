"""The numbers auditor: it must catch false equalities and never accuse in vain."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from helpers import ROOT, load_module

numbers = load_module("numbers_auditor", "engine/auditor/auditar_numeros.py")

TRUE = [
    "1/4 + 1/4 = 2/4",
    "2/4 = 1/2",
    "«4/8 = 1/2»",
    "3 × 4 = 12",
    "12 : 4 = 3",
    "12 ÷ 4 = 3",
    "2 + 3 × 4 = 14",
    "1 1/2 = 3/2",
    "1½ = 3/2",
    "50 % = 1/2",
    "0,5 = 1/2",
    "1.000 = 10 × 100",
    "1/4 de 8 = 2",
    "25 % de 8 = 2",
    "1/2 = 2/4 = 4/8",
    "1/3 ≠ 1/4",
    "Respuesta: 4/8 = 1/2.",
]

FALSE = [
    "1/4 + 1/4 = 2/8",
    "2/4 = 1/4",
    "3 × 4 = 7",
    "1/2 = 2/4 = 3/4",
    "1/3 ≠ 2/6",
    "La respuesta es 4/8 = 1/4",
    "1/0 = 1",
]

# Statements it must not judge: something next to them changes their meaning.
UNSURE = [
    "La mitad de 8 = 4",
    "x + 2 = 5",
    "1/4 y 1/4 = 2/4",
    "(2 + 3) × 4 = 20",
    "2 = 1 + n",
    "3x = 12",
    "__/8 = 1/2",
    "1/2 = 1/4 más 1/4",
]

SILENT = [
    "¿2/4 = 1/2?",
    "¿Cuántos octavos son 1/2?",
    "4 partes IGUALES",
    "Somos 4 familias.",
]


class Lines(unittest.TestCase):
    def test_true_equalities_pass_and_are_counted(self):
        for line in TRUE:
            with self.subTest(line=line):
                errors, warnings, checked = numbers.revisar_linea(line)
                self.assertEqual((errors, warnings, checked), ([], [], 1))

    def test_false_equalities_are_errors(self):
        for line in FALSE:
            with self.subTest(line=line):
                errors, _, _ = numbers.revisar_linea(line)
                self.assertEqual(len(errors), 1, errors)

    def test_ambiguous_statements_warn_and_never_fail(self):
        for line in UNSURE:
            with self.subTest(line=line):
                errors, warnings, checked = numbers.revisar_linea(line)
                self.assertEqual(errors, [])
                self.assertEqual(checked, 0)
                self.assertTrue(warnings, "it should ask a person to look")

    def test_questions_and_plain_text_are_left_alone(self):
        for line in SILENT:
            with self.subTest(line=line):
                self.assertEqual(numbers.revisar_linea(line), ([], [], 0))


SCRIPT = """# Guion

| Segundo | En pantalla |
|---|---|
| 1,0 | «1/4 + 1/4 = 2/4» |
| 2,0 | «2/4 = 1/2» |

## Lista de revisión (7 preguntas)

| # | Pregunta | Veredicto | Por qué |
|---|---|---|---|
| 1 | x | SÍ | aquí escribe quien revisa: 1 = 2 no cuenta |
"""


class Files(unittest.TestCase):
    def run_auditor(self, name, content):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / name
            path.write_text(content, encoding="utf-8")
            return subprocess.run(
                [sys.executable, str(ROOT / "engine/auditor/auditar_numeros.py"),
                 str(path)],
                capture_output=True, text=True, encoding="utf-8",
                errors="replace")

    def test_a_script_is_checked_without_its_review_checklist(self):
        result = self.run_auditor("script.md", SCRIPT)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("2 igualdades comprobadas", result.stdout)
        self.assertIn("-> APROBADO: 0 errores, 0 avisos", result.stdout)

    def test_a_false_equality_fails_the_audit(self):
        result = self.run_auditor("script.md",
                                  SCRIPT.replace("2/4 = 1/2", "2/4 = 1/3"))
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("-> RECHAZADO: 1 errores, 0 avisos", result.stdout)

    def test_lessons_in_json_are_checked_too(self):
        result = self.run_auditor("lesson.json",
                                  '{"beats": [{"key": "3 + 3 = 7"}]}')
        self.assertEqual(result.returncode, 1, result.stdout)

    def test_the_example_scripts_have_no_false_equality(self):
        for variant in ("valle-ejemplo", "puerto-ejemplo"):
            with self.subTest(variant=variant):
                errors, _, checked = numbers.auditar(
                    ROOT / "examples/fractions" / variant / "script.md")
                self.assertEqual(errors, [])
                self.assertGreaterEqual(checked, 3)


if __name__ == "__main__":
    unittest.main()

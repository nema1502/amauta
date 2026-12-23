"""The demo page checks seals in the browser with its own code (web/app.js).
It must reach the same answer as seal.py on every example. Skipped without node.
"""

import json
import shutil
import subprocess
import unittest

from helpers import ROOT, load_module

seal_tool = load_module("amauta_seal_for_web", "seal/seal.py")
NODE = shutil.which("node")
needs_node = unittest.skipUnless(NODE, "node is not installed")

SCRIPT = """
const fs = require("fs");
const path = require("path");
const app = require(path.resolve(process.argv[1]));
const sealPath = path.resolve(process.argv[2]);
const read = (p) => app.decode(fs.readFileSync(p));
const contents = { "seal.json": read(sealPath) };
const seal = JSON.parse(contents["seal.json"]);
for (const entry of [...seal.lesson.files, seal.cultural_profile]) {
  contents[entry.path] = read(path.join(path.dirname(sealPath), entry.path));
}
const tamper = process.argv[3];
if (tamper) contents[tamper] += "x";
app.inspect(contents).then((result) => console.log(JSON.stringify(result)));
"""


@needs_node
class BrowserSealCheck(unittest.TestCase):
    seals = sorted((ROOT / "examples").rglob("seal.json"))

    def inspect(self, seal, tamper=""):
        out = subprocess.run(
            [NODE, "-e", SCRIPT, str(ROOT / "web" / "app.js"), str(seal), tamper],
            capture_output=True, text=True, encoding="utf-8", check=True)
        return json.loads(out.stdout)

    def test_every_example_is_intact_as_in_python(self):
        self.assertEqual(len(self.seals), 3)
        for seal in self.seals:
            data = json.loads(seal.read_text(encoding="utf-8"))
            self.assertTrue(seal_tool.check(data, seal.parent).intact, seal)
            result = self.inspect(seal)
            self.assertTrue(result["intact"], (seal, result["lines"]))

    def test_one_extra_letter_breaks_it(self):
        for seal in self.seals:
            data = json.loads(seal.read_text(encoding="utf-8"))
            last = data["lesson"]["files"][-1]["path"]
            self.assertFalse(self.inspect(seal, last)["intact"], seal)

if __name__ == "__main__":
    unittest.main()

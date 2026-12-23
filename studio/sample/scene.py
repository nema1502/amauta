"""Scene for the sample capsule in this folder, written by hand (no AI)."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / ".."))

from manim import Scene  # noqa: E402

import capsule_scene  # noqa: E402

LESSON = capsule_scene.load(HERE / "lesson.json")
DURACION_TOTAL = capsule_scene.duration(LESSON)


class Capsule(Scene):
    def construct(self):
        capsule_scene.play(self, LESSON)

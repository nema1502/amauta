"""Turns a capsule (see capsule.py) into a vertical video with Manim.

The screen has fixed zones, so any valid capsule stays inside the safe area:
a label at the top, up to two lines under it, the drawing in the middle and the
takeaway below. The layout auditor runs on every scene that uses this file.

Each capsule folder has a small `scene.py` that calls `load()` and `play()`:

    python engine/auditor/auditar.py drafts/my-lesson/scene.py Capsule
    python -m manim render drafts/my-lesson/scene.py Capsule
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "engine"))
sys.path.insert(0, str(HERE))

from manim import *  # noqa: E402,F403

import capsule  # noqa: E402
from comun.estilo import (  # noqa: E402
    AMARILLO, BLANCO, GRIS, VERDE, barra_progreso, configurar_vertical, firma,
    marca_agua, pastilla, texto,
)

FONDO = "#0C0A1A"
TEAL = "#5EE7DF"
ON = "#14A39A"            # highlighted slices and dots
OFF = "#3A3556"           # the rest of the whole
BREAD = "#E8B04A"
CRUST = "#B9781A"

LABEL_Y = 5.9
LINES_Y = 4.1
DRAWING = np.array([0.0, 0.6, 0.0])
BELOW_Y = -3.0
KEY_Y = -4.5
STAMP_Y = -5.8

configurar_vertical(FONDO)

duration = capsule.duration


def load(path):
    lesson = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    problems = capsule.validate(lesson)
    if problems:
        raise ValueError("invalid capsule:\n  " + "\n  ".join(problems))
    return lesson


def stack(lines, size, color=BLANCO):
    """Each line, wrapped to rows that fit, one under another."""
    return VGroup(*[texto(row, tamano=size, color=color)
                    for line in lines
                    for row in capsule.wrap(line)]).arrange(DOWN, buff=0.18)


def pie(parts, shaded, radius, center):
    step = TAU / parts
    return VGroup(*[
        Sector(radius=radius, angle=step, start_angle=PI / 2 - (k + 1) * step,
               arc_center=center, fill_color=ON if k < shaded else OFF,
               fill_opacity=0.95 if k < shaded else 0.55,
               stroke_color=BLANCO, stroke_width=5)
        for k in range(parts)
    ])


def fraction_label(shaded, parts, center, below, size):
    return texto(f"{shaded}/{parts}", tamano=size).move_to(
        center + DOWN * below)


def boxes_of_dots(groups, per_group):
    columns = groups if groups <= 3 else (groups + 1) // 2
    width = min(2.3, 7.2 / columns - 0.2)
    drawing = VGroup()
    for _ in range(groups):
        frame = RoundedRectangle(corner_radius=0.2, width=width, height=1.7,
                                 stroke_color=TEAL, stroke_width=4,
                                 fill_opacity=0)
        dots = VGroup(*[Dot(radius=0.16, color=AMARILLO)
                        for _ in range(per_group)])
        rows = [VGroup(*dots[k:k + 4]).arrange(RIGHT, buff=0.14)
                for k in range(0, per_group, 4)]
        content = VGroup(*rows).arrange(DOWN, buff=0.2).move_to(frame)
        drawing.add(VGroup(frame, content))
    drawing.arrange_in_grid(cols=columns, buff=0.25)
    return drawing.move_to(DRAWING)


def drawing_for(visual):
    kind = visual["type"]
    if kind == "whole":
        return VGroup(
            Circle(radius=2.0, stroke_color=BLANCO, stroke_width=5,
                   fill_color=BREAD, fill_opacity=1),
            Circle(radius=1.56, stroke_color=CRUST, stroke_width=6,
                   fill_opacity=0),
        ).move_to(DRAWING)
    if kind == "pie":
        shaded, parts = visual["shaded"], visual["parts"]
        drawing = VGroup(pie(parts, shaded, 2.0, DRAWING))
        if shaded:
            drawing.add(fraction_label(shaded, parts, DRAWING, 2.6, 60))
        return drawing
    if kind == "compare":
        drawing = VGroup()
        for x, shaded, parts in (
                (-2.0, visual["shaded"], visual["parts"]),
                (2.0, visual["other_shaded"], visual["other_parts"])):
            center = DRAWING + RIGHT * x
            drawing.add(pie(parts, shaded, 1.55, center),
                        fraction_label(shaded, parts, center, 2.2, 54))
        return drawing
    return boxes_of_dots(visual["groups"], visual["per_group"])


def play(scene, lesson):
    barra_progreso(scene, capsule.duration(lesson), TEAL)
    marca_agua(scene)
    if lesson.get("draft"):   # until a person has fixed it and removed the mark
        scene.add(texto("BORRADOR SIN REVISAR", tamano=30, color=AMARILLO)
                  .move_to([0, STAMP_Y, 0]))
    label = pastilla(lesson["subject"].upper(), TEAL, tamano=34)
    label.move_to([0, LABEL_Y, 0])
    shown = []           # what the current beat put on screen
    closing = None

    def show(mobject, animation, seconds):
        scene.play(animation, run_time=seconds)
        shown.append(mobject)

    for action, seconds, i, _ in capsule.timeline(lesson):
        beat = lesson["beats"][i] if i is not None else None
        if action == "wait":
            scene.wait(seconds)
        elif action == "chip":
            scene.play(FadeIn(label, shift=DOWN * 0.2), run_time=seconds)
        elif action == "pause_chip":
            pause = pastilla("PAUSA · AHORA TÚ", AMARILLO, tamano=40)
            pause.move_to([0, LABEL_Y, 0])
            scene.play(ReplacementTransform(label, pause), run_time=seconds)
            label = pause
        elif action == "lines":
            lines = stack(beat["lines"], 48).move_to([0, LINES_Y, 0])
            show(lines, FadeIn(lines, shift=DOWN * 0.2), seconds)
        elif action == "visual":
            drawing = drawing_for(beat["visual"])
            animation = (DrawBorderThenFill(drawing)
                         if beat["visual"]["type"] == "whole"
                         else FadeIn(drawing, scale=0.9))
            show(drawing, animation, seconds)
        elif action == "below":
            below = stack([beat["below"]], 44).move_to([0, BELOW_Y, 0])
            show(below, FadeIn(below, shift=UP * 0.2), seconds)
        elif action == "key":
            key = stack([beat["key"]], 50, AMARILLO)
            key.move_to([0, KEY_Y, 0])
            show(key, FadeIn(key, scale=1.1), seconds)
        elif action == "dots":
            dots = VGroup(*[Dot(radius=0.13, color=GRIS) for _ in range(3)])
            dots.arrange(RIGHT, buff=0.45).move_to([0, KEY_Y, 0])
            show(dots, FadeIn(dots), seconds)
            pending = list(dots)
        elif action == "dot":
            scene.play(pending.pop(0).animate.set_color(AMARILLO),
                       run_time=seconds)
        elif action == "answer":
            answer = stack([beat["answer"]], 66, VERDE)
            answer.move_to([0, KEY_Y, 0])
            shown.remove(dots)
            scene.play(FadeOut(dots), FadeIn(answer, scale=1.15),
                       run_time=seconds)
            shown.append(answer)
        elif action == "out":
            scene.play(*[FadeOut(m) for m in shown], run_time=seconds)
            shown.clear()
        elif action == "close_line":
            if closing is None:
                main = min(1, len(beat["lines"]) - 1)   # the line to remember
                closing = VGroup(*[
                    stack([line], 64 if k == main else 48,
                          AMARILLO if k == main else GRIS)
                    for k, line in enumerate(beat["lines"])
                ]).arrange(DOWN, buff=0.35).move_to([0, 1.4, 0])
                pending = list(closing)
                scene.play(FadeOut(label), FadeIn(pending.pop(0),
                                                  shift=UP * 0.2),
                           run_time=seconds)
            else:
                scene.play(FadeIn(pending.pop(0), scale=1.1), run_time=seconds)
        elif action == "signature":
            signature = firma(lesson["subject"]).move_to([0, -4.6, 0])
            scene.play(FadeIn(signature), run_time=seconds)
        elif action == "end":
            scene.play(*[FadeOut(m) for m in scene.mobjects], run_time=seconds)

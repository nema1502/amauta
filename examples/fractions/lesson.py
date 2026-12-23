"""Example lesson: fractions as equal parts of a whole.

One curriculum objective, told from two different cultural profiles. The
words on screen (the setting, what is shared, who shares it) come from the
profile, so changing the profile changes the lesson:

    python -m manim render examples/fractions/lesson.py FractionsValle
    python -m manim render examples/fractions/lesson.py FractionsPuerto

Both profiles are fictitious demos (see profiles/). The script is written by
hand here, so the open core can show the whole path: profile -> lesson ->
auditors -> seal. The engine fixes the format (1080x1920 at 30 fps, about two
minutes to render), so Manim's quality flags (-ql, -qh) do not change it.

Check it before rendering:

    python engine/auditor/auditar.py examples/fractions/lesson.py FractionsValle
"""

import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent.parent
sys.path.insert(0, str(RAIZ / "engine"))

from manim import *
from comun.estilo import (
    AMARILLO, BLANCO, GRIS, VERDE, barra_progreso, configurar_vertical, firma,
    marca_agua, pastilla, texto,
)

FONDO = "#0C0A1A"
TEAL = "#5EE7DF"
# Pie pieces: dark enough that white labels stay readable on top of them.
PIEZAS = ["#14A39A", "#C77C02", "#7C5CE0", "#D9482B"]
PAN = "#E8B04A"
PAN_BORDE = "#B9781A"

CENTRO = np.array([0.0, 0.6, 0.0])   # the whole, in the first three acts
RADIO = 2.1

configurar_vertical(FONDO)

# Measured by the layout auditor (it warns when this drifts more than 1.5 s).
DURACION_TOTAL = 44.2


def cargar_perfil(perfil_id):
    ruta = RAIZ / "profiles" / perfil_id / "profile.json"
    return json.loads(ruta.read_text(encoding="utf-8-sig"))


def ejemplo_de_reparto(perfil):
    """The everyday example in the profile that is about sharing."""
    for ejemplo in perfil["everyday_examples"]:
        if "sharing" in ejemplo["tags"]:
            return ejemplo
    raise ValueError(f"el perfil {perfil['id']} no trae un ejemplo con la "
                     f"etiqueta 'sharing'")


def direccion(k, n):
    """Unit vector pointing to the middle of piece k of an n-piece pie."""
    medio = (k + 0.5) * TAU / n
    return np.array([np.cos(medio), np.sin(medio), 0.0])


def pastel(n, radio, centro, colores):
    paso = TAU / n
    return [
        Sector(radius=radio, angle=paso, start_angle=k * paso,
               arc_center=centro, fill_color=colores[k % len(colores)],
               fill_opacity=0.95, stroke_color=FONDO, stroke_width=6)
        for k in range(n)
    ]


def ensenar(s, perfil):
    ej = ejemplo_de_reparto(perfil)
    barra_progreso(s, DURACION_TOTAL, TEAL)
    marca_agua(s)

    etiqueta = pastilla("MATEMÁTICA · FRACCIONES", TEAL, tamano=34)
    etiqueta.move_to([0, 5.9, 0])
    s.play(FadeIn(etiqueta, shift=DOWN * 0.2), run_time=0.7)

    # ---- 1 · anchor: something the student already lives ----------------
    intro = VGroup(
        texto(f"En {ej['setting']}", tamano=46),
        texto(f"se reparte {ej['shared_item']}.", tamano=46),
    ).arrange(DOWN, buff=0.2).move_to([0, 4.0, 0])
    s.play(FadeIn(intro, shift=DOWN * 0.25), run_time=0.8)
    s.wait(1.2)

    # the whole: a round loaf with an inner ring, so it reads as food
    entero = VGroup(
        Circle(radius=RADIO, stroke_color=BLANCO, stroke_width=5,
               fill_color=PAN, fill_opacity=1),
        Circle(radius=RADIO * 0.78, stroke_color=PAN_BORDE, stroke_width=6,
               fill_opacity=0),
    ).move_to(CENTRO)
    s.play(DrawBorderThenFill(entero), run_time=1.0)
    s.wait(0.6)

    somos = texto(f"Somos 4 {ej['group_plural']}.", tamano=52)
    somos.move_to([0, -2.7, 0])
    pregunta = texto(f"¿Cómo repartimos {ej['shared_item_definite']}?",
                     tamano=50, color=AMARILLO).move_to([0, -3.9, 0])
    s.play(FadeIn(somos, shift=UP * 0.2), run_time=0.7)
    s.wait(0.9)
    s.play(FadeIn(pregunta, scale=1.1), run_time=0.7)
    s.wait(1.6)

    # ---- 2 · the idea: four EQUAL parts ----------------------------------
    piezas = pastel(4, RADIO, CENTRO, PIEZAS)
    s.play(FadeOut(VGroup(intro, somos, pregunta)), FadeOut(entero),
           *[FadeIn(p) for p in piezas], run_time=0.8)
    sale = [direccion(k, 4) * 0.2 for k in range(4)]
    s.play(*[p.animate.shift(o) for p, o in zip(piezas, sale)], run_time=0.8)
    etiquetas = [
        texto("1/4", tamano=60).move_to(
            CENTRO + direccion(k, 4) * RADIO * 0.62 + sale[k])
        for k in range(4)
    ]
    s.play(*[FadeIn(e, scale=0.8) for e in etiquetas], run_time=0.8)

    iguales = VGroup(
        texto("4 partes", tamano=58),
        texto("IGUALES", tamano=58, color=AMARILLO),
    ).arrange(RIGHT, buff=0.3).move_to([0, -2.7, 0])
    cada = texto(f"Cada {ej['group_singular']} recibe 1/4.", tamano=48)
    cada.move_to([0, -3.9, 0])
    s.play(FadeIn(iguales, shift=UP * 0.2), run_time=0.8)
    s.wait(1.2)
    s.play(FadeIn(cada, shift=UP * 0.2), run_time=0.7)
    s.wait(1.8)

    # ---- 3 · equivalence: 2/4 is the same as 1/2 -------------------------
    s.play(FadeOut(VGroup(iguales, cada)), run_time=0.5)
    juntan = VGroup(
        texto(f"Dos {ej['group_plural']}", tamano=54),
        texto("juntan su parte.", tamano=46, color=GRIS),
    ).arrange(DOWN, buff=0.18).move_to([0, -2.9, 0])
    s.play(FadeIn(juntan, shift=UP * 0.2), run_time=0.7)

    # the lower two pieces fade back; the upper two (and the rest) close up
    s.play(piezas[2].animate.set_fill(opacity=0.2),
           piezas[3].animate.set_fill(opacity=0.2),
           FadeOut(etiquetas[2]), FadeOut(etiquetas[3]), run_time=0.8)
    s.play(*[p.animate.shift(-o) for p, o in zip(piezas, sale)],
           *[etiquetas[k].animate.shift(-sale[k]) for k in (0, 1)],
           run_time=0.9)
    s.wait(0.6)

    suma = texto("1/4 + 1/4 = 2/4", tamano=60).move_to([0, -4.3, 0])
    s.play(Write(suma), run_time=1.0)
    s.wait(1.0)

    # a decorative guide line: the auditor must not treat it as a connector
    diametro = Line(CENTRO + LEFT * RADIO, CENTRO + RIGHT * RADIO,
                    stroke_color=BLANCO, stroke_width=6)
    diametro.auditor_ignorar = True
    media = texto("2/4 = 1/2", tamano=80, color=VERDE).move_to([0, -4.3, 0])
    s.play(Create(diametro), run_time=0.8)
    s.play(ReplacementTransform(suma, media), run_time=1.0)
    misma = texto("la misma cantidad", tamano=42, color=GRIS)
    misma.move_to([0, -5.15, 0])
    s.play(FadeIn(misma, shift=UP * 0.2), run_time=0.7)
    s.wait(1.8)

    # ---- 4 · the pause: now it is the student's turn ----------------------
    s.play(FadeOut(VGroup(juntan, media, misma, diametro)),
           *[FadeOut(p) for p in piezas],
           FadeOut(etiquetas[0]), FadeOut(etiquetas[1]), run_time=0.7)
    pausa = pastilla("PAUSA · AHORA TÚ", AMARILLO, tamano=40)
    pausa.move_to([0, 5.9, 0])
    s.play(ReplacementTransform(etiqueta, pausa), run_time=0.8)

    reto = VGroup(
        texto(f"Si {ej['shared_item_definite']} se parte en 8", tamano=48),
        texto("partes iguales,", tamano=48),
        texto("¿cuántos octavos son 1/2?", tamano=54, color=AMARILLO),
    ).arrange(DOWN, buff=0.2).move_to([0, 3.5, 0])
    s.play(FadeIn(reto, scale=1.05), run_time=0.9)

    c8 = np.array([0.0, 0.2, 0.0])
    octavos = pastel(8, 1.7, c8, [PIEZAS[0], PIEZAS[1]])
    s.play(*[FadeIn(o) for o in octavos], run_time=0.8)

    # thinking time, made visible: three dots light up, one per second
    puntos = VGroup(*[Dot(radius=0.13, color=GRIS) for _ in range(3)])
    puntos.arrange(RIGHT, buff=0.45).move_to([0, -2.5, 0])
    s.play(FadeIn(puntos), run_time=0.4)
    for punto in puntos:
        s.play(punto.animate.set_color(AMARILLO), run_time=0.3)
        s.wait(0.7)

    s.play(*[octavos[k].animate.set_fill(opacity=0.2) for k in range(4, 8)],
           FadeOut(puntos), run_time=0.8)
    respuesta = texto("4/8 = 1/2", tamano=80, color=VERDE)
    respuesta.move_to([0, -3.0, 0])
    nota = texto("la misma cantidad, más trozos", tamano=40, color=GRIS)
    nota.move_to([0, -4.2, 0])
    s.play(FadeIn(respuesta, scale=1.15), run_time=0.8)
    s.play(FadeIn(nota, shift=UP * 0.2), run_time=0.7)
    s.wait(2.4)

    # ---- 5 · close: what the student takes with them ----------------------
    s.play(FadeOut(VGroup(reto, respuesta, nota, pausa)),
           *[FadeOut(o) for o in octavos], run_time=0.7)
    cierre = VGroup(
        texto("Con una fracción contamos", tamano=50, color=GRIS),
        texto("partes IGUALES", tamano=68, color=AMARILLO),
        texto("de un todo.", tamano=50, color=GRIS),
    ).arrange(DOWN, buff=0.3).move_to([0, 1.8, 0])
    s.play(FadeIn(cierre[0], shift=UP * 0.2), run_time=0.8)
    s.play(FadeIn(cierre[1], scale=1.15), run_time=0.9)
    s.play(FadeIn(cierre[2], shift=UP * 0.2), run_time=0.7)
    s.wait(1.6)

    sello = firma("Matemática · Fracciones")
    sello.move_to([0, -5.15, 0])
    s.play(FadeIn(sello), run_time=0.7)
    s.wait(2.0)
    s.play(*[FadeOut(m) for m in s.mobjects], run_time=0.6)


class FractionsValle(Scene):
    """The lesson told from the profile "valle-ejemplo"."""

    def construct(self):
        ensenar(self, cargar_perfil("valle-ejemplo"))


class FractionsPuerto(Scene):
    """The same lesson told from the profile "puerto-ejemplo"."""

    def construct(self):
        ensenar(self, cargar_perfil("puerto-ejemplo"))

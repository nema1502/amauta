"""Plantilla VERTICAL 9:16 — una cápsula de lección para el celular.

Copiar este archivo, renombrar la clase y escribir los 5 actos.

    python -m manim render plantillas/plantilla_vertical.py MiLeccion

Lo que hay que saber del cuadro vertical:

- El cuadro mide 9 x 16 unidades. Zona segura: x entre -3.8 y 3.8,
  y entre -5.8 y 6.5. Abajo lo tapa el pie de la app; a la derecha, los
  botones de la interfaz.
- La firma de cierre va en y=-5.15 y ocupa hasta y≈-5.8. Nada debajo de
  y=-4.4 que no sea la firma, o se encima.
- La marca de agua vive arriba (y≈7.15) y el auditor vigila que nada la
  invada. Ningún título por encima de y=6.2.
- Los tachados (`Cross`) y las líneas decorativas llevan
  `mobject.auditor_ignorar = True` **en cada elemento**, no en el VGroup
  que los contiene: el auditor recorre los miembros.

Estructura de 5 actos de una cápsula de lección:

  1. el ancla — algo que el estudiante ya vive (del perfil cultural), nunca
     un concepto abstracto
  2. la pregunta — lo que todavía no se sabe resolver
  3. la idea — la explicación, una sola idea por pantalla
  4. la pausa — el estudiante intenta antes de ver la respuesta
  5. el cierre — lo que se lleva, en una frase

Antes de dar por buena la lección:

    python auditor/auditar.py plantillas/plantilla_vertical.py MiLeccion
    python auditor/mapa_beats.py plantillas/plantilla_vertical.py MiLeccion
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from manim import *
from comun.estilo import (
    AMARILLO, BLANCO, GRIS, ROJO, VERDE, barra_progreso, conectar,
    configurar_vertical, firma, icono, marca_agua, pastilla, tarjeta, texto,
)

ACENTO = "#A78BFA"
ACENTO_2 = "#5EE7DF"
FONDO = "#0C0A1A"

configurar_vertical(FONDO)

DURACION_TOTAL = 45.1   # medida por el auditor: se pone acá y se vuelve a auditar


class MiLeccion(Scene):
    def construct(self):
        barra_progreso(self, DURACION_TOTAL, ACENTO)
        marca_agua(self)
        self.acto_ancla()
        self.acto_la_pregunta()
        self.acto_la_idea()
        self.acto_la_pausa()
        self.acto_cierre()

    # ------------------------------------------------ 1 · el ancla
    def acto_ancla(self):
        intro = VGroup(
            texto("Algo que tú ya viviste", tamano=50),
            texto("en tu comunidad.", tamano=50),
        ).arrange(DOWN, buff=0.22).move_to([0, 5.4, 0])
        self.play(FadeIn(intro, shift=DOWN * 0.25), run_time=1.0)
        self.wait(1.6)

        # El objeto se DIBUJA si no hay ícono. Un SVG complejo se deforma sin
        # avisar, así que primero se prueba con `python auditor/probar_logos.py`.
        objeto = icono("box", alto=2.2, color=ACENTO_2).move_to([0, 2.0, 0])
        self.play(DrawBorderThenFill(objeto), run_time=1.2)
        self.wait(1.4)

        detalle = texto("Y sucede así, todos los días.", tamano=48)
        detalle.move_to([0, -0.6, 0])
        self.play(FadeIn(detalle, shift=UP * 0.2), run_time=0.9)
        self.wait(2.2)

        self.grupo1 = VGroup(intro, objeto, detalle)

    # ------------------------------------------------ 2 · la pregunta
    def acto_la_pregunta(self):
        self.play(FadeOut(self.grupo1), run_time=0.6)

        pregunta = VGroup(
            texto("Pero hay una pregunta", tamano=46, color=GRIS),
            texto("¿cómo se resuelve?", tamano=60, color=AMARILLO),
        ).arrange(DOWN, buff=0.28).move_to([0, 3.0, 0])
        self.play(FadeIn(pregunta[0]), run_time=0.7)
        self.play(FadeIn(pregunta[1], scale=1.2), run_time=0.8)
        self.wait(2.0)

        pista = VGroup(
            texto("Lo que ya sabes ayuda.", tamano=46, color=GRIS),
            texto("Falta una idea nueva.", tamano=52, color=VERDE),
        ).arrange(DOWN, buff=0.28).move_to([0, 0.0, 0])
        self.play(FadeIn(pista, shift=UP * 0.25), run_time=1.0)
        self.wait(2.6)

        self.play(FadeOut(VGroup(pregunta, pista)), run_time=0.6)

    # ------------------------------------------------ 3 · la idea
    def acto_la_idea(self):
        titulo = texto("Esta idea se llama:", tamano=48, color=GRIS)
        titulo.move_to([0, 6.0, 0])
        self.play(FadeIn(titulo, shift=DOWN * 0.2), run_time=0.7)

        nombre = texto("EL CONCEPTO", tamano=66, color=ACENTO)
        nombre.move_to([0, 4.6, 0])
        self.play(FadeIn(nombre, scale=1.15), run_time=0.9)
        self.wait(1.8)

        # Los conectores SIEMPRE con estilo.conectar(), nunca a ojo
        origen = pastilla("lo que sabes", ACENTO_2, tamano=40).move_to([0, 2.6, 0])
        destino = tarjeta("lo que aprendes", VERDE, ancho=5.2, alto=1.3, tamano=44)
        destino.move_to([0, 0.2, 0])
        self.play(FadeIn(origen, scale=1.1), run_time=0.7)
        self.play(FadeIn(destino, scale=0.95), run_time=0.7)
        enlace = conectar(origen, destino, ACENTO_2, ancho=4, flecha=True)
        self.play(GrowArrow(enlace), run_time=0.6)
        self.wait(2.0)

        porque = VGroup(
            texto("Y por qué funciona:", tamano=44, color=GRIS),
            texto("una frase que se entienda.", tamano=48),
        ).arrange(DOWN, buff=0.24).move_to([0, -2.4, 0])
        self.play(FadeIn(porque, shift=UP * 0.25), run_time=1.0)
        self.wait(2.6)

        self.play(FadeOut(VGroup(titulo, nombre, origen, destino, enlace,
                                 porque)), run_time=0.6)

    # ------------------------------------------------ 4 · la pausa
    def acto_la_pausa(self):
        # La pausa es parte de la lección: el estudiante intenta ANTES de ver
        # la respuesta. Se deja el tiempo suficiente para pensar.
        etiqueta = pastilla("PAUSA · AHORA TÚ", AMARILLO, tamano=44)
        etiqueta.move_to([0, 4.2, 0])
        self.play(FadeIn(etiqueta, scale=1.1), run_time=0.8)

        reto = VGroup(
            texto("Prueba con un ejemplo", tamano=46, color=GRIS),
            texto("de tu comunidad.", tamano=56, color=ACENTO_2),
        ).arrange(DOWN, buff=0.26).move_to([0, 1.8, 0])
        self.play(FadeIn(reto, scale=1.1), run_time=1.0)
        self.wait(4.0)

        respuesta = texto("La respuesta, con el porqué.", tamano=44,
                          color=AMARILLO).move_to([0, -1.2, 0])
        self.play(Write(respuesta), run_time=1.1)
        self.wait(2.4)

        self.play(FadeOut(VGroup(etiqueta, reto, respuesta)), run_time=0.6)

    # ------------------------------------------------ 5 · el cierre
    def acto_cierre(self):
        cierre = VGroup(
            texto("Lo que te llevas:", tamano=54),
            texto("una frase corta.", tamano=60, color=AMARILLO),
        ).arrange(DOWN, buff=0.32).move_to([0, 1.6, 0])
        self.play(FadeIn(cierre[0], shift=UP * 0.2), run_time=0.9)
        self.play(FadeIn(cierre[1], scale=1.15), run_time=0.9)
        self.wait(2.6)

        parte = firma("tu clase · tu tema")
        parte.move_to([0, -5.15, 0])
        self.play(FadeIn(parte), run_time=0.7)
        self.wait(2.4)
        self.play(*[FadeOut(m) for m in self.mobjects], run_time=0.6)

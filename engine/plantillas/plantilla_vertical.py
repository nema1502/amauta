"""Plantilla VERTICAL 9:16 — para Shorts, Reels y TikTok.

Copiar este archivo, renombrar la clase y escribir los 5 actos.

    python -m manim render plantillas/plantilla_vertical.py MiVideo

Lo que hay que saber del cuadro vertical:

- El cuadro mide 9 x 16 unidades. Zona segura: x entre -3.8 y 3.8,
  y entre -5.8 y 6.5. Abajo lo tapa el pie de la app; a la derecha, los
  botones de like y compartir.
- La firma de cierre va en y=-5.15 y ocupa hasta y≈-5.8. Nada debajo de
  y=-4.4 que no sea la firma, o se encima.
- La marca de agua vive arriba (y≈7.15) y el auditor vigila que nada la
  invada. Ningún título por encima de y=6.2.
- Los tachados (`Cross`) y las líneas decorativas llevan
  `mobject.auditor_ignorar = True` **en cada elemento**, no en el VGroup
  que los contiene: el auditor recorre los miembros.

Estructura de 5 actos:

  1. objeto cotidiano — nunca un concepto, nunca el logo
  2. el giro — lo que no cuadra
  3. la explicación — el corazón
  4. la prueba — un dato verificado, con fuente
  5. cierre — la frase que se queda + el siguiente por su GANCHO

Antes de dar por bueno el video:

    python auditor/auditar.py plantillas/plantilla_vertical.py MiVideo
    python auditor/mapa_beats.py plantillas/plantilla_vertical.py MiVideo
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


class MiVideo(Scene):
    def construct(self):
        barra_progreso(self, DURACION_TOTAL, ACENTO)
        marca_agua(self)
        self.acto_objeto_cotidiano()
        self.acto_el_giro()
        self.acto_explicacion()
        self.acto_la_prueba()
        self.acto_cierre()

    # ------------------------------------------------ 1 · objeto cotidiano
    def acto_objeto_cotidiano(self):
        intro = VGroup(
            texto("Una escena que el que mira", tamano=50),
            texto("ya vivió.", tamano=50),
        ).arrange(DOWN, buff=0.22).move_to([0, 5.4, 0])
        self.play(FadeIn(intro, shift=DOWN * 0.25), run_time=1.0)
        self.wait(1.6)

        # El objeto se DIBUJA si no hay ícono. Un SVG complejo se deforma sin
        # avisar (ver práctica 7.5), así que primero se prueba con
        # `python auditor/probar_logos.py`.
        objeto = icono("box", alto=2.2, color=ACENTO_2).move_to([0, 2.0, 0])
        self.play(DrawBorderThenFill(objeto), run_time=1.2)
        self.wait(1.4)

        detalle = texto("Y pasa esto, que es normal.", tamano=48)
        detalle.move_to([0, -0.6, 0])
        self.play(FadeIn(detalle, shift=UP * 0.2), run_time=0.9)
        self.wait(2.2)

        self.grupo1 = VGroup(intro, objeto, detalle)

    # ------------------------------------------------ 2 · el giro
    def acto_el_giro(self):
        self.play(FadeOut(self.grupo1), run_time=0.6)

        giro = VGroup(
            texto("Pero un día", tamano=46, color=GRIS),
            texto("no cuadra.", tamano=60, color=ROJO),
        ).arrange(DOWN, buff=0.28).move_to([0, 3.0, 0])
        self.play(FadeIn(giro[0]), run_time=0.7)
        self.play(FadeIn(giro[1], scale=1.2), run_time=0.8)
        self.wait(2.0)

        leccion = VGroup(
            texto("Lo de siempre estuvo bien.", tamano=46, color=GRIS),
            texto("Lo que falló fue OTRA cosa.", tamano=52, color=AMARILLO),
        ).arrange(DOWN, buff=0.28).move_to([0, 0.0, 0])
        self.play(FadeIn(leccion, shift=UP * 0.25), run_time=1.0)
        self.wait(2.6)

        self.play(FadeOut(VGroup(giro, leccion)), run_time=0.6)

    # ------------------------------------------------ 3 · la explicación
    def acto_explicacion(self):
        titulo = texto("Y esto se llama así:", tamano=48, color=GRIS)
        titulo.move_to([0, 6.0, 0])
        self.play(FadeIn(titulo, shift=DOWN * 0.2), run_time=0.7)

        nombre = texto("EL CONCEPTO", tamano=66, color=ACENTO)
        nombre.move_to([0, 4.6, 0])
        self.play(FadeIn(nombre, scale=1.15), run_time=0.9)
        self.wait(1.8)

        # Los conectores SIEMPRE con estilo.conectar(), nunca a ojo
        origen = pastilla("de acá", ACENTO_2, tamano=40).move_to([0, 2.6, 0])
        destino = tarjeta("hasta acá", VERDE, ancho=4.4, alto=1.3, tamano=44)
        destino.move_to([0, 0.2, 0])
        self.play(FadeIn(origen, scale=1.1), run_time=0.7)
        self.play(FadeIn(destino, scale=0.95), run_time=0.7)
        enlace = conectar(origen, destino, ACENTO_2, ancho=4, flecha=True)
        self.play(GrowArrow(enlace), run_time=0.6)
        self.wait(2.0)

        porque = VGroup(
            texto("Y el PORQUÉ, que es", tamano=44, color=GRIS),
            texto("lo que casi nadie cuenta.", tamano=48),
        ).arrange(DOWN, buff=0.24).move_to([0, -2.4, 0])
        self.play(FadeIn(porque, shift=UP * 0.25), run_time=1.0)
        self.wait(2.6)

        self.play(FadeOut(VGroup(titulo, nombre, origen, destino, enlace,
                                 porque)), run_time=0.6)

    # ------------------------------------------------ 4 · la prueba
    def acto_la_prueba(self):
        # Toda cifra se verifica con búsqueda web ANTES, y la fuente se anota
        # en el guion con la fecha. Si las fuentes no coinciden, se usa el piso.
        dato = VGroup(
            texto("Un número redondo", tamano=44, color=GRIS),
            texto("y comparable", tamano=68, color=ACENTO_2),
            texto("con su fuente en el guion.", tamano=42, color=GRIS),
        ).arrange(DOWN, buff=0.26).move_to([0, 2.4, 0])
        self.play(FadeIn(dato, scale=1.12), run_time=1.0)
        self.wait(2.8)

        matiz = texto("Y el matiz honesto del dato.", tamano=42, color=AMARILLO)
        matiz.move_to([0, -0.6, 0])
        self.play(Write(matiz), run_time=1.1)
        self.wait(2.4)

        self.play(FadeOut(VGroup(dato, matiz)), run_time=0.6)

    # ------------------------------------------------ 5 · cierre
    def acto_cierre(self):
        cierre = VGroup(
            texto("La frase que se queda.", tamano=54),
            texto("Corta y contraintuitiva.", tamano=60, color=AMARILLO),
        ).arrange(DOWN, buff=0.32).move_to([0, 1.6, 0])
        self.play(FadeIn(cierre[0], shift=UP * 0.2), run_time=0.9)
        self.play(FadeIn(cierre[1], scale=1.15), run_time=0.9)
        self.wait(2.6)

        # El cierre nombra el siguiente por su GANCHO, nunca por su número:
        # nadie se suscribe por "parte 3".
        gancho = texto("Próximo: el gancho del que sigue.", tamano=44,
                       color=ACENTO).move_to([0, -1.6, 0])
        parte = firma("tu serie · Parte N")
        parte.move_to([0, -5.15, 0])
        self.play(FadeIn(gancho, shift=UP * 0.2), run_time=0.9)
        self.play(FadeIn(parte), run_time=0.7)
        self.wait(2.4)
        self.play(*[FadeOut(m) for m in self.mobjects], run_time=0.6)

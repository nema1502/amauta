"""Generador de series de contenido nuevas.

Crea la carpeta completa de una serie (escena plantilla + guiones) lista para
trabajar, con el tema visual del estudio y la estructura probada de 5 secciones.

Uso:
    python crear_serie.py mi-serie --nombre "Mi serie" --color "#E0A030" --fondo "#0E1116"
    python crear_serie.py fracciones --nombre "Fracciones" --color "#3DDC84"

Después:
    1. Edita <slug>/guiones/01_*.md (gancho + tabla de guion)
    2. Edita <slug>/video_01_*.py con las animaciones
    3. Sigue el flujo (dry_run -> auditor
       -> render -> fotogramas -> calibrar duración)
"""

import argparse
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent


def plantilla_escena(nombre, color, fondo):
    return f'''"""Video 01 de la serie {nombre} — formato vertical 9:16.

Renderizar desde la raíz del proyecto:
    python -m manim render <carpeta>/video_01_plantilla.py Video01

Flujo obligatorio antes de dar por bueno el video:
(dry_run -> auditor -> render -> fotogramas).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from manim import *
from comun.estilo import (
    AMARILLO, BLANCO, GRIS, ROJO, VERDE, VIOLETA, barra_progreso, check_item,
    configurar_vertical, pastilla, tarjeta, texto,
)

COLOR_MARCA = "{color}"
FONDO = "{fondo}"

configurar_vertical(FONDO)

# TODO: tras el primer render, medir la duración real con
#   ffprobe -v error -show_entries format=duration -of csv=p=0 <video.mp4>
# y poner aquí ese valor para calibrar la barra de progreso.
DURACION_TOTAL = 40


class Video01(Scene):
    def construct(self):
        barra_progreso(self, DURACION_TOTAL, COLOR_MARCA)
        self.hook()
        self.desarrollo()
        self.dato()
        self.cierre()

    # ------------------------------------------------ 0-4 s  HOOK
    # Una pregunta o afirmación fuerte. Aquí se decide el scroll.
    def hook(self):
        l1 = texto("GANCHO FUERTE AQUÍ", tamano=80, color=AMARILLO)
        l1.move_to([0, 2.0, 0])
        self.play(FadeIn(l1, scale=1.2), run_time=0.8)
        self.wait(1.8)
        self.play(FadeOut(l1), run_time=0.5)

    # ------------------------------------------------ 4-18 s  DESARROLLO
    # El corazón: problema + explicación visual. Una idea por pantalla.
    def desarrollo(self):
        etiqueta = pastilla("LA IDEA", COLOR_MARCA, tamano=44).move_to([0, 6.2, 0])
        centro = tarjeta("{nombre}", COLOR_MARCA, ancho=6.0, alto=1.7)
        centro.move_to([0, 0.5, 0])
        apoyo = texto("explicación en una frase", tamano=44, color=GRIS)
        apoyo.move_to([0, -2.0, 0])

        self.play(FadeIn(etiqueta, shift=DOWN * 0.3), run_time=0.6)
        self.play(FadeIn(centro, scale=0.9), run_time=0.8)
        self.play(Write(apoyo), run_time=0.9)
        self.wait(2.5)
        self.play(FadeOut(etiqueta), FadeOut(centro), FadeOut(apoyo), run_time=0.6)

    # ------------------------------------------------ 18-28 s  DATO
    # Prueba de autoridad: números, marcas, comparación. Verificar fuentes.
    def dato(self):
        titulo = texto("EL DATO", tamano=56, color=COLOR_MARCA).move_to([0, 4.0, 0])
        items = VGroup(
            check_item("dato verificado 1"),
            check_item("dato verificado 2"),
            check_item("dato verificado 3"),
        ).arrange(DOWN, buff=0.65, aligned_edge=LEFT).move_to([0, 0.5, 0])

        self.play(FadeIn(titulo, shift=DOWN * 0.2), run_time=0.6)
        for item in items:
            self.play(FadeIn(item, shift=RIGHT * 0.4), run_time=0.55)
        self.wait(2.2)
        self.play(FadeOut(titulo), FadeOut(items), run_time=0.5)

    # ------------------------------------------------ 28-38 s  CIERRE + CTA
    # Resumen de UNA frase + "sígueme porque..." con razón concreta.
    def cierre(self):
        resumen = VGroup(
            texto("Resumen en una frase", tamano=58),
            texto("que se recuerde", tamano=58, color=COLOR_MARCA),
        ).arrange(DOWN, buff=0.35).move_to([0, 2.2, 0])
        cta = VGroup(
            texto("Sígueme porque...", tamano=48, color=AMARILLO),
            texto("(razón concreta)", tamano=44, color=AMARILLO),
        ).arrange(DOWN, buff=0.25).move_to([0, -2.6, 0])
        parte = texto("Parte 1 · {nombre}", tamano=32, color=GRIS)
        parte.move_to([0, -4.6, 0])

        self.play(FadeIn(resumen, shift=UP * 0.3), run_time=0.9)
        self.play(FadeIn(cta, scale=1.1), run_time=0.7)
        self.play(FadeIn(parte), run_time=0.5)
        self.wait(2.6)
        self.play(*[FadeOut(m) for m in self.mobjects], run_time=0.6)
'''


def plantilla_guion(nombre):
    return f'''# Guion 01 — ¿Qué es {nombre}?

**Serie:** {nombre} · Parte 1
**Duración objetivo:** 30-45 s
**Estado:** borrador — completar TODOS los campos antes de animar.

---

## Voz en off (completar y sincronizar con la animación)

| Tiempo | Lo que DICES (voz en off) | Lo que se VE en pantalla |
|---|---|---|
| 0:00–0:04 | TODO: gancho (pregunta o afirmación fuerte) | Texto gigante del gancho |
| 0:04–0:18 | TODO: problema + explicación simple (una analogía ayuda) | Animación central |
| 0:18–0:28 | TODO: dato de autoridad VERIFICADO con fuente y fecha | Números / marcas / checklist |
| 0:28–0:38 | TODO: resumen de una frase + "sígueme porque..." | Cierre + CTA |

## Notas de grabación
- Tono cercano, con energía. El gancho se graba 3-4 veces y se elige la mejor toma.

## Notas de edición (CapCut / DaVinci)
- Subtítulos automáticos siempre; palabras clave en el color de la marca.
- Música 15-20 % de volumen; SFX en hook, transiciones y datos.

## Publicación
| Plataforma | Título / Caption | Hashtags |
|---|---|---|
| TikTok | TODO | TODO |
| Instagram Reels | TODO | TODO |
| YouTube Shorts | TODO | TODO |

## Fuentes de los datos (obligatorio)
- TODO: url + fecha de verificación
'''


def plantilla_plan(nombre):
    return f'''# Plan de la serie {nombre}

Ideas de videos (ordenar por prioridad; un gancho por video):

1. ¿Qué es {nombre}? — el video puerta de entrada
2. TODO: el problema que resuelve / por qué importa
3. TODO: comparación (X vs Y)
4. TODO: dato/caso real con números
5. TODO: mito vs realidad

Reglas: revisa el auditor y las plantillas de este motor.
Cada video: guion en `guiones/` -> escena -> auditor -> fotogramas -> publicar.
'''


def main():
    parser = argparse.ArgumentParser(description="Crear una serie de contenido nueva")
    parser.add_argument("slug", help="nombre de carpeta, ej: fracciones")
    parser.add_argument("--nombre", help="nombre visible, ej: 'Fracciones'")
    parser.add_argument("--color", default="#3B82F6",
                        help="color de acento de la marca (hex)")
    parser.add_argument("--fondo", default="#0B0E1A",
                        help="color de fondo oscuro de la serie (hex)")
    args = parser.parse_args()

    slug = re.sub(r"[^a-z0-9_]+", "_", args.slug.lower()).strip("_")
    nombre = args.nombre or slug.replace("_", " ").title()
    carpeta = RAIZ / slug
    if carpeta.exists():
        raise SystemExit(f"[!] Ya existe la carpeta {carpeta} — no se toca nada.")

    (carpeta / "guiones").mkdir(parents=True)
    (carpeta / "video_01_plantilla.py").write_text(
        plantilla_escena(nombre, args.color, args.fondo), encoding="utf-8")
    (carpeta / "guiones" / "00_plan_de_serie.md").write_text(
        plantilla_plan(nombre), encoding="utf-8")
    (carpeta / "guiones" / "01_plantilla.md").write_text(
        plantilla_guion(nombre), encoding="utf-8")

    print(f"Serie '{nombre}' creada en {carpeta.relative_to(RAIZ)}\\")
    print("Siguientes pasos:")
    print(f"  1. Completa {slug}/guiones/00_plan_de_serie.md y 01_plantilla.md")
    print(f"  2. Renombra y edita {slug}/video_01_plantilla.py")
    print(f"  3. python -m manim render --dry_run {slug}/video_01_plantilla.py Video01")
    print(f"  4. python auditor/auditar.py {slug}/video_01_plantilla.py Video01")


if __name__ == "__main__":
    main()

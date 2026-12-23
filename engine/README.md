# Engine · Motor de animación

**English summary.** The engine is a [Manim](https://www.manim.community/)
toolkit for producing vertical lesson capsules (9:16, for phones) and classroom
presentations (16:9). It adds a visual theme, helpers that keep text inside a
safe area, voice and music production, and **automatic auditors** that check a
lesson before a person is asked to approve it: layout, script, arithmetic and,
for narrated videos, sync and audio. It is part of [Amauta](../README.md). A
complete example that uses it, from cultural profile to sealed lesson, is in
[`examples/fractions/`](../examples/fractions/); the lesson agent that writes
drafts for it is in [`studio/`](../studio/).

What works today and what does not is listed in [Pending](#pendiente--pending).
The text below is in Spanish because that is the language of the people who
write lessons with it.

---

Motor en [Manim](https://www.manim.community/) para producir cápsulas verticales (9:16, para celular) y presentaciones (16:9), con tema visual, voz, música y auditores automáticos que revisan cada escena antes de aprobarla.

Parte de [Amauta](../README.md). El motor no trae marca propia de nadie: el tema se configura en un solo lugar (ver [Tu marca](#tu-marca)).

## Arrancar

```bash
pip install -r engine/requirements.txt
python -m manim render engine/plantillas/plantilla_vertical.py MiLeccion
```

El formato (1080×1920 a 30 fps para la cápsula vertical) lo fija el motor: las banderas de calidad de Manim (`-ql`, `-qh`) no lo cambian.

Hace falta **ffmpeg** en el PATH (lo usan el auditor de audio y la producción de voz). En Debian o Ubuntu: `sudo apt-get install ffmpeg libcairo2-dev libpango1.0-dev pkg-config` antes del `pip install`. La fuente por defecto es Segoe UI en Windows y `Sans` en los demás sistemas; se cambia con la variable de entorno `AMAUTA_FUENTE` o en `comun/estilo.py`.

Probado con Manim 0.19.0 en Windows 11 (Python 3.13) y, en cada push, en una imagen limpia de Ubuntu 24.04 ([`render.yml`](../.github/workflows/render.yml)): la lección de ejemplo se renderiza y el auditor de diseño la aprueba.

Un ejemplo completo, con dos perfiles culturales y su sello, está en [`examples/fractions/`](../examples/fractions/).

## Qué hay adentro

| Carpeta | Qué es |
|---|---|
| `comun/estilo.py` | tema visual: paletas, tipografía y helpers (`texto`, `pastilla`, `tarjeta`, `conectar`, `encajar`, `marca_agua`, `firma`, `barra_progreso`) |
| `comun/iconos/` | 52 íconos de Font Awesome en SVG |
| `plantillas/` | escenas base: cápsula vertical 9:16 de lección y presentación 16:9 |
| `auditor/` | auditores automáticos: diseño, sincronía, audio, guion de lección, cuentas, presentaciones y mapa de beats |
| `produccion/` | voz (TTS, voz propia o ElevenLabs), música por clima de escena, partir voz y producir |

## Tu marca

En `comun/estilo.py`, en el bloque «Marca del estudio»:

- `MARCA_COLOR` y `MARCA_FONDO`: colores de la marca. Son de la marca, nunca del contenido.
- `MARCA_NOMBRE`: la palabra del logotipo.
- `REDES`: el usuario o las redes que aparecen al cierre (vacío por defecto: no se dibuja nada).

## Auditores

Cada auditor revisa una escena, un guion o un video antes de aprobarlo. Salen con código 1 si encuentran un error:

```bash
# diseño: que nada se salga del cuadro, no se solape y se lea; con --perfil,
# además, que en pantalla no aparezca nada de lo que el perfil pide evitar
python engine/auditor/auditar.py examples/fractions/lesson.py FractionsValle \
    --perfil profiles/valle-ejemplo/profile.json

# cuentas: rehace cada igualdad del guion con fracciones exactas
python engine/auditor/auditar_numeros.py examples/fractions/valle-ejemplo/script.md

# guion: la lista de revisión de 7 preguntas, y lo que el perfil pide evitar
python engine/auditor/auditar_guion.py examples/fractions/valle-ejemplo/script.md \
    --perfil profiles/valle-ejemplo/profile.json

# sincronía entre voz y animación, y audio del video final
python engine/auditor/auditar_sync.py ...
python engine/auditor/auditar_audio.py ...
```

**El auditor de guion** exige que el guion responda, una por una, las 7 preguntas de la lista de revisión (objetivo del currículo, ancla, perfil cultural, lo que se evita, fuentes y licencias, pausa, accesibilidad) con un veredicto SÍ / NO / DUDOSO y una razón. Un NO o una pregunta sin responder rechaza el guion; un DUDOSO deja un aviso para que una persona decida. Con `--perfil` también rechaza el guion que nombre algo de lo que el perfil cultural pide evitar. No juzga si la respuesta es buena: eso lo hace una persona. Garantiza que nadie se salte la lista sin darse cuenta.

**El auditor de cuentas** recalcula cada igualdad que encuentra (`2/4 = 1/2`, `3 × 4 = 12`, `1/4 de 20 = 5`) con fracciones exactas. Una igualdad falsa es un ERROR; lo que no puede decidir con seguridad queda como AVISO. No entiende problemas escritos en palabras: eso lo sigue revisando una persona.

**El auditor de diseño** ejecuta la escena sin renderizarla y, después de cada animación, revisa cómo queda todo en reposo. Es un ERROR que un elemento se salga del cuadro o que dos textos se encimen (más del 25 % del menor). Es un AVISO que algo quede fuera de la zona segura, que un texto sea demasiado chico para un celular, que el contraste sea bajo o que `DURACION_TOTAL` no coincida con la duración real. El reporte queda en `auditoria/`.

## Pendiente / Pending

El motor todavía no está listo para lecciones de un colegio. Lo que falta, sin adornos:

- **La voz sigue siendo en línea.** `produccion/voz.py` usa `edge-tts`, que llama a un servicio de internet. El roadmap pide modelos abiertos que corran en el servidor de la institución. Las cápsulas de ejemplo no llevan voz.
- **No hay auditor de imágenes y licencias.** Hoy la pregunta 5 de la lista solo exige que el guion diga de dónde sale cada cosa; nadie lo comprueba contra la imagen.
- **`auditar_sync.py`, `auditar_audio.py` y `auditar_presentacion.py` vienen del motor original** y todavía no se probaron con lecciones nuevas.
- **`comun/logos/` está vacío a propósito:** los logos de terceros no van en el repo. Agrega los tuyos y revísalos con `auditor/probar_logos.py`.
- La guía de buenas prácticas se reescribe sin los ejemplos de otras series.

Créditos y licencias de las piezas de terceros: ver [NOTICE.md](NOTICE.md).

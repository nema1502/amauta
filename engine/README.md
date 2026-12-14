# Motor de animación

Motor en [Manim](https://www.manim.community/) para producir videos verticales (9:16, para celular) y presentaciones (16:9), con tema visual, voz, música y auditores automáticos que revisan cada escena antes de aprobarla.

Parte de [Amauta](../README.md). El motor no trae marca: el tema se configura en un solo lugar (ver [Tu marca](#tu-marca)).

## Arrancar

```bash
cd engine
pip install -r requirements.txt
python -m manim render -ql plantillas/plantilla_vertical.py MiVideo
```

Hace falta **ffmpeg** en el PATH (lo usan el auditor de audio y la producción de voz). La fuente por defecto es Segoe UI, de Windows; en otros sistemas cambia `FUENTE` en `comun/estilo.py`.

Probado con Python 3.13, Manim 0.19.0 y ffmpeg: la plantilla vertical se renderiza y el auditor de diseño la aprueba.

## Qué hay adentro

| Carpeta | Qué es |
|---|---|
| `comun/estilo.py` | tema visual: paletas, tipografía y helpers (`texto`, `pastilla`, `tarjeta`, `conectar`, `encajar`, `marca_agua`, `firma`, `barra_progreso`) |
| `comun/iconos/` | 45 íconos de Font Awesome en SVG |
| `plantillas/` | escenas base: vertical 9:16 y presentación 16:9 |
| `auditor/` | auditores automáticos: diseño, sincronía, audio, guion, presentaciones y mapa de beats |
| `produccion/` | voz (TTS, voz propia o ElevenLabs), música por clima de escena, partir voz y producir |
| `crear_serie.py` | genera la carpeta de una serie nueva, con su plantilla y sus guiones |

## Tu marca

En `comun/estilo.py`, en el bloque «Marca del estudio»:

- `MARCA_COLOR` y `MARCA_FONDO`: colores de la marca. Son de la marca, nunca del contenido.
- `MARCA_NOMBRE`: la palabra del logotipo.
- `REDES`: el usuario o las redes que aparecen al cierre.

## Auditores

Cada auditor revisa una escena o un video antes de aprobarlo:

```bash
python auditor/auditar.py mi_serie/video_01_mi_tema.py MiTema        # diseño: cuadro, solapes, contraste
python auditor/auditar_sync.py mi_serie/video_01_mi_tema.py MiTema   # sincronía entre voz y animación
python auditor/auditar_audio.py mi_serie/02_mi_tema_PUBLICAR.mp4     # audio del video final
python auditor/auditar_guion.py mi_serie/guiones/02_mi_tema.md       # guion
```

## Pendiente

El motor todavía no está listo para lecciones de un colegio:

- `comun/logos/` está vacío a propósito: los logos de terceros no van en el repo. Agrega los tuyos y revísalos con `auditor/probar_logos.py`.
- El auditor de guion exige la estructura de 7 preguntas de otro proyecto. Hay que volverlo configurable para lecciones.
- El auditor de imágenes y licencias (roadmap) todavía no existe.
- La guía de buenas prácticas se reescribe sin los ejemplos de otras series.

Créditos y licencias de las piezas de terceros: ver [NOTICE.md](NOTICE.md).

"""Voz en off con TTS neural gratuito (edge-tts) colocada en la línea de tiempo.

Cada frase del guion se sintetiza por separado y se coloca en su timestamp
exacto para que coincida con la animación. Si una frase no cabe en su hueco,
se acelera suavemente (máx. 1.35x) con ffmpeg atempo.

NOTA: esta voz es un placeholder de producción de buena calidad; para publicar
con tu propia voz, graba leyendo el guion y sustituye el WAV en la mezcla.
"""

import asyncio
import subprocess
import tempfile
from pathlib import Path

import edge_tts
from pydub import AudioSegment


async def _sintetizar(texto, voz, destino, rate):
    await edge_tts.Communicate(texto, voz, rate=rate).save(destino)


def generar_voz(frases, duracion_total, salida, voz="es-MX-JorgeNeural",
                rate="+8%"):
    """frases: lista de {"t": segundos, "texto": str}. Devuelve avisos."""
    avisos = []
    pista = AudioSegment.silent(duration=int(duracion_total * 1000))
    tmp = Path(tempfile.mkdtemp(prefix="voz_"))

    for i, frase in enumerate(frases):
        mp3 = str(tmp / f"seg_{i}.mp3")
        asyncio.run(_sintetizar(frase["texto"], voz, mp3, rate))
        seg = AudioSegment.from_file(mp3)

        fin_hueco = (frases[i + 1]["t"] - 0.15 if i + 1 < len(frases)
                     else duracion_total - 0.2)
        hueco = fin_hueco - frase["t"]
        if seg.duration_seconds > hueco > 0:
            factor = min(1.35, seg.duration_seconds / hueco)
            rapido = str(tmp / f"seg_{i}_fit.wav")
            subprocess.run(
                ["ffmpeg", "-y", "-i", mp3, "-filter:a", f"atempo={factor:.3f}",
                 rapido], capture_output=True)
            seg = AudioSegment.from_file(rapido)
            if seg.duration_seconds > hueco + 0.4:
                avisos.append(
                    f"frase {i + 1} (t={frase['t']}s, \"{frase['texto'][:32]}…\") "
                    f"aún dura {seg.duration_seconds:.1f}s para un hueco de "
                    f"{hueco:.1f}s — acortar el texto")

        seg = seg.apply_gain(-1.0 - seg.max_dBFS)  # pico a -1 dB
        pista = pista.overlay(seg.fade_in(10).fade_out(30),
                              position=int(frase["t"] * 1000))

    pista.export(salida, format="wav")
    return avisos


def voz_desde_clips(frases, duracion_total, salida, carpeta):
    """Coloca clips ya generados (ElevenLabs, grabación propia) en su timestamp.

    Por qué existe. `--voz` toma UN archivo y lo pega desde el segundo 0: sirve
    para una lectura corrida, pero se despega de los beats en cuanto el locutor
    respira distinto. Acá cada frase es su propio archivo y cae en su segundo
    exacto, igual que el TTS — que es lo único que mantiene la sincronía que
    tanto costó (práctica 7.23).

    La carpeta lleva un archivo por frase, numerado desde 01 en el orden del
    guion: 01.mp3, 02.mp3, … Se acepta mp3, wav, m4a y ogg.
    """
    avisos = []
    carpeta = Path(carpeta)
    pista = AudioSegment.silent(duration=int(duracion_total * 1000))
    tmp = Path(tempfile.mkdtemp(prefix="clips_"))

    for i, frase in enumerate(frases):
        candidatos = sorted(carpeta.glob(f"{i + 1:02d}.*"))
        candidatos = [c for c in candidatos
                      if c.suffix.lower() in (".mp3", ".wav", ".m4a", ".ogg")]
        if not candidatos:
            avisos.append(f"falta el audio {i + 1:02d} de la frase "
                          f"(t={frase['t']}s, \"{frase['texto'][:32]}…\")")
            continue
        seg = AudioSegment.from_file(str(candidatos[0]))

        fin_hueco = (frases[i + 1]["t"] - 0.15 if i + 1 < len(frases)
                     else duracion_total - 0.2)
        hueco = fin_hueco - frase["t"]
        if seg.duration_seconds > hueco > 0:
            factor = min(1.35, seg.duration_seconds / hueco)
            rapido = str(tmp / f"{i}_fit.wav")
            subprocess.run(
                ["ffmpeg", "-y", "-i", str(candidatos[0]), "-filter:a",
                 f"atempo={factor:.3f}", rapido], capture_output=True)
            seg = AudioSegment.from_file(rapido)
            if seg.duration_seconds > hueco + 0.4:
                avisos.append(
                    f"frase {i + 1} (t={frase['t']}s, \"{frase['texto'][:32]}…\") "
                    f"aún dura {seg.duration_seconds:.1f}s para un hueco de "
                    f"{hueco:.1f}s — regenerarla más corta")

        seg = seg.apply_gain(-1.0 - seg.max_dBFS)
        pista = pista.overlay(seg.fade_in(10).fade_out(30),
                              position=int(frase["t"] * 1000))

    pista.export(salida, format="wav")
    return avisos

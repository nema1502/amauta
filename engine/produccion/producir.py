"""Orquestador de producción: video mudo -> video 100 % producido con audio.

Toma la línea de tiempo del video (JSON), genera:
  1. la voz en off (edge-tts) colocada frase por frase en su timestamp
  2. la música sincronizada (cambios de acorde y crashes en cada sección)
  3. la mezcla final con ffmpeg: la música se agacha sola cuando hay voz
     (sidechain) y el conjunto se normaliza a -14 LUFS (nivel habitual de las apps de video)

Siempre deja DOS archivos:
  <salida>                 -> versión lista para publicar (con voz)
  <salida>_SIN_VOZ.mp4     -> solo música, para grabarle TU voz encima

Uso:
    python produccion/producir.py produccion/lineas_tiempo/mi_leccion_01.json
    python produccion/producir.py --todos
    # usar tu propia grabación en vez de la voz sintética:
    python produccion/producir.py <json> --voz mi_grabacion.wav
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "produccion"))

from musica import climas_por_defecto, componer, guardar  # noqa: E402
from voz import generar_voz, voz_desde_clips  # noqa: E402


def duracion_de(video):
    salida = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(video)], capture_output=True, text=True)
    return float(salida.stdout.strip())


MEZCLA = (
    # MÚSICA: pasa-altos a 80 Hz (quita el retumbe que en un altavoz de celular
    # se oye como zumbido, no como grave) + hueco de 3.5 dB en 900 Hz, que es
    # donde vive el cuerpo de la voz. Práctica estándar de mezcla voz+música.
    "[2:a]volume=0.20,highpass=f=80,"
    "equalizer=f=900:width_type=o:width=1.6:g=-3.5[mus];"
    # ratio=20 es el máximo que acepta ffmpeg; el resto del agachado se
    # consigue con el umbral bajo y con la música ya atenuada
    "[mus][1:a]sidechaincompress=threshold=0.008:ratio=20:attack=10:"
    "release=320[duck];"
    # VOZ: por debajo de 90 Hz no hay voz, solo ruido de fondo
    "[1:a]volume=1.25,highpass=f=90[voz];"
    # compresión suave ANTES de medir: baja el factor de cresta de los golpes
    # de música para que después se pueda subir el volumen sin saturar
    "[voz][duck]amix=inputs=2:duration=first:normalize=0,"
    "acompressor=threshold=0.089:ratio=3:attack=20:release=250[a]"
)


def _medir_loudnorm(ruta):
    """Primera pasada: mide el material para normalizar con precisión."""
    r = subprocess.run(
        ["ffmpeg", "-i", str(ruta), "-af",
         "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True)
    bloques = re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    return json.loads(bloques[-1]) if bloques else None


def mezclar(video, voz_wav, musica_wav, salida):
    """Mezcla en dos pasadas: una para medir y otra para normalizar exacto.

    loudnorm en una sola pasada estima sobre la marcha y suele quedar 1-1.5 dB
    corto del objetivo; con la medición previa el resultado cae en -14 LUFS.
    """
    tmp = Path(salida).parent / f".mezcla_{Path(salida).stem}.wav"
    try:
        r = subprocess.run(
            ["ffmpeg", "-y", "-i", str(video), "-i", str(voz_wav),
             "-i", str(musica_wav), "-filter_complex", MEZCLA,
             "-map", "[a]", "-c:a", "pcm_s16le", str(tmp)],
            capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(f"ffmpeg (mezcla) falló:\n{r.stderr[-1000:]}")

        # Ganancia calculada + limitador en vez del modo lineal de loudnorm:
        # ese modo se niega a subir si el pico real fuera a pasarse del techo,
        # y dejaba todos los videos 1.5-2 dB por debajo de -14 LUFS.
        m = _medir_loudnorm(tmp)
        if m:
            # El limitador controla el pico de MUESTRA, pero el estándar mide
            # el pico REAL (entre muestras), y el AAC lo empuja aún más: con
            # techo en -1 dBFS el resultado llegaba a +1.3 dBTP. Techo en
            # -3.5 dBFS (0.668) dejaba el pico en -1.1 dBTP en unos videos y
            # en -0.8 en otros: rozaba el límite según el contenido. Con 0.65
            # (-3.7 dBFS) queda margen en todos, y el volumen integrado casi
            # no se mueve porque lo fija la ganancia, no el techo.
            # -13.0 y no -14: el pasa-altos de 80 Hz quita energía y el
            # limitador recorta picos, así que el resultado cae ~1.5 dB
            ganancia = -12.3 - float(m["input_i"])
            # Limitar SOBREMUESTREANDO. El limitador mira muestras; el
            # estándar mide el pico REAL, que vive entre muestras. En el video
            # de MCP el pico de muestra estaba en -3.7 dBFS y el real salía a
            # -0.75 dBTP: 3 dB de sobrepico que a 44.1 kHz no se ven. Bajar el
            # techo no lo arreglaba (se probó 0.68 -> 0.65 y no se movió ni
            # 0.05 dB). A 4x el limitador sí los ve y los corta.
            af = (f"volume={ganancia:.2f}dB,"
                  f"aresample=176400,"
                  f"alimiter=limit=0.72:attack=5:release=60:level=disabled,"
                  f"aresample=44100")
        else:
            af = "loudnorm=I=-14:TP=-1.0:LRA=11"

        r = subprocess.run(
            ["ffmpeg", "-y", "-i", str(video), "-i", str(tmp), "-af", af,
             "-map", "0:v", "-map", "1:a", "-c:v", "copy",
             "-c:a", "aac", "-b:a", "192k", "-shortest", str(salida)],
            capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(f"ffmpeg (normalización) falló:\n{r.stderr[-1000:]}")
    finally:
        tmp.unlink(missing_ok=True)


def mezclar_sin_voz(video, musica_wav, salida):
    """Versión solo música, al nivel correcto para grabarle la voz encima."""
    filtro = "[1:a]volume=0.40,loudnorm=I=-18:TP=-2:LRA=11[a]"
    resultado = subprocess.run(
        ["ffmpeg", "-y", "-i", str(video), "-i", str(musica_wav),
         "-filter_complex", filtro, "-map", "0:v", "-map", "[a]",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
         str(salida)],
        capture_output=True, text=True)
    if resultado.returncode != 0:
        raise RuntimeError(f"ffmpeg falló:\n{resultado.stderr[-1000:]}")


def voz_propia(ruta_audio, duracion, destino):
    """Ajusta una grabación propia a la duración del video (recorta o rellena)."""
    from pydub import AudioSegment

    seg = AudioSegment.from_file(str(ruta_audio))
    objetivo = int(duracion * 1000)
    if len(seg) > objetivo:
        seg = seg[:objetivo]
    else:
        seg = seg + AudioSegment.silent(duration=objetivo - len(seg))
    seg = seg.apply_gain(-1.0 - seg.max_dBFS)
    seg.export(str(destino), format="wav")


def producir(ruta_json, mi_voz=None, clips=None):
    linea = json.loads(Path(ruta_json).read_text(encoding="utf-8"))
    video = RAIZ / linea["video"]
    if not video.exists():
        raise SystemExit(f"[!] No existe el video: {video}")

    dur = duracion_de(video)
    tmp = RAIZ / "produccion" / "tmp"
    tmp.mkdir(exist_ok=True)
    nombre = Path(ruta_json).stem
    voz_wav = tmp / f"{nombre}_voz.wav"
    musica_wav = tmp / f"{nombre}_musica.wav"
    salida = RAIZ / linea["salida"]
    salida_sin_voz = salida.with_name(salida.stem + "_SIN_VOZ.mp4")

    print(f"[{nombre}] video de {dur:.1f} s")
    if clips:
        print(f"[{nombre}] 1/3 colocando tus clips de {clips} en su timestamp…")
        for a in voz_desde_clips(linea["frases"], dur, str(voz_wav), clips):
            print(f"[{nombre}]   AVISO: {a}")
    elif mi_voz:
        print(f"[{nombre}] 1/3 usando TU grabación corrida: {mi_voz}")
        voz_propia(mi_voz, dur, voz_wav)
    else:
        print(f"[{nombre}] 1/3 voz en off "
              f"({linea.get('voz', 'es-MX-JorgeNeural')})…")
        for a in generar_voz(linea["frases"], dur, str(voz_wav),
                             voz=linea.get("voz", "es-MX-JorgeNeural"),
                             rate=linea.get("rate", "+8%")):
            print(f"[{nombre}]   AVISO: {a}")

    climas = linea.get("climas")
    if not climas:
        climas = climas_por_defecto(len(linea["secciones"]) + 1)
    print(f"[{nombre}] 2/3 música ({linea.get('bpm', 122)} BPM) "
          f"climas: {' → '.join(climas)}")
    guardar(componer(dur, linea.get("bpm", 122), linea["secciones"],
                     climas=climas, sfx=linea.get("sfx")),
            str(musica_wav))

    print(f"[{nombre}] 3/3 mezclas…")
    mezclar(video, voz_wav, musica_wav, salida)
    mezclar_sin_voz(video, musica_wav, salida_sin_voz)
    print(f"[{nombre}] LISTO -> {salida.relative_to(RAIZ)}")
    print(f"[{nombre}]          {salida_sin_voz.relative_to(RAIZ)} "
          f"(solo música, para tu voz)")
    return salida


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("linea", nargs="?", help="JSON de línea de tiempo")
    parser.add_argument("--todos", action="store_true",
                        help="producir todas las líneas de tiempo")
    parser.add_argument("--voz", help="tu grabación corrida (wav/mp3) en vez del TTS")
    parser.add_argument("--clips", help="carpeta con un audio por frase "
                                        "(01.mp3, 02.mp3…) — ElevenLabs o tu voz, "
                                        "colocado en el timestamp de cada frase")
    args = parser.parse_args()

    if args.todos:
        rutas = sorted((RAIZ / "produccion" / "lineas_tiempo").glob("*.json"))
    elif args.linea:
        rutas = [Path(args.linea)]
    else:
        parser.error("indica un JSON o usa --todos")

    if (args.voz or args.clips) and len(rutas) > 1:
        parser.error("--voz y --clips solo aplican a una línea de tiempo")
    if args.voz and args.clips:
        parser.error("--voz y --clips son excluyentes: o una lectura corrida "
                     "o un archivo por frase")

    for ruta in rutas:
        producir(ruta, mi_voz=args.voz, clips=args.clips)


if __name__ == "__main__":
    main()

"""Parte un audio corrido en un clip por frase, cortando por los silencios.

Para qué. En el plan gratis de ElevenLabs las voces de la biblioteca (El
Faraón, por ejemplo) **solo se pueden usar desde la web**: la API las rechaza
con `paid_plan_required`. Pero generar 24 audios a mano es un castigo.

La salida: se pega UNA sola vez el archivo `_VOZ_UN_BLOQUE.txt`, que lleva
`<break time="1.5s" />` entre frase y frase, se descarga el único mp3 y esto
lo parte en 01.mp3, 02.mp3, … listos para `producir.py --clips`.

    python produccion/partir_voz.py produccion/lineas_tiempo/mi_leccion_02.json \\
        --audio ~/Descargas/ElevenLabs_xxx.mp3

Si el número de trozos no coincide con el de frases, **no adivina**: dice
cuántos encontró y con qué umbral, para ajustar y volver a intentar. Un
partidor que se equivoca en silencio es peor que no tenerlo.
"""

import argparse
import json
from pathlib import Path

from pydub import AudioSegment
from pydub.silence import detect_nonsilent

RAIZ = Path(__file__).resolve().parent.parent
CLIPS = RAIZ / "produccion" / "clips"


def partir(audio, n_esperado, silencio_ms, umbral_db):
    """Corta por silencios y RECONCILIA con el número de frases esperado.

    Detectar por umbral nunca da justo: una frase con punto en el medio ("La
    cuenta estuvo bien. El dato estaba mal.") tiene adentro una pausa tan
    larga como la que separa dos frases, y sale partida en dos. Bajar el
    umbral tampoco sirve: entonces se pegan frases distintas.

    Como el número de frases SÍ se conoce, se resuelve sin adivinar: se corta
    fino y después se van uniendo los trozos separados por el silencio MÁS
    CORTO hasta llegar a la cuenta. Los silencios cortos son las pausas de
    adentro de una frase; los largos, los `<break>` que separan frases.
    """
    tramos = detect_nonsilent(audio, min_silence_len=silencio_ms,
                              silence_thresh=audio.dBFS + umbral_db,
                              seek_step=5)
    while len(tramos) > n_esperado > 0:
        huecos = [(tramos[i + 1][0] - tramos[i][1], i)
                  for i in range(len(tramos) - 1)]
        _, i = min(huecos)                     # el silencio más corto: es interno
        tramos[i] = (tramos[i][0], tramos[i + 1][1])
        del tramos[i + 1]
    # un poco de aire a cada lado para no comerse consonantes iniciales
    return [(max(0, a - 60), min(len(audio), b + 90)) for a, b in tramos]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("linea", help="JSON de línea de tiempo")
    ap.add_argument("--audio", required=True, help="el mp3/wav corrido")
    ap.add_argument("--silencio", type=int, default=700,
                    help="ms de silencio que separan una frase de la otra")
    ap.add_argument("--umbral", type=float, default=-16.0,
                    help="dB bajo el promedio para considerar silencio")
    args = ap.parse_args()

    linea = json.loads(Path(args.linea).read_text(encoding="utf-8"))
    frases = linea["frases"]
    nombre = Path(args.linea).stem
    audio = AudioSegment.from_file(args.audio)

    tramos = partir(audio, len(frases), args.silencio, args.umbral)
    print(f"audio de {len(audio) / 1000:.1f} s · {len(tramos)} trozos "
          f"detectados · {len(frases)} frases esperadas")

    if len(tramos) != len(frases):
        print("\n[!] no coinciden. Probá ajustando:")
        for s in (1200, 1000, 800, 600, 400):
            n = len(partir(audio, len(frases), s, args.umbral))
            marca = "  <-- este" if n == len(frases) else ""
            print(f"      --silencio {s}  ->  {n} trozos{marca}")
        print("\n    Si ninguno da, regenerá el audio asegurándote de que el "
              "texto lleve\n    los <break time=\"1.5s\" /> entre frases "
              "(archivo _VOZ_UN_BLOQUE.txt).")
        raise SystemExit(1)

    destino = CLIPS / nombre
    destino.mkdir(parents=True, exist_ok=True)
    for i, ((a, b), f) in enumerate(zip(tramos, frases), 1):
        trozo = audio[a:b]
        trozo.export(destino / f"{i:02d}.mp3", format="mp3")
        hueco = ((frases[i]["t"] - 0.15 - f["t"]) if i < len(frases) else 99)
        aviso = "  <-- NO CABE" if trozo.duration_seconds > hueco + 0.4 else ""
        print(f"  {i:02d}  {trozo.duration_seconds:4.1f}s "
              f"(máx {hueco:4.1f}s)  {f['texto'][:40]}{aviso}")

    print(f"\n{len(tramos)} clips en {destino.relative_to(RAIZ)}")
    print(f"Ahora:  python produccion/producir.py {args.linea} "
          f"--clips {destino.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()

"""Saca el texto de la voz en off para generarlo fuera (ElevenLabs, grabación).

Escribe dos cosas, porque sirven para cosas distintas:

  <serie>_NN_VOZ_POR_FRASE.txt   una frase por línea, numerada, con el segundo
                                 en que entra y **cuánto puede durar como
                                 máximo**. Es el que mantiene la sincronía:
                                 se genera un audio por frase y se guardan
                                 como 01.mp3, 02.mp3… en una carpeta.

  <serie>_NN_VOZ_CORRIDA.txt     todo el texto seguido, para escucharlo de una
                                 o para una lectura continua. NO mantiene la
                                 sincronía: se despega de los beats.

Uso:
    python produccion/guion_para_voz.py produccion/lineas_tiempo/mi_leccion_02.json
"""

import argparse
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "produccion" / "guiones_voz"


def duracion_de_video(linea):
    """La última frase se mide contra el final del video, no contra otra frase."""
    import subprocess
    video = RAIZ / linea["video"]
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "format=duration", "-of", "csv=p=0", str(video)],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("linea", help="JSON de línea de tiempo")
    args = ap.parse_args()

    linea = json.loads(Path(args.linea).read_text(encoding="utf-8"))
    frases = linea["frases"]
    dur = duracion_de_video(linea)
    nombre = Path(args.linea).stem
    SALIDA.mkdir(parents=True, exist_ok=True)

    # --- una por frase, con su límite de duración
    L = [f"VOZ EN OFF · {nombre}",
         f"video de {dur:.1f} s · {len(frases)} frases", "",
         "Generá UN audio por línea y guardalos como 01.mp3, 02.mp3, … en una",
         "carpeta. Después:",
         "",
         f"    python produccion/producir.py {args.linea} --clips <carpeta>",
         "",
         "La columna 'máx' es lo que puede durar cada audio sin pisar la",
         "siguiente frase. Si te sale más largo, acortá el texto y regeneralo:",
         "acelerarlo se nota.",
         "", "-" * 68, ""]
    for i, f in enumerate(frases):
        fin = (frases[i + 1]["t"] - 0.15 if i + 1 < len(frases) else dur - 0.2)
        L.append(f"{i + 1:02d}   entra en {f['t']:>5.1f} s   ·   máx "
                 f"{fin - f['t']:.1f} s")
        L.append(f"     {f['texto']}")
        L.append("")
    (SALIDA / f"{nombre}_VOZ_POR_FRASE.txt").write_text("\n".join(L),
                                                        encoding="utf-8")

    # --- texto corrido
    corrido = " ".join(f["texto"] for f in frases)
    (SALIDA / f"{nombre}_VOZ_CORRIDA.txt").write_text(corrido + "\n",
                                                      encoding="utf-8")

    # --- un solo bloque con las pausas marcadas, para pegar UNA VEZ en la web
    # de ElevenLabs y después partirlo automáticamente (partir_voz.py). Es la
    # vía que permite usar una voz de la biblioteca en el plan gratis, donde la
    # API las bloquea. La pausa de 1,5 s es la marca de corte: tiene que ser más
    # larga que cualquier respiración natural para que el partidor no se pierda.
    sep = '\n<break time="1.5s" />\n'
    bloque = sep.join(f["texto"] for f in frases)
    (SALIDA / f"{nombre}_VOZ_UN_BLOQUE.txt").write_text(bloque + "\n",
                                                        encoding="utf-8")

    print(f"  {(SALIDA / f'{nombre}_VOZ_POR_FRASE.txt').relative_to(RAIZ)}")
    print(f"  {(SALIDA / f'{nombre}_VOZ_CORRIDA.txt').relative_to(RAIZ)}")
    print(f"  {(SALIDA / f'{nombre}_VOZ_UN_BLOQUE.txt').relative_to(RAIZ)}")
    print(f"\n  {len(frases)} frases · {len(corrido)} caracteres en total")


if __name__ == "__main__":
    main()

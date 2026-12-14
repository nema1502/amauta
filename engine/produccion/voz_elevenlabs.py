"""Genera la voz en off con ElevenLabs, UNA FRASE POR ARCHIVO.

Por qué una por archivo y no un bloque: la sincronía del canal se sostiene
porque cada frase entra en su segundo exacto (práctica 7.23). Un audio corrido
respira distinto y se despega de los beats a los pocos segundos.

Deja los clips numerados listos para `producir.py --clips`:

    python produccion/voz_elevenlabs.py produccion/lineas_tiempo/mi_serie_02.json
    python produccion/producir.py produccion/lineas_tiempo/mi_serie_02.json \\
        --clips produccion/clips/mi_serie_02

La voz se elige por nombre de la biblioteca pública o por id. Las voces
compartidas hay que agregarlas a la cuenta antes de poder usarlas: eso lo
hace este script solo.

La clave vive en `.env` (ignorado por git) y nunca se escribe en las salidas.
"""

import argparse
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CLIPS = RAIZ / "produccion" / "clips"
API = "https://api.elevenlabs.io/v1/"

# Multilingual v2 es el que mejor pronuncia español; los modelos "turbo"
# atropellan las cifras, que en este canal son medio guion.
MODELO = "eleven_multilingual_v2"


def clave():
    env = RAIZ / ".env"
    for linea in env.read_text(encoding="utf-8").splitlines():
        if linea.strip().startswith("ELEVENLABS_API_KEY="):
            return linea.split("=", 1)[1].strip()
    raise SystemExit("falta ELEVENLABS_API_KEY en .env (y NO se sube a git)")


def pedir(ruta, k, datos=None, binario=False, metodo=None):
    cab = {"xi-api-key": k}
    cuerpo = None
    if datos is not None:
        cuerpo = json.dumps(datos).encode()
        cab["Content-Type"] = "application/json"
    r = urllib.request.Request(API + ruta, data=cuerpo, headers=cab,
                               method=metodo)
    with urllib.request.urlopen(r, timeout=180) as resp:
        bruto = resp.read()
    return bruto if binario else json.loads(bruto.decode())


def resolver_voz(nombre_o_id, k):
    """Devuelve el voice_id usable, agregando la voz compartida si hace falta."""
    mias = {v["name"]: v["voice_id"] for v in pedir("voices", k)["voices"]}
    if nombre_o_id in mias.values():
        return nombre_o_id
    if nombre_o_id in mias:
        return mias[nombre_o_id]

    d = pedir("shared-voices?" + urllib.parse.urlencode(
        {"search": nombre_o_id, "page_size": "20"}), k)
    for v in d.get("voices", []):
        if nombre_o_id in (v.get("voice_id"), v.get("name")):
            if v["voice_id"] in mias.values():
                return v["voice_id"]
            print(f"  agregando la voz compartida «{v['name']}» a tu cuenta…")
            nueva = pedir(
                f"voices/add/{v['public_owner_id']}/{v['voice_id']}", k,
                datos={"new_name": v["name"]})
            return nueva.get("voice_id", v["voice_id"])
    raise SystemExit(f"no encontré la voz «{nombre_o_id}»")


def sintetizar(texto, voz_id, k, destino, estabilidad, similitud):
    audio = pedir(
        f"text-to-speech/{voz_id}?output_format=mp3_44100_128", k,
        datos={"text": texto, "model_id": MODELO,
               "voice_settings": {"stability": estabilidad,
                                  "similarity_boost": similitud,
                                  "style": 0.0, "use_speaker_boost": True}},
        binario=True)
    Path(destino).write_bytes(audio)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("linea", help="JSON de línea de tiempo")
    ap.add_argument("--voz", default="El Faraón - Powerful and Resonant",
                    help="nombre de la biblioteca pública o voice_id")
    ap.add_argument("--estabilidad", type=float, default=0.5)
    ap.add_argument("--similitud", type=float, default=0.85)
    ap.add_argument("--desde", type=int, default=1,
                    help="regenerar solo desde esta frase (para arreglar una)")
    ap.add_argument("--hasta", type=int, default=0)
    args = ap.parse_args()

    k = clave()
    linea = json.loads(Path(args.linea).read_text(encoding="utf-8"))
    frases = linea["frases"]
    nombre = Path(args.linea).stem
    destino = CLIPS / nombre
    destino.mkdir(parents=True, exist_ok=True)

    sub = pedir("user/subscription", k)
    usados, tope = sub.get("character_count", 0), sub.get("character_limit", 0)
    total = sum(len(f["texto"]) for f in frases)
    print(f"plan {sub.get('tier')} · {usados}/{tope} caracteres usados")
    print(f"este guion gasta {total} caracteres en {len(frases)} frases")
    if tope and usados + total > tope:
        raise SystemExit(f"[!] no alcanzan los caracteres: faltan "
                         f"{usados + total - tope}")

    voz_id = resolver_voz(args.voz, k)
    print(f"voz: {args.voz}  ({voz_id})\n")

    hasta = args.hasta or len(frases)
    for i, f in enumerate(frases, 1):
        if not (args.desde <= i <= hasta):
            continue
        salida = destino / f"{i:02d}.mp3"
        for intento in range(3):
            try:
                sintetizar(f["texto"], voz_id, k, salida,
                           args.estabilidad, args.similitud)
                break
            except urllib.error.HTTPError as e:
                if intento == 2:
                    raise SystemExit(f"[!] frase {i}: {e.code} "
                                     f"{e.read().decode()[:200]}")
                time.sleep(2 * (intento + 1))
        print(f"  {i:02d}  {salida.stat().st_size / 1024:5.0f} KB  "
              f"{f['texto'][:46]}")
        time.sleep(0.25)

    print(f"\n{len(list(destino.glob('*.mp3')))} clips en "
          f"{destino.relative_to(RAIZ)}")
    print(f"Ahora:  python produccion/producir.py {args.linea} "
          f"--clips {destino.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()

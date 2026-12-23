"""Verifica que el guion de una lección respondió la lista de revisión (7 preguntas).

No juzga si la respuesta es buena: eso lo hace una persona. Lo que garantiza es
que nadie se salte la lista sin darse cuenta, que es como se cuela una lección
floja: no porque alguien decidiera ignorarla, sino porque nadie la miró.

El guion lleva una tabla bajo un encabezado "Lista de revisión", con una fila
por pregunta: número, pregunta, veredicto (SÍ / NO / DUDOSO) y el porqué.

Si se pasa el perfil cultural (--perfil), también revisa que el texto del guion
no mencione nada de lo que la comunidad pidió evitar (campo `avoid[].keywords`
del perfil). Es la regla "la cultura la decide la comunidad" hecha chequeo.
Cada palabra clave coincide con el INICIO de una palabra («ceremonia» detecta
«ceremonias»): las palabras clave muy cortas darían falsos positivos.

Uso:
    python auditor/auditar_guion.py guion.md
    python auditor/auditar_guion.py guion.md --perfil perfiles/valle-ejemplo/profile.json

Sale con código 1 si hay errores (un NO, una pregunta sin responder, o una
palabra que el perfil pide evitar). DUDOSO es un aviso: una persona decide.
"""

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

# El orden importa. Cada pregunta se busca por una palabra clave de su
# enunciado, no por el texto exacto: así sobrevive a que se reescriba la
# pregunta sin cambiar el sentido.
PREGUNTAS = [
    ("objetivo",   "1 · ¿cubre un objetivo del currículo, citado con su referencia?"),
    ("ancla",      "2 · ¿parte de algo que el estudiante ya vive? (el ancla)"),
    ("perfil",     "3 · ¿habla desde el perfil cultural? (idioma, lugares, formas de explicar)"),
    ("evita",      "4 · ¿respeta lo que el perfil pide evitar?"),
    ("fuentes",    "5 · ¿cada dato y cada imagen tiene fuente y licencia?"),
    ("pausa",      "6 · ¿tiene una pausa para comprobar que entendieron?"),
    ("accesib",    "7 · ¿se entiende sin sonido y en una pantalla pequeña? (accesibilidad)"),
]

VEREDICTOS = {"si": "SÍ", "no": "NO", "dudoso": "DUDOSO"}
MIN_PORQUE = 40   # caracteres: un "porque sí" no cuenta como explicación

# Para identificar una fila SIN número: la clave más específica primero, porque
# las preguntas 3 y 4 comparten la palabra «perfil».
ORDEN_CLAVES = ["evita", "objetivo", "ancla", "perfil", "fuentes", "pausa",
                "accesib"]


def sin_acentos(s):
    return "".join(c for c in unicodedata.normalize("NFD", s)
                   if unicodedata.category(c) != "Mn").lower()


def veredicto_de(celda):
    """SÍ / NO / DUDOSO si la celda es un veredicto (admite **negritas** y emojis)."""
    solo_letras = re.sub(r"[^a-z]", "", sin_acentos(celda))
    return VEREDICTOS.get(solo_letras)


def partir_fila(linea):
    """Celdas de una fila de tabla markdown, o None si no es una fila."""
    linea = linea.strip()
    if not (linea.startswith("|") and linea.endswith("|")):
        return None
    celdas = [c.strip() for c in linea.strip("|").split("|")]
    if all(re.fullmatch(r":?-{3,}:?", c) for c in celdas if c):
        return None   # la fila separadora |---|---|
    return celdas


def separar_lista(texto):
    """(texto_del_guion, bloque_de_la_lista). La lista no cuenta como contenido."""
    m = re.search(r"^##+\s*Lista de revisi[oó]n.*?$(.*?)(?=^##?\s|\Z)",
                  texto, re.M | re.S | re.I)
    if not m:
        return texto, None
    cuerpo = texto[:m.start()] + texto[m.end():]
    return cuerpo, m.group(1)


def pregunta_de(celdas):
    """Índice (0-6) de la pregunta que responde una fila, o None.

    Primero por el número de la primera celda; si no lo hay, por la palabra
    clave del enunciado.
    """
    m = re.match(r"\s*(\d)\s*$", celdas[0])
    if m and 1 <= int(m.group(1)) <= len(PREGUNTAS):
        return int(m.group(1)) - 1
    enunciado = sin_acentos(" ".join(celdas[:2]))
    for clave in ORDEN_CLAVES:
        if clave in enunciado:
            return next(i for i, (k, _) in enumerate(PREGUNTAS) if k == clave)
    return None


def revisar_lista(bloque):
    """Devuelve (errores, avisos) de la tabla de preguntas."""
    errores, avisos = [], []
    filas = [f for f in (partir_fila(l) for l in bloque.splitlines()) if f]
    encontradas = {}
    for celdas in filas:
        i = pregunta_de(celdas)
        if i is not None and i not in encontradas:
            encontradas[i] = celdas

    for i, (_, nombre) in enumerate(PREGUNTAS):
        celdas = encontradas.get(i)
        if celdas is None:
            errores.append(f"no está respondida la pregunta {nombre}")
            continue
        pos = next((j for j, c in enumerate(celdas) if veredicto_de(c)), None)
        if pos is None:
            errores.append(f"la pregunta {nombre} no tiene veredicto "
                           f"(SÍ / NO / DUDOSO)")
            continue
        veredicto = veredicto_de(celdas[pos])
        porque = " ".join(celdas[pos + 1:]).strip()
        if len(porque) < MIN_PORQUE:
            errores.append(f"la pregunta {nombre} tiene veredicto pero no "
                           f"explica por qué (menos de {MIN_PORQUE} caracteres)")
        if veredicto == "NO":
            errores.append(f"la pregunta {nombre} tiene un NO: la lección no "
                           f"se produce todavía, se arregla el guion primero")
        elif veredicto == "DUDOSO":
            avisos.append(f"la pregunta {nombre} está en DUDOSO: una persona "
                          f"debe decidirla antes de aprobar")
    return errores, avisos


def palabras_a_evitar(ruta_perfil):
    """[(tema, palabra_clave)] desde el perfil cultural."""
    # utf-8-sig: los editores de Windows suelen guardar JSON con BOM
    perfil = json.loads(Path(ruta_perfil).read_text(encoding="utf-8-sig"))
    pares = []
    for item in perfil.get("avoid", []):
        for palabra in item.get("keywords", []):
            pares.append((item.get("topic", "?"), palabra))
    return pares


def revisar_perfil(cuerpo, ruta_perfil):
    """Errores si el guion nombra algo que el perfil pide evitar."""
    errores = []
    texto = sin_acentos(cuerpo)
    for tema, palabra in palabras_a_evitar(ruta_perfil):
        # coincide por PREFIJO de palabra: «ceremonia» detecta «ceremonias»
        if re.search(r"\b" + re.escape(sin_acentos(palabra)), texto):
            errores.append(f"el guion menciona «{palabra}», que el perfil pide "
                           f"evitar ({tema})")
    return errores


def auditar(ruta, ruta_perfil=None):
    """Devuelve (errores, avisos) para un guion."""
    texto = Path(ruta).read_text(encoding="utf-8")
    cuerpo, bloque = separar_lista(texto)
    if bloque is None:
        return ["falta la sección '## Lista de revisión (7 preguntas)'"], []
    errores, avisos = revisar_lista(bloque)
    if ruta_perfil:
        errores += revisar_perfil(cuerpo, ruta_perfil)
    return errores, avisos


def main():
    ap = argparse.ArgumentParser(description="Auditor de guion de lección")
    ap.add_argument("guion", help="ruta del guion (.md)")
    ap.add_argument("--perfil", help="perfil cultural (profile.json) contra el "
                                     "que se revisa lo que debe evitarse")
    args = ap.parse_args()

    errores, avisos = auditar(args.guion, args.perfil)
    print()
    print(f"== {Path(args.guion).name} ==")
    for e in errores:
        print(f"  [ERROR] {e}")
    for a in avisos:
        print(f"  [AVISO] {a}")
    estado = "RECHAZADO" if errores else "APROBADO"
    print(f"  -> {estado}: {len(errores)} errores, {len(avisos)} avisos")
    sys.exit(1 if errores else 0)


if __name__ == "__main__":
    main()

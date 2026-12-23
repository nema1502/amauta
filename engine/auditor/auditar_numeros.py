"""Rehace las igualdades numéricas de una lección (1/4 + 1/4 = 2/4).

Un modelo de IA puede escribir una cuenta falsa con total seguridad, y una
persona cansada puede no verla. Este auditor no usa ningún modelo: calcula cada
igualdad con fracciones exactas.

Solo juzga lo que puede leer completo. Si a la igualdad la acompañan letras,
huecos, paréntesis o palabras que la cambian («la mitad de 8 = 4»), no la juzga:
avisa para que la revise una persona. Prefiere callar antes que acusar en falso.

Uso:
    python auditor/auditar_numeros.py guion.md
    python auditor/auditar_numeros.py lesson.json

La «Lista de revisión» del guion no se audita: ahí escribe quien revisa.
Sale con código 1 si alguna igualdad es falsa.
"""

import argparse
import json
import re
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from auditar_guion import separar_lista  # noqa: E402

FRACCIONES_UNICODE = {"½": "1/2", "⅓": "1/3", "⅔": "2/3", "¼": "1/4",
                      "¾": "3/4", "⅕": "1/5", "⅙": "1/6", "⅛": "1/8"}

# «1.000» es mil (miles con punto); «0,5» y «0.5» son decimales.
NUMERO = r"(?:\d{1,3}(?:\.\d{3})+(?:,\d+)?(?!\d)|\d+(?:[.,]\d+)?)"
TERMINO = (r"(?:\d+[ \t]+\d+[ \t]*/[ \t]*\d+"          # número mixto: 1 1/2
           r"|\d+[ \t]*/[ \t]*\d+"                      # fracción
           r"|" + NUMERO + r"(?:[ \t]*%)?)")            # entero, decimal, %
OPERADOR = r"(?:[+\-−–×·*÷]|(?<=\s)[x:](?=\s)|(?<=\s)de(?=\s))"
EXPRESION = TERMINO + r"(?:\s*" + OPERADOR + r"\s*" + TERMINO + r")*"
CADENA = re.compile(EXPRESION + r"(?:\s*[=≠]\s*" + EXPRESION + r")+")
UNIDAD = re.compile("(" + TERMINO + ")|(" + OPERADOR + ")")

SIGNOS = set("+-−–×·*÷/=≠<>≤≥_()^√")
PALABRAS_QUE_OPERAN = {"de", "del", "of", "más", "mas", "menos", "por",
                       "entre", "y", "plus", "minus", "times", "and", "x"}


class NoSePuedeJuzgar(Exception):
    pass


def valor(termino):
    texto = termino.strip()
    porcentaje = texto.endswith("%")
    if porcentaje:
        texto = texto[:-1].strip()
    mixto = re.fullmatch(r"(\d+)\s+(\d+)\s*/\s*(\d+)", texto)
    if mixto:
        entero, num, den = map(int, mixto.groups())
        resultado = entero + Fraction(num, den)
    elif "/" in texto:
        num, den = (int(p) for p in texto.split("/"))
        resultado = Fraction(num, den)
    else:
        if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?", texto):
            texto = texto.replace(".", "")
        resultado = Fraction(texto.replace(",", "."))
    return resultado / 100 if porcentaje else resultado


def evaluar(expresion):
    """Valor exacto de una expresión; × y ÷ antes que + y −."""
    terminos, operadores = [], []
    for termino, operador in UNIDAD.findall(expresion):
        if termino:
            terminos.append(termino)
        else:
            operadores.append(operador)
    if len(terminos) != len(operadores) + 1:
        raise NoSePuedeJuzgar(expresion)
    sumandos = [valor(terminos[0])]
    signos = []
    for i, (op, siguiente) in enumerate(zip(operadores, terminos[1:])):
        v = valor(siguiente)
        if op in ("×", "·", "*", "x"):
            sumandos[-1] *= v
        elif op in ("÷", ":"):
            sumandos[-1] /= v
        elif op == "de":
            # «1/4 de 8» y «25 % de 8» son productos; «4 de 8» no lo es
            if not ("/" in terminos[i] or "%" in terminos[i]):
                raise NoSePuedeJuzgar(expresion)
            sumandos[-1] *= v
        else:
            signos.append(1 if op == "+" else -1)
            sumandos.append(v)
    total = sumandos[0]
    for signo, v in zip(signos, sumandos[1:]):
        total += signo * v
    return total


def _es_pregunta(linea, i, j):
    return linea[:i].rstrip().endswith("¿") or linea[j:].lstrip().startswith("?")


def _contexto_ambiguo(linea, i, j):
    """¿Hay algo pegado que cambie lo que la igualdad dice?"""
    antes = linea[:i].rstrip()
    despues = linea[j:].lstrip()
    if antes:
        if antes[-1] in SIGNOS or antes[-1].isdigit():
            return True
        if antes[-1].isalpha() and not linea[i - 1].isspace():
            return True
        ultima = re.search(r"[^\W\d_]+$", antes)
        if ultima and ultima.group(0).lower() in PALABRAS_QUE_OPERAN:
            return True
    if despues:
        if despues[0] in SIGNOS or despues[0] in "²³":
            return True
        if linea[j].isalpha():
            return True
        primera = re.match(r"([^\W\d_]+)\s*\d", despues)
        if primera and primera.group(1).lower() in PALABRAS_QUE_OPERAN:
            return True
    return False


def revisar_linea(linea):
    """(errores, avisos, comprobadas) de un trozo de texto."""
    for simbolo, fraccion in FRACCIONES_UNICODE.items():
        linea = re.sub(r"(?<=\d)" + simbolo, " " + fraccion, linea)
        linea = linea.replace(simbolo, fraccion)
    errores, avisos, comprobadas, vistas = [], [], 0, 0
    for m in CADENA.finditer(linea):
        vistas += 1
        cadena = m.group(0).strip()
        if _es_pregunta(linea, m.start(), m.end()):
            continue
        if _contexto_ambiguo(linea, m.start(), m.end()):
            avisos.append(f"no pude comprobar «{linea.strip()}»: revisar a mano")
            continue
        trozos = re.split(r"\s*([=≠])\s*", cadena)
        try:
            valores = [evaluar(t) for t in trozos[0::2]]
        except ZeroDivisionError:
            errores.append(f"«{cadena}» divide entre cero")
            continue
        except NoSePuedeJuzgar:
            avisos.append(f"no pude comprobar «{cadena}»: revisar a mano")
            continue
        comprobadas += 1
        for k, signo in enumerate(trozos[1::2]):
            iguales = valores[k] == valores[k + 1]
            if iguales != (signo == "="):
                left, right = trozos[2 * k], trozos[2 * k + 2]
                if signo == "≠":
                    detail = f"los dos lados valen {valores[k]}"
                elif right == str(valores[k + 1]):
                    detail = f"{left} vale {valores[k]}, no {right}"
                else:
                    detail = (f"{left} vale {valores[k]} y {right} vale "
                              f"{valores[k + 1]}")
                errores.append(f"«{cadena}» es falsa: {detail}")
                break
    if not vistas and re.search(r"\d[^=]*=[^=]*\d", linea):
        avisos.append(f"no pude comprobar «{linea.strip()}»: revisar a mano")
    return errores, avisos, comprobadas


def trozos_de_markdown(texto):
    """(número de línea, trozo) sin la lista de revisión; las tablas, por celda."""
    cuerpo, bloque = separar_lista(texto)
    saltadas = set()
    if bloque is not None:
        inicio = texto.index(bloque)
        primera = texto.count("\n", 0, inicio) + 1
        saltadas = set(range(primera, primera + bloque.count("\n") + 1))
    for numero, linea in enumerate(texto.splitlines(), 1):
        if numero in saltadas:
            continue
        partes = linea.split("|") if linea.lstrip().startswith("|") else [linea]
        for parte in partes:
            yield numero, parte


def trozos_de_json(dato, ruta=""):
    if isinstance(dato, str):
        yield ruta, dato
    elif isinstance(dato, dict):
        for clave, v in dato.items():
            yield from trozos_de_json(v, f"{ruta}.{clave}" if ruta else clave)
    elif isinstance(dato, list):
        for i, v in enumerate(dato):
            yield from trozos_de_json(v, f"{ruta}[{i}]")


def revisar_trozos(trozos):
    errores, avisos, comprobadas = [], [], 0
    for donde, trozo in trozos:
        e, a, n = revisar_linea(trozo)
        lugar = f"línea {donde}" if isinstance(donde, int) else donde
        errores += [f"{lugar}: {x}" for x in e]
        avisos += [f"{lugar}: {x}" for x in a]
        comprobadas += n
    return errores, avisos, comprobadas


def auditar(ruta):
    """(errores, avisos, comprobadas) de un guion .md o una lección .json."""
    texto = Path(ruta).read_text(encoding="utf-8-sig")
    if Path(ruta).suffix.lower() == ".json":
        return revisar_trozos(trozos_de_json(json.loads(texto)))
    return revisar_trozos(trozos_de_markdown(texto))


def main():
    ap = argparse.ArgumentParser(description="Auditor de igualdades numéricas")
    ap.add_argument("leccion", help="guion (.md) o lección (.json)")
    args = ap.parse_args()
    sys.stdout.reconfigure(errors="replace")   # consolas sin «≠» ni «−»

    errores, avisos, comprobadas = auditar(args.leccion)
    print()
    print(f"== {Path(args.leccion).name} ==")
    for e in errores:
        print(f"  [ERROR] {e}")
    for a in avisos:
        print(f"  [AVISO] {a}")
    print(f"  {comprobadas} igualdades comprobadas")
    estado = "RECHAZADO" if errores else "APROBADO"
    print(f"  -> {estado}: {len(errores)} errores, {len(avisos)} avisos")
    sys.exit(1 if errores else 0)


if __name__ == "__main__":
    main()

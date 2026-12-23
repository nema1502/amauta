"""Capsule format 0.1: a short vertical lesson, as data.

A capsule is five moments, always in this order:

    anchor   something the student already lives, taken from the profile
    idea     the concept
    example  the concept at work
    check    a question, time to think, then the answer
    close    the one sentence to take home

The same `timeline()` builds the timed script a person reviews and the video
(see capsule_scene.py), so the two cannot drift apart.

Standard library only: the agent, the tests and CI use it without Manim.
Messages about lesson content are in Spanish: the person reviewing reads them,
and so does the model when it is asked to fix a draft.
"""

import re
import unicodedata

VERSION = "0.1"
KINDS = ("anchor", "idea", "example", "check", "close")
VISUALS = ("whole", "pie", "compare", "groups", "none")
WRAP = 30              # characters that fit one row without shrinking
MAX_LINE = 2 * WRAP - 4    # a longer field would not fit in two rows
MAX_CLOSE_LINE = 40    # the closing sentence is set larger
TOP_ROWS = 3           # rows that fit above the drawing
CLOSE_ROWS = 4
MAX_SUBJECT = 30
MAX_TITLE = 80

RANGES = {
    "parts": (2, 12), "shaded": (0, 12),
    "other_parts": (2, 12), "other_shaded": (0, 12),
    "groups": (1, 6), "per_group": (1, 8),
}
NEEDS = {
    "whole": (), "none": (), "pie": ("parts", "shaded"),
    "compare": ("parts", "shaded", "other_parts", "other_shaded"),
    "groups": ("groups", "per_group"),
}

CHECKLIST = (
    "¿Cubre un objetivo del currículo, citado con su referencia?",
    "¿Parte de algo que el estudiante ya vive? (el ancla)",
    "¿Habla desde el perfil cultural? (idioma, lugares, formas de explicar)",
    "¿Respeta lo que el perfil pide evitar?",
    "¿Cada dato y cada imagen tiene fuente y licencia?",
    "¿Tiene una pausa para comprobar que entendieron?",
    "¿Se entiende sin sonido y en una pantalla pequeña? (accesibilidad)",
)


def schema():
    """JSON schema of what a model must write. `validate()` has the last word.

    It sets no maximum length on purpose: a length limit inside a constrained
    grammar makes the model stop mid-word. Lengths are checked afterwards and
    the model is asked to rewrite the line.
    """
    line = {"type": "string"}
    visual_properties = {"type": {"enum": list(VISUALS)}}
    for name, (low, high) in RANGES.items():
        visual_properties[name] = {"type": "integer", "minimum": low,
                                   "maximum": high}
    beat = {
        "type": "object",
        "properties": {
            "kind": {"enum": list(KINDS)},
            "lines": {"type": "array", "items": line,
                      "minItems": 1, "maxItems": 3},
            "visual": {"type": "object", "properties": visual_properties,
                       "required": ["type"], "additionalProperties": False},
            "below": line,
            "key": line,
            "answer": line,
        },
        "required": ["kind", "lines", "visual", "below", "key", "answer"],
        "additionalProperties": False,
    }
    return {
        "type": "object",
        "properties": {
            "title": {"type": "string"},
            "subject": {"type": "string"},
            "beats": {"type": "array", "items": beat,
                      "minItems": len(KINDS), "maxItems": len(KINDS)},
        },
        "required": ["title", "subject", "beats"],
        "additionalProperties": False,
    }


OPERATORS = set("=+-−–×÷*·:≠/")


def wrap(text, width=WRAP):
    """One or two rows, split between words and never inside an equation."""
    if len(text) <= width:
        return [text]
    words = text.split()
    best = None
    for i in range(1, len(words)):
        before, after = words[i - 1], words[i]
        if (before in OPERATORS or after in OPERATORS
                or before[-1] in OPERATORS or after[0] in "=+−×÷≠"):
            continue
        rows = [" ".join(words[:i]), " ".join(words[i:])]
        score = max(map(len, rows))
        if best is None or score < best[0]:
            best = (score, rows)
    return best[1] if best else [text]


# ------------------------------------------------------------- validation --
def _text_problem(value, where, limit, required):
    if not isinstance(value, str) or (required and not value.strip()):
        return f"{where}: falta el texto"
    if len(value) > limit:
        return (f"{where}: «{value}» tiene {len(value)} caracteres; "
                f"el máximo es {limit}")
    if "\n" in value:
        return f"{where}: una sola línea, sin saltos"
    return None


def _visual_problems(visual, where):
    if not isinstance(visual, dict) or visual.get("type") not in VISUALS:
        return [f"{where}: visual.type debe ser uno de: {', '.join(VISUALS)}"]
    problems = []
    for name in NEEDS[visual["type"]]:
        low, high = RANGES[name]
        n = visual.get(name)
        if not isinstance(n, int) or isinstance(n, bool) or not low <= n <= high:
            problems.append(f"{where}: el dibujo «{visual['type']}» necesita "
                            f"{name}, un entero entre {low} y {high}")
    if not problems:
        for shaded, parts in (("shaded", "parts"),
                              ("other_shaded", "other_parts")):
            if shaded in NEEDS[visual["type"]] and visual[shaded] > visual[parts]:
                problems.append(f"{where}: {shaded}={visual[shaded]} es mayor "
                                f"que {parts}={visual[parts]}")
    return problems


def validate(lesson):
    """List of problems; empty when the capsule can be produced."""
    if not isinstance(lesson, dict):
        return ["la lección debe ser un objeto JSON"]
    problems = []
    if not isinstance(lesson.get("draft", False), bool):
        problems.append("draft: debe ser true o false")
    for name, limit in (("title", MAX_TITLE), ("subject", MAX_SUBJECT)):
        problem = _text_problem(lesson.get(name), name, limit, True)
        if problem:
            problems.append(problem)
    beats = lesson.get("beats")
    if not (isinstance(beats, list) and all(isinstance(b, dict) for b in beats)):
        return problems + ["beats debe ser una lista de momentos"]
    kinds = [b.get("kind") for b in beats]
    if kinds != list(KINDS):
        return problems + [f"los momentos deben ser exactamente "
                           f"{', '.join(KINDS)} (llegaron: "
                           f"{', '.join(map(str, kinds))})"]

    for beat in beats:
        kind = beat["kind"]
        lines = beat.get("lines")
        limit, rows = ((MAX_CLOSE_LINE, CLOSE_ROWS) if kind == "close"
                       else (MAX_LINE, TOP_ROWS))
        high = 3 if kind == "close" else 2
        if not isinstance(lines, list) or not 1 <= len(lines) <= high:
            problems.append(f"{kind}: «lines» lleva de 1 a {high} líneas")
            lines = []
        bad = [p for p in (_text_problem(line, f"{kind}.lines[{i}]", limit, True)
                           for i, line in enumerate(lines)) if p]
        problems += bad
        if not bad and sum(len(wrap(line)) for line in lines) > rows:
            problems.append(f"{kind}: «lines» es demasiado texto para la "
                            "pantalla; escribe frases más cortas")
        if kind == "check" and lines and not any("?" in str(line) for line in lines):
            problems.append("check: «lines» debe ser una pregunta (¿...?)")
        if kind == "close":
            continue
        for name in ("below", "key", "answer"):
            required = name == "answer" and kind == "check"
            problem = _text_problem(beat.get(name, ""), f"{kind}.{name}",
                                    MAX_LINE, required)
            if problem:
                problems.append(problem)
        problems += _visual_problems(beat.get("visual"), kind)
    return problems


def clean(lesson):
    """Keep only what the format defines, so nothing unreviewed tags along."""
    beats = []
    for beat in lesson["beats"]:
        kind = beat["kind"]
        kept = {"kind": kind, "lines": [s.strip() for s in beat["lines"]]}
        if kind != "close":
            visual = beat["visual"]
            kept["visual"] = {"type": visual["type"]}
            for name in NEEDS[visual["type"]]:
                kept["visual"][name] = visual[name]
            kept["below"] = beat.get("below", "").strip()
            kept["key"] = beat.get("key", "").strip()
            if kind == "check":
                kept["below"] = kept["key"] = ""   # they would give it away
                kept["answer"] = beat["answer"].strip()
        beats.append(kept)
    return {"capsule_version": VERSION,
            "title": lesson["title"].strip(),
            "subject": lesson["subject"].strip(),
            "beats": beats}


def screen_text(lesson):
    """Every line that will appear on screen, in order."""
    lines = [lesson.get("subject", "")]
    for beat in lesson["beats"]:
        lines += beat["lines"]
        # during the pause nothing but the question may be on screen
        fields = (("answer",) if beat.get("kind") == "check"
                  else ("below", "key"))
        lines += [beat.get(name, "") for name in fields]
    return [s for s in lines if s]


def plain(text):
    """Lowercase without accents, for comparisons."""
    return "".join(c for c in unicodedata.normalize("NFD", text)
                   if unicodedata.category(c) != "Mn").lower()


ARTICLES = re.compile(r"^(el|la|los|las|un|una|unos|unas)\s+")


def profile_words(profile):
    """Things only this profile would say: its places, festivals, foods."""
    terms = [item.get("name", "") for key in ("places", "festivals", "crops")
             for item in profile.get(key, [])]
    for example in profile.get("everyday_examples", []):
        terms += [example.get(k, "") for k in
                  ("setting", "shared_item", "shared_item_definite",
                   "group_plural")]
    return sorted({ARTICLES.sub("", plain(t.strip())) for t in terms
                   if isinstance(t, str) and len(t.strip()) > 2})


def grounded_in(lesson, profile):
    """The profile words that actually show up on screen."""
    text = plain(" ".join(screen_text(lesson)))
    return [w for w in profile_words(profile)
            if re.search(r"\b" + re.escape(w), text)]


# --------------------------------------------------------------- timeline --
def reading_seconds(lines):
    words = sum(len(line.split()) for line in lines)
    return max(1.2, round(words / 2.6, 1))


def describe(visual):
    kind = visual["type"]
    if kind == "whole":
        return "Se dibuja el todo: un círculo entero"
    if kind == "pie":
        return (f"Un círculo en {visual['parts']} partes iguales, "
                f"{visual['shaded']} destacada(s)")
    if kind == "compare":
        return (f"Dos círculos: {visual['shaded']}/{visual['parts']} y "
                f"{visual['other_shaded']}/{visual['other_parts']}")
    if kind == "groups":
        return (f"{visual['groups']} grupo(s) de {visual['per_group']} "
                f"punto(s)")
    return ""


def _quoted(lines):
    return "«" + " ".join(lines) + "»"


def timeline(lesson):
    """Steps of the video: (action, seconds, beat, on-screen description)."""
    steps = [("chip", 0.7, None,
              f"Etiqueta «{lesson['subject'].upper()}»")]

    def add(action, seconds, beat=None, shows=""):
        steps.append((action, seconds, beat, shows))

    for i, beat in enumerate(lesson["beats"]):
        kind = beat["kind"]
        if kind == "close":
            for k, line in enumerate(beat["lines"]):
                add("close_line", 0.8, i, _quoted([line]))
            add("wait", round(reading_seconds(beat["lines"]) + 0.6, 1), i)
            add("signature", 0.7, i, "Firma del estudio")
            add("wait", 1.8, i)
            add("end", 0.6, i)
            continue
        if kind == "check":
            add("pause_chip", 0.8, i, "La etiqueta cambia a «PAUSA · AHORA TÚ»")
        add("lines", 0.8, i, _quoted(beat["lines"]))
        if beat["visual"]["type"] != "none":
            add("visual", 1.0, i, describe(beat["visual"]))
        add("wait", reading_seconds(beat["lines"]), i)
        if beat.get("below") and kind != "check":
            add("below", 0.7, i, _quoted([beat["below"]]))
        if kind == "check":
            add("dots", 0.4, i, "Tres puntos se encienden, uno por segundo")
            for _ in range(3):
                add("dot", 0.3, i)
                add("wait", 0.7, i)
            add("answer", 0.8, i, _quoted([beat["answer"]]))
            add("wait", 2.4, i)
        else:
            if beat.get("key"):
                add("key", 0.8, i, _quoted([beat["key"]]))
            extra = [s for s in (beat.get("below"), beat.get("key")) if s]
            if extra:
                add("wait", round(reading_seconds(extra) + 0.4, 1), i)
        add("out", 0.6, i)
    return steps


def duration(lesson):
    return round(sum(seconds for _, seconds, _, _ in timeline(lesson)), 1)


def _seconds(value):
    return f"{value:.1f}".replace(".", ",")


def script_markdown(lesson, meta):
    """The timed script a person reviews before anything is approved.

    `meta` carries: profile_id, profile_version, profile_status, fictitious,
    objective_id, objective, source, model, language.
    """
    fictitious = " El perfil es ficticio: esta lección no se usa en ningún "\
                 "colegio." if meta["fictitious"] else ""
    status = meta["profile_status"] + (", ficticio" if meta["fictitious"] else "")
    out = [
        f"# {lesson['title']}",
        "",
        f"> **Borrador sin revisar**, escrito por un modelo de IA "
        f"({meta['model']}). Nada de esto es publicable hasta que una persona "
        f"lo revise, responda la lista de abajo y lo apruebe.{fictitious}",
        "",
        f"- **Perfil cultural:** {meta['profile_id']} "
        f"v{meta['profile_version']} ({status})",
        f"- **Objetivo:** {meta['objective_id']}. {meta['objective']}",
        f"- **Referencia del objetivo:** {meta['source']}",
        f"- **Formato:** cápsula vertical 9:16 de "
        f"{_seconds(duration(lesson))} s, sin voz y sin música.",
        "",
        "## Guion",
        "",
        "| Segundo | En pantalla |",
        "|---|---|",
    ]
    clock = 0.0
    for _, seconds, _, shows in timeline(lesson):
        if shows:
            out.append(f"| {_seconds(clock)} | {shows.replace('|', '/')} |")
        clock += seconds
    out += [
        f"| {_seconds(clock)} | Fin |",
        "",
        "## Fuentes y licencias",
        "",
        "| Elemento | Origen | Licencia |",
        "|---|---|---|",
        "| Dibujos y animación | Los genera el motor desde `lesson.json` | "
        "Código MIT; lección CC BY 4.0 |",
        f"| Textos en pantalla | Borrador del modelo {meta['model']} a partir "
        f"del perfil {meta['profile_id']} | CC BY 4.0 |",
        "| Fotos, música y voz | No hay | No aplica |",
        "",
        "## Lista de revisión (7 preguntas)",
        "",
        "La responde quien revisa: veredicto **SÍ**, **NO** o **DUDOSO**, y el "
        "porqué (al menos 40 caracteres).",
        "",
        "| # | Pregunta | Veredicto | Por qué |",
        "|---|---|---|---|",
    ]
    out += [f"| {n} | {q} |  |  |" for n, q in enumerate(CHECKLIST, 1)]
    return "\n".join(out) + "\n"

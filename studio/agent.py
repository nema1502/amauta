#!/usr/bin/env python3
"""Draft a lesson capsule from a curriculum objective and a cultural profile.

    python studio/agent.py \\
        --profile profiles/valle-ejemplo/profile.json \\
        --objective-id EJEMPLO-MAT-FRACCIONES-01 \\
        --objective "Reconocer una fracción como partes iguales de un todo." \\
        --source "Referencia inventada para el ejemplo." \\
        --out drafts/fracciones-valle

The model runs on your own server by default (any OpenAI-compatible endpoint,
such as Ollama or llama.cpp), so the community's profile does not leave it.

The agent drafts; it never approves. It checks each draft with rules that do not
depend on any model (the format, the arithmetic, the community's avoid list and
that the profile is actually used), asks the model to fix what fails, and writes
the files a person reviews. The review checklist is left blank on purpose: the
lesson cannot be approved until someone answers it.

Standard library only.
"""

import argparse
import datetime
import hashlib
import importlib.util
import ipaddress
import json
import os
import re
import shlex
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import capsule  # noqa: E402

TOOL = "studio/agent.py"
DEFAULT_URL = "http://localhost:11434/v1"      # Ollama's address
DEFAULT_MODEL = "qwen3:4b"                     # open weights, Apache-2.0
MAX_TOKENS = 1600


def _load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


sys.path.insert(0, str(ROOT / "engine" / "auditor"))
script_auditor = _load("amauta_script_auditor", "engine/auditor/auditar_guion.py")
numbers_auditor = _load("amauta_numbers_auditor", "engine/auditor/auditar_numeros.py")
validator = _load("amauta_profile_validate", "profiles/validate.py")


class Stop(Exception):
    """A reason not to draft at all (exit code 2)."""


# ---------------------------------------------------------------- profile --
def load_profile(path):
    try:
        profile = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        raise Stop(f"cannot read the profile: {exc}")
    errors = validator.validate(profile).errors
    if errors:
        raise Stop("the cultural profile is invalid:\n  " + "\n  ".join(errors))
    consent = validator.consent_problem(profile)
    if consent:
        raise Stop(f"no lesson can be made from this profile: {consent}")
    if profile.get("status") != "approved" and not profile.get("fictitious"):
        raise Stop(f'this profile is "{profile.get("status")}": lessons are only '
                   "drafted from profiles a teacher and the community approved")
    return profile


def instruction_language(profile):
    for language in profile["languages"]:
        if language.get("role") == "instruction":
            return language["code"], language["name"]
    return "es", "castellano"


# ----------------------------------------------------------------- prompt --
def style_example():
    """The hand-written sample, shaped exactly like the answer we ask for."""
    sample = json.loads((HERE / "sample" / "lesson.json").read_text(encoding="utf-8"))
    empty = {"visual": {"type": "none"}, "below": "", "key": "", "answer": ""}
    return {"title": sample["title"].split(" (")[0],
            "subject": sample["subject"],
            "beats": [{**empty, **beat} for beat in sample["beats"]]}


def build_messages(profile, objective_id, objective, subject):
    _, language = instruction_language(profile)
    avoid = "; ".join(f"{a['topic']} ({a['reason']})"
                      for a in profile.get("avoid", [])) or "ninguno"
    system = f"""Eres quien escribe cápsulas de video para el aula, en {language}. Una persona revisará tu borrador antes de que llegue a los estudiantes.

Reglas:
1. Habla desde el perfil cultural: usa su ejemplo cotidiano, sus lugares y sus formas de explicar. No inventes costumbres, nombres, fechas ni datos que no estén en el perfil.
2. Nunca menciones, ni de pasada: {avoid}.
3. Frases muy cortas y completas: cada campo de texto, unas 5 o 6 palabras (máximo {capsule.MAX_LINE} caracteres). Si una línea continúa la anterior, empieza en minúscula.
4. Toda cuenta que escribas debe ser correcta.
5. La cápsula tiene exactamente 5 momentos, en este orden:
   - "anchor": parte de algo que el estudiante ya vive, tomado del perfil.
   - "idea": el concepto, explicado claro, con las palabras del objetivo.
   - "example": el concepto aplicado.
   - "check": en "lines" una pregunta para pensar y en "answer" su respuesta corta. "below" y "key" van vacíos: nada puede adelantar la respuesta.
   - "close": en "lines", 2 o 3 líneas muy cortas (máximo {capsule.MAX_CLOSE_LINE} caracteres cada una) con la idea que se llevan.
6. Cada momento tiene: "lines" (1 o 2 líneas arriba del dibujo), "visual" (el dibujo), "below" (una línea bajo el dibujo, o ""), "key" (la idea destacada, o ""), "answer" ("" salvo en "check"). En "close" usa visual {{"type": "none"}} y deja "below", "key" y "answer" vacíos.
7. Dibujos posibles en "visual":
   - {{"type": "whole"}}: un círculo entero, algo que se va a repartir.
   - {{"type": "pie", "parts": 4, "shaded": 1}}: un círculo en 4 partes iguales, 1 pintada.
   - {{"type": "compare", "parts": 4, "shaded": 2, "other_parts": 2, "other_shaded": 1}}: dos círculos para comparar.
   - {{"type": "groups", "groups": 3, "per_group": 4}}: 3 grupos de 4 puntos.
   - {{"type": "none"}}: sin dibujo.
   El dibujo debe mostrar lo mismo que dicen las líneas.

Ejemplo del estilo, sobre OTRO tema (no copies sus frases ni sus números):
{json.dumps(style_example(), ensure_ascii=False)}

Responde solo con el JSON."""
    shared = {key: profile.get(key) for key in (
        "name", "places", "festivals", "crops", "ways_of_explaining",
        "everyday_examples")}
    user = (f"Perfil cultural:\n{json.dumps(shared, ensure_ascii=False)}\n\n"
            f"Objetivo del currículo ({objective_id}): {objective}\n")
    if subject:
        user += f"Materia y tema de la etiqueta: {subject}\n"
    user += "\nEscribe la cápsula."
    return [{"role": "system", "content": system},
            {"role": "user", "content": user}]


# ------------------------------------------------------------------ model --
def is_local(url):
    """True when the model server is this machine or a private network."""
    host = (urllib.parse.urlsplit(url).hostname or "").lower()
    if not host:
        return False
    if host == "localhost" or "." not in host and ":" not in host:
        return True
    if host.endswith((".local", ".lan", ".internal", ".localhost")):
        return True
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return False
    return address.is_loopback or address.is_private


def _post(url, body, timeout):
    request = urllib.request.Request(
        url, data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    # A proxy would see the profile: never use one for a local server.
    handlers = [urllib.request.ProxyHandler({})] if is_local(url) else []
    with urllib.request.build_opener(*handlers).open(request, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def call_model(url, model, messages, temperature, seed, timeout):
    """One answer from an OpenAI-compatible chat endpoint."""
    endpoint = url.rstrip("/") + "/chat/completions"
    body = {"model": model, "messages": messages, "temperature": temperature,
            "seed": seed, "max_tokens": MAX_TOKENS}
    constrained = dict(body, response_format={
        "type": "json_schema",
        "json_schema": {"name": "capsule", "strict": True,
                        "schema": capsule.schema()}},
        # no "thinking" before the JSON: llama.cpp reads the first, Ollama the second
        chat_template_kwargs={"enable_thinking": False},
        reasoning_effort="none")
    try:
        try:
            answer = _post(endpoint, constrained, timeout)
        except urllib.error.HTTPError as exc:
            if exc.code != 400:
                raise
            answer = _post(endpoint, body, timeout)   # older servers
        return answer["choices"][0]["message"]["content"] or ""
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:300]
        raise Stop(f"the model server answered {exc.code}: {detail}")
    except (urllib.error.URLError, OSError) as exc:
        raise Stop(f"cannot reach the model server at {url}: {exc}")
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise Stop(f"unexpected answer from the model server: {exc!r}")


def extract_json(text):
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise ValueError("no JSON object in the answer")
    return json.loads(text[start:end + 1])


# ------------------------------------------------------------------ checks --
def problems(lesson, profile, profile_path):
    """What stops this draft, in Spanish (it is sent back to the model)."""
    found = capsule.validate(lesson)
    if found:
        return found
    for line in capsule.screen_text(lesson):
        errors, _, _ = numbers_auditor.revisar_linea(line)
        found += errors
    text = "\n".join(capsule.screen_text(lesson))
    found += script_auditor.revisar_perfil(text, profile_path)
    if not capsule.grounded_in(lesson, profile):
        found.append("la cápsula no usa nada del perfil cultural: apóyate en "
                     "su ejemplo cotidiano, sus lugares o sus cultivos")
    return found


# ------------------------------------------------------------------ output --
def _relative(path, start):
    return Path(os.path.relpath(path, start)).as_posix()


def manifest_for(out, lesson, profile, profile_path, args, ai):
    script = shlex.quote(_relative(out / "script.md", ROOT))
    scene = shlex.quote(_relative(out / "scene.py", ROOT))
    prof = shlex.quote(_relative(profile_path, ROOT))
    renderer = ["studio/capsule.py", "studio/capsule_scene.py",
                "engine/comun/estilo.py"]
    slug = re.sub(r"[^a-z0-9]+", "-", capsule.plain(out.name)).strip("-")
    return {
        "id": slug or "lesson",
        "title": lesson["title"],
        "language": instruction_language(profile)[0],
        "format": "vertical-capsule",
        "fictitious": bool(profile.get("fictitious")),
        "profile": _relative(profile_path, out),
        "root": _relative(ROOT, out),
        "curriculum": {"objective_id": args.objective_id,
                       "objective": args.objective, "source": args.source},
        "sources": [{
            "type": "generated",
            "description": f"Borrador escrito por el modelo {ai['model']} con "
                           f"{TOOL} a partir del perfil {profile['id']} "
                           f"v{profile['version']}. Necesita revisión humana.",
            "license": "CC BY 4.0"}],
        "ai": ai,
        "files": ["lesson.json", "script.md", "scene.py"]
                 + [_relative(ROOT / f, out) for f in renderer],
        "audits": [
            {"name": "script", "command":
                f"python engine/auditor/auditar_guion.py {script} --perfil {prof}"},
            {"name": "numbers", "command":
                f"python engine/auditor/auditar_numeros.py {script}"},
            {"name": "layout", "command":
                f"python engine/auditor/auditar.py {scene} Capsule --perfil {prof}"},
        ],
    }


SCENE = '''"""Scene for the capsule in this folder, written by {tool}."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "{studio}"))

from manim import Scene  # noqa: E402

import capsule_scene  # noqa: E402

LESSON = capsule_scene.load(HERE / "lesson.json")
DURACION_TOTAL = capsule_scene.duration(LESSON)


class Capsule(Scene):
    def construct(self):
        capsule_scene.play(self, LESSON)
'''


def _write(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def _write_json(path, data):
    _write(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def write_draft(out, lesson, profile, profile_path, args, ai):
    # "draft" stamps the video until the reviewer removes it
    lesson = dict(capsule.clean(lesson), draft=True,
                  generated_by=dict(ai, date=ai_date()))
    meta = {"profile_id": profile["id"], "profile_version": profile["version"],
            "profile_status": profile["status"],
            "fictitious": bool(profile.get("fictitious")),
            "objective_id": args.objective_id, "objective": args.objective,
            "source": args.source, "model": ai["model"]}
    _write_json(out / "lesson.json", lesson)
    _write(out / "script.md", capsule.script_markdown(lesson, meta))
    _write(out / "scene.py", SCENE.format(tool=TOOL,
                                          studio=_relative(HERE, out)))
    _write_json(out / "manifest.json",
                manifest_for(out, lesson, profile, profile_path, args, ai))


def ai_date():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")


# -------------------------------------------------------------------- run --
def draft(args, log=print):
    profile_path = Path(args.profile).resolve()
    profile = load_profile(profile_path)
    if not is_local(args.url) and not args.allow_remote:
        raise Stop("the model server is not on this machine or your network, so "
                   "the community's profile would leave it; use --allow-remote "
                   "only if the community agreed to that")
    out = Path(args.out).resolve()
    try:
        os.path.relpath(out, ROOT), os.path.relpath(profile_path, out)
    except ValueError:
        raise Stop("the profile, --out and this repository must be on the same "
                   "drive: a seal stores relative paths")
    if out.exists() and any(out.iterdir()) and not args.force:
        raise Stop(f"{args.out} is not empty; choose another folder or use --force")
    out.mkdir(parents=True, exist_ok=True)

    messages = build_messages(profile, args.objective_id, args.objective,
                              args.subject)
    prompt_sha = hashlib.sha256(json.dumps(
        messages, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
    attempts = []
    for number in range(1, args.repairs + 2):
        log(f"  asking {args.model} (attempt {number}) ...")
        # a small model tends to repeat itself: loosen it a little each retry
        temperature = min(1.0, args.temperature + 0.2 * (number - 1))
        answer = call_model(args.url, args.model, messages, temperature,
                            args.seed + number - 1, args.timeout)
        lesson = None
        try:
            lesson = extract_json(answer)
            if args.subject and isinstance(lesson, dict):
                lesson["subject"] = args.subject
            found = problems(lesson, profile, profile_path)
        except ValueError as exc:
            found = [f"la respuesta no es un JSON válido ({exc})"]
        attempts.append({"answer": answer, "problems": found})
        # every attempt is kept, rejected ones included
        _write_json(out / "run.json", {
            "model": args.model, "tool": TOOL, "prompt_sha256": prompt_sha,
            "messages": messages, "attempts": attempts})
        if not found:
            ai = {"model": args.model, "tool": TOOL, "attempts": number,
                  "prompt_sha256": prompt_sha}
            write_draft(out, lesson, profile, profile_path, args, ai)
            return True, out, attempts
        for problem in found:
            log(f"    rejected: {problem}")
        messages = messages[:2] + [
            {"role": "assistant", "content": answer},
            {"role": "user", "content":
                "Tu borrador tiene estos problemas:\n- " + "\n- ".join(found)
                + "\nCambia de verdad lo señalado, no lo repitas igual. "
                "Devuelve la cápsula completa y corregida, solo el JSON."}]
    return False, out, attempts


def parse_args(argv=None):
    ap = argparse.ArgumentParser(
        description="Draft a lesson capsule with an open-weight model")
    ap.add_argument("--profile", required=True, help="cultural profile (profile.json)")
    ap.add_argument("--objective-id", required=True, help="curriculum reference")
    ap.add_argument("--objective", required=True, help="what the student should learn")
    ap.add_argument("--source", required=True, help="where the objective comes from")
    ap.add_argument("--subject", help='label on screen, e.g. "Matemática · Fracciones"')
    ap.add_argument("--out", required=True, help="folder for the draft")
    ap.add_argument("--force", action="store_true", help="write into a non-empty folder")
    ap.add_argument("--url", default=os.environ.get("AMAUTA_LLM_URL", DEFAULT_URL),
                    help=f"OpenAI-compatible endpoint (default {DEFAULT_URL})")
    ap.add_argument("--model", default=os.environ.get("AMAUTA_MODEL", DEFAULT_MODEL),
                    help=f"model name (default {DEFAULT_MODEL})")
    ap.add_argument("--allow-remote", action="store_true",
                    help="allow a model server outside your network")
    ap.add_argument("--repairs", type=int, default=3,
                    help="times to send problems back to the model (default 3)")
    ap.add_argument("--temperature", type=float, default=0.4)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--timeout", type=int, default=900, help="seconds per answer")
    return ap.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    sys.stdout.reconfigure(errors="replace")
    try:
        ok, out, attempts = draft(args)
    except Stop as exc:
        print(f"not drafted: {exc}", file=sys.stderr)
        return 2
    shown = _relative(out, Path.cwd())
    if not ok:
        print(f"\nNo draft passed the checks after {len(attempts)} attempts. "
              f"Every attempt is in {shown}/run.json")
        return 1
    print(f"""
Draft written to {shown}/ (attempts: {len(attempts)}). Nothing is approved yet.
  1. Read {shown}/script.md and answer the 7 questions.
  2. python -m manim render {shown}/scene.py Capsule
  3. python seal/seal.py create {shown}/manifest.json
  4. python seal/seal.py approve {shown}/seal.json --role teacher --video <the mp4> \\
       --key <your SSH key> --signer <your id in seal/allowed_signers>""")
    return 0


if __name__ == "__main__":
    sys.exit(main())

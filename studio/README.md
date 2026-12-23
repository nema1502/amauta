# Studio · Estudio

**English** · [Español](#español)

The first version of the Amauta **lesson agent**. It drafts a vertical capsule (a
short video for phones) from a curriculum objective and a cultural profile, with
an open-weight model running on your own machine. It drafts; it never approves.

```mermaid
flowchart LR
    IN["Cultural profile<br/>+ curriculum objective"] --> M["Open-weight model<br/>on your server"]
    M --> C{"Checks that use<br/>no model"}
    C -- "fails: the problems go back" --> M
    C -- passes --> D["Draft: lesson, timed script<br/>with a blank checklist,<br/>scene, manifest"]
    D --> P["A person reviews,<br/>renders and signs"]
```

An unedited example of what it writes is in
[`examples/agent-draft/`](../examples/agent-draft/).

## What is checked before a person sees it

| Check | Sends the draft back when |
|---|---|
| Format | it is not exactly the five moments (anchor, idea, example, check, close), the pause is not a question, or the text would not fit a phone screen |
| Arithmetic | an equality is false (`1/2 + 1/4 = 2/6`), computed exactly with fractions |
| Community | it uses a word from the profile's `avoid` list |
| Grounding | it uses nothing from the profile: no place, festival, crop or everyday example |

A rejected answer goes back to the model with the list of problems, up to three
times (`--repairs`). Every answer is kept in `run.json`, rejected ones included.

**What these checks cannot tell:** whether it is good teaching, whether it is
faithful to the community beyond the words it lists, or whether a sentence that
is not arithmetic is true. That is the reviewer's job, and it is why nothing is
publishable without a person.

## Run it

Drafting needs Python 3.9 or newer and no packages.

With [llama.cpp](https://github.com/ggml-org/llama.cpp) and a Qwen3 4B GGUF file:

```bash
llama-server -m Qwen3-4B-Q4_K_M.gguf --jinja --port 8080

python studio/agent.py --url http://127.0.0.1:8080/v1 \
    --profile profiles/valle-ejemplo/profile.json \
    --objective-id EJEMPLO-MAT-FRACCIONES-01 \
    --objective "Reconocer una fracción como partes iguales de un todo y ver que 2/4 y 1/2 son la misma cantidad." \
    --source "Referencia inventada para el ejemplo." \
    --subject "Matemática · Fracciones" \
    --out drafts/fracciones
```

[Ollama](https://ollama.com) is the default address, so after `ollama pull
qwen3:4b` you can leave `--url` out. We have tested the agent with llama.cpp on a
laptop CPU (one to two minutes per draft); not yet with Ollama.

- **The profile stays with you.** A model server outside your machine or private
  network is refused unless you pass `--allow-remote`.
- **Consent is enforced.** A real profile must be `approved`, and a withdrawn or
  expired consent stops the agent.

## Then, by a person

1. Read `script.md`, fix what needs fixing in `lesson.json`, answer the seven
   questions, and remove `"draft": true`. Until then every render carries a
   "BORRADOR SIN REVISAR" (unreviewed draft) mark.
2. Render (needs the [engine's dependencies](../engine/)):
   `python -m manim render drafts/fracciones/scene.py Capsule`
3. `python seal/seal.py create drafts/fracciones/manifest.json`
4. `python seal/seal.py approve drafts/fracciones/seal.json --role teacher
   --video <the mp4> --key <your SSH key> --signer <your reviewer id>`

Step 4 refuses until every auditor passes, and the script auditor does not pass
until the checklist is answered. See [`seal/`](../seal/) for signing.

## Limits of this version

- One format, the vertical capsule. The prompt is written in Spanish.
- Drawings: a whole, equal parts, two fractions side by side, groups of dots.
  Enough for early arithmetic, not for every subject.
- No narration, no images, no web portal yet.
- A 4B model writes a first draft. Expect to rewrite lines.

---

## Español

La primera versión del **agente de lecciones** de Amauta. Escribe el borrador de
una cápsula vertical (un video corto para celular) a partir de un objetivo del
currículo y de un perfil cultural, con un modelo de pesos abiertos que corre en
tu propia máquina. Escribe borradores; nunca aprueba. En
[`examples/agent-draft/`](../examples/agent-draft/) hay un ejemplo sin editar de
lo que produce.

Antes de que una persona lo vea, el borrador vuelve al modelo si no tiene los
cinco momentos (ancla, idea, ejemplo, pausa, cierre), si el texto no cabe en un
celular, si una cuenta está mal, si usa algo que la comunidad pidió evitar o si
no usa nada del perfil. Lo que estos controles **no** pueden saber es si enseña
bien o si respeta a la comunidad más allá de las palabras que ella anotó: eso lo
decide quien revisa, y por eso nada se publica sin una persona.

El comando para correrlo está arriba. El perfil no sale de tu máquina (un
servidor externo se rechaza salvo con `--allow-remote`), y un consentimiento
retirado o vencido detiene el agente.

Después, una persona lee `script.md`, corrige lo necesario, responde las siete
preguntas, renderiza, crea el sello y lo aprueba firmando. `approve` se niega
mientras la lista esté sin responder.

**Límites de esta versión:** un solo formato (cápsula vertical), dibujos
pensados para aritmética inicial, sin voz ni imágenes ni portal web, y un modelo
de 4B escribe un primer borrador: habrá que reescribir líneas.

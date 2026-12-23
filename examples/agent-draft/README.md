# An unedited draft by the lesson agent

**English** · [Español](#español)

This folder is what [`studio/agent.py`](../../studio/) wrote on its own, with the
open-weight model Qwen3 4B running on a laptop CPU, from the fictitious
`valle-ejemplo` profile. Nobody edited its text.

```
lesson.json    the lesson, as data ("draft": true stamps the video)
script.md      the timed script, with the review checklist still blank
scene.py       renders it: python -m manim render examples/agent-draft/scene.py Capsule
manifest.json  what to seal: which model drafted it and which auditors to run
seal.json      the seal
run.json       the exact prompt and every answer of the model
```

It passed the automatic checks (format, arithmetic, avoid list, use of the
profile, layout). It is still **not a lesson**: its seal records that the review
checklist was never answered and that no one approved it.

```bash
python seal/seal.py verify examples/agent-draft/seal.json
```

What a reviewer would still fix, for example: "Cuatro familias se reparten" is an
unfinished sentence, and the answer is written in lower case. That is why the
agent drafts and a person decides.

---

## Español

Esto es lo que escribió solo [`studio/agent.py`](../../studio/), con el modelo de
pesos abiertos Qwen3 4B en el procesador de una laptop, a partir del perfil ficticio
`valle-ejemplo`. Nadie editó el texto.

Pasó los controles automáticos, pero **todavía no es una lección**: su sello
registra que la lista de revisión nunca se respondió y que nadie lo aprobó.
Quien revise encontraría, por ejemplo, la frase incompleta «Cuatro familias se
reparten» y la respuesta en minúscula. Por eso el agente escribe el borrador y
una persona decide.

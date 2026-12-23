# Amauta

**An open AI lesson studio for public education.**
**Un estudio abierto de clases con IA para la educación pública.**

[![checks](https://github.com/nema1502/amauta/actions/workflows/ci.yml/badge.svg)](https://github.com/nema1502/amauta/actions/workflows/ci.yml)
[![render](https://github.com/nema1502/amauta/actions/workflows/render.yml/badge.svg)](https://github.com/nema1502/amauta/actions/workflows/render.yml)

**[Live demo / Demo en vivo →](https://nema1502.github.io/amauta/)**
Watch the lessons and try to break a seal in your browser. · Mira las clases e intenta romper un sello en tu navegador.

> *Amauta* was the name the Inca gave to their wise teachers.
> *Amauta* era el nombre que los incas daban a sus sabios maestros.

<p align="center">
  <img src="docs/demo.gif" width="720"
       alt="The same fractions lesson told from two fictitious cultural profiles, side by side">
</p>

<p align="center"><sub>
The same lesson, told from two cultural profiles (both fictitious demos): a harvest festival on the left, a port festival on the right.<br>
La misma lección, contada desde dos perfiles culturales (ambos ficticios): una fiesta de la cosecha a la izquierda, una fiesta del puerto a la derecha.
</sub></p>

---

## English

A school system cannot take AI-made lessons on trust. A lesson has to follow its
curriculum, speak from the culture of its students, be free of errors and have
someone who answers for it. Amauta is an open-source studio that a ministry,
school network or NGO can run itself, built around that.

### How a lesson is made

| Step | Today |
|---|---|
| 1. A school or region writes its **cultural profile**: language, places, festivals, ways of explaining, and what must not be used. Teachers and the community review it. | Works |
| 2. Someone asks for a lesson. | On the command line; a web portal is planned |
| 3. An **agent drafts it** with an open-weight model on your own machine. | First version: short vertical capsules ([`studio/`](studio/)) |
| 4. **Automatic auditors** check it: arithmetic, the community's avoid list, layout, and a seven-question review checklist. | Works. Audio sync, images and licenses are pending |
| 5. **A person approves it** and signs the exact video. Nothing is publishable without that. | Works |
| 6. Every lesson carries its **seal**: objective, sources, profile, model, checks and approval. | Works ([`seal/`](seal/)) |

```mermaid
flowchart LR
    CP["Cultural profile<br/>written and reviewed by<br/>teachers and the community"]
    OBJ["Curriculum objective"]
    AGENT["Lesson agent<br/>open-weight model"]
    AUD["Automatic auditors<br/>arithmetic, avoid list,<br/>layout, checklist"]
    HUM["A person reviews<br/>and signs"]
    SEAL["Seal<br/>files, profile, checks, approval"]
    VER["seal.py verify<br/>INTEGRITY and PUBLISHABLE"]

    CP --> AGENT
    OBJ --> AGENT
    AGENT --> AUD --> HUM --> SEAL --> VER
    AUD -. problems go back .-> AGENT
```

### Principles

- **Owned, not rented.** The agent runs on your own machine with an open-weight
  model, and the community's profile does not leave it.
- **Culture is decided by the community**, not by the AI. Its consent can expire
  or be withdrawn.
- **Verifiable.** A seal says what was checked and who approved it, and anyone
  can verify it.
- **Within reach of a public budget.** A draft takes a minute or two on a laptop
  CPU, with no per-seat license.
- **Open.** Code under MIT; lessons and cultural profiles under Creative Commons,
  or under a community's own terms.

### What is in this repository today

| Part | What it is | State |
|---|---|---|
| [`studio/`](studio/) | The lesson agent: drafts a capsule from a curriculum objective and a cultural profile, and sends back what fails the checks | First version. [An unedited draft](examples/agent-draft/) |
| [`profiles/`](profiles/) | The cultural profile format, and a validator that enforces its governance rules: consent, and review by a teacher *and* a community member | Works. The two example profiles are fictitious |
| [`seal/`](seal/) | Creates, approves, signs and verifies the seal of a lesson | Works |
| [`engine/`](engine/) | A [Manim](https://www.manim.community/) toolkit with a visual theme and auditors for layout, script and arithmetic | Works. Narration still uses an online service; there is no image or license auditor yet |
| [`examples/`](examples/) | A lesson told from two cultural profiles, sealed end to end, and a draft by the agent | Works. Profiles and approvals are fictitious demos |
| [`web/`](web/) | The [demo page](https://nema1502.github.io/amauta/), built by CI from the repository | Works |

**Not built yet:** the web portal to request and review lessons, narration with
open models, and the Docker install.

**Where it comes from.** The engine grew out of a private system that has been
producing lessons for a public education institution in Bolivia since September
2026. That system is not in this repository. What is here is its open core,
rebuilt and published step by step.

### Try it in two minutes

You need Python 3.9 or newer. There is nothing to install.

```bash
git clone https://github.com/nema1502/amauta
cd amauta

python profiles/validate.py profiles                                    # check the cultural profiles
python seal/seal.py verify examples/fractions/valle-ejemplo/seal.json   # verify the seal of a lesson
python -m unittest discover -s tests                                    # run the tools' tests
```

The seal is intact and the lesson is **not publishable, on purpose**: its profile
is invented and its approval is a demo. Now break it: change one character in
`examples/fractions/valle-ejemplo/script.md` and run the second command again. It
reports `INTEGRITY: BROKEN`. (`git checkout examples/fractions/valle-ejemplo/script.md`
undoes your change.)

To draft a lesson with a local model, see [`studio/`](studio/). To render one
yourself you need Manim and ffmpeg: see [`examples/fractions/`](examples/fractions/).

### Roadmap

The order and what counts as done are in [docs/plan.md](docs/plan.md).

- [x] Animation engine (Manim) with style themes
- [x] Cultural profile format, with consent and governance rules (the examples are fictitious)
- [x] First end-to-end example lesson, with its seal (its approval is a demo)
- [x] Lesson agent, first version: vertical capsules with an open-weight model
- [x] Signed seals
- [ ] Automatic auditors: layout, script and arithmetic work; sync and audio are in [engine/](engine/) but not yet tested on new lessons; images and licenses are pending
- [ ] First cultural profile written with a real community
- [ ] Web portal: request, review, comment and sign
- [ ] One-command install with Docker
- [ ] Narration with open models, in Spanish and Indigenous languages (Quechua, Aymara, Guarani), reviewed by native speakers
- [ ] Open lesson library (Creative Commons)

---

## Español

Un sistema educativo no puede creerle a ojos cerrados a una clase hecha con IA.
La clase tiene que seguir su currículo, hablar desde la cultura de sus
estudiantes, no tener errores y tener a alguien que responda por ella. Amauta es
un estudio de código abierto, pensado para eso, que un ministerio, una red de
colegios o una ONG puede correr por su cuenta.

### Cómo se hace una clase

| Paso | Hoy |
|---|---|
| 1. Un colegio o región escribe su **perfil cultural**: idioma, lugares, fiestas, formas de explicar y lo que no debe usarse. Lo revisan profesores y la comunidad. | Funciona |
| 2. Alguien pide una clase. | Por línea de comandos; el portal web está planeado |
| 3. Un **agente escribe el borrador** con un modelo de pesos abiertos en tu propia máquina. | Primera versión: cápsulas verticales cortas ([`studio/`](studio/)) |
| 4. **Auditores automáticos** lo revisan: las cuentas, lo que la comunidad pidió evitar, el diseño y una lista de siete preguntas. | Funciona. Faltan sincronía del audio, imágenes y licencias |
| 5. **Una persona lo aprueba** y firma el video exacto. Sin eso nada es publicable. | Funciona |
| 6. Cada clase lleva su **sello**: objetivo, fuentes, perfil, modelo, controles y aprobación. | Funciona ([`seal/`](seal/)) |

### Principios

- **Propio, no alquilado.** El agente corre en tu máquina con un modelo de pesos
  abiertos, y el perfil de la comunidad no sale de ahí.
- **La cultura la decide la comunidad**, no la IA. Su consentimiento puede vencer
  o retirarse.
- **Verificable.** El sello dice qué se revisó y quién aprobó, y cualquiera puede
  comprobarlo.
- **Al alcance de un presupuesto público.** Un borrador toma uno o dos minutos en
  el procesador de una laptop, sin licencias por usuario.
- **Abierto.** El código con licencia MIT; las clases y los perfiles con Creative
  Commons o con los términos propios de una comunidad.

### Qué hay hoy

Lo mismo que en la tabla en inglés: el agente ([`studio/`](studio/)), con
[un borrador sin editar](examples/agent-draft/); los perfiles culturales
([`profiles/`](profiles/)); el sello con firma ([`seal/`](seal/)); el motor de
animación y sus auditores ([`engine/`](engine/)); los ejemplos
([`examples/`](examples/)) y la [página de demostración](https://nema1502.github.io/amauta/).

**Todavía no existe:** el portal web para pedir y revisar clases, la voz con
modelos abiertos y la instalación con Docker.

**De dónde viene.** El motor nació de un sistema privado que produce clases para
una institución pública de educación en Bolivia desde septiembre de 2026. Ese
sistema no está en este repositorio. Aquí está su núcleo abierto, reconstruido y
publicado paso a paso.

### Pruébalo en dos minutos

Hace falta Python 3.9 o más nuevo, sin instalar nada. Los comandos son los de la
sección en inglés. El sello sale intacto y la clase **no es publicable, a
propósito**: su perfil es inventado y su aprobación es una demostración. Cambia un
carácter de `examples/fractions/valle-ejemplo/script.md`, verifica de nuevo y
dirá `INTEGRITY: BROKEN`.

La hoja de ruta de arriba y el [plan](docs/plan.md) dicen qué sigue.

---

## Comunidad / Community

Desarrollado en Santa Cruz de la Sierra, Bolivia, en conexión con las comunidades de Bolivia y Santa Cruz.
Built in Santa Cruz de la Sierra, Bolivia, in connection with the communities of Bolivia and Santa Cruz.

Author / Autor: [Nicolas Mejia Agreda](https://www.linkedin.com/in/nicolas-mejia-agreda/) · [@nema1502](https://github.com/nema1502)

## License / Licencia

Code: [MIT](LICENSE). Lessons and cultural profiles:
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), unless a community
publishes its profile under its own terms.

## Contributing / Contribuir

[CONTRIBUTING.md](CONTRIBUTING.md) · [Code of conduct / Código de conducta](CODE_OF_CONDUCT.md) · [Security / Seguridad](SECURITY.md)

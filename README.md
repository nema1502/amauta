# Amauta

**An open AI lesson studio for public education.**
**Un estudio abierto de clases con IA para la educación pública.**

[![checks](https://github.com/nema1502/amauta/actions/workflows/ci.yml/badge.svg)](https://github.com/nema1502/amauta/actions/workflows/ci.yml)
[![render](https://github.com/nema1502/amauta/actions/workflows/render.yml/badge.svg)](https://github.com/nema1502/amauta/actions/workflows/render.yml)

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

Public education in Latin America needs lessons that follow its own curriculum, languages and culture. Commercial AI video tools are closed, priced per seat in dollars, and produce generic content no one audits.

Amauta is an open-source studio that a ministry, school network or NGO installs on its own server:

1. **Each school or region keeps a cultural profile**: its language, regionalized curriculum, local places, festivals, crops and ways of explaining. Teachers and communities write and review it.
2. **Staff request a lesson** in a web portal: a classroom video, a vertical capsule for phones, or a PDF guide.
3. **An AI agent produces it** following the official curriculum and speaking from that cultural profile.
4. **Automatic auditors check it**: layout, audio sync, script, images and their licenses.
5. **A person approves it.** Nothing is published without human approval.
6. **Every piece carries its seal (sello)**: the curriculum objective it covers, its sources, the cultural profile used, the auditors it passed and who approved it.

### Principles

- **Owned, not rented.** Runs on the institution's own server, with open-weight models.
- **Culture is decided by the community**, not by the AI.
- **Verifiable.** Every lesson can be checked: what the AI did and who approved it.
- **Cheap enough for public budgets.** A vertical capsule costs a few cents to produce.
- **Open.** Code under MIT; lessons and cultural profiles under Creative Commons.

### Status

Early. The engine behind Amauta already runs in production for a public education institution in Bolivia (since September 2026). This repository is where its open core is being published, step by step.

### What is in this repository today

| Part | What it is | State |
|---|---|---|
| [`profiles/`](profiles/) | The cultural profile format, and a validator that enforces the governance rules: consent, and review by a teacher *and* a community member | Works. The two example profiles are fictitious |
| [`engine/`](engine/) | A [Manim](https://www.manim.community/) toolkit with a visual theme and automatic auditors for the layout and for the lesson script | Works. Narration still uses an online service; there is no image or license auditor yet |
| [`seal/`](seal/) | Creates, approves and verifies the seal of a lesson | Works. It is an integrity record, not a cryptographic signature |
| [`examples/fractions/`](examples/fractions/) | One lesson told from two cultural profiles, sealed end to end | Works. Its profiles and its approval are fictitious demos |

**Not published yet:** the AI agent that writes a lesson from a curriculum objective and a cultural profile, the web portal, and the Docker install. In the example, the script and the animation were written by hand.

### How the pieces fit

```mermaid
flowchart LR
    CP["Cultural profile<br/>written and reviewed by<br/>teachers and the community"]
    OBJ["Curriculum objective"]
    AGENT["Lesson agent<br/>not published yet"]
    LES["Lesson<br/>script + animation"]
    AUD["Automatic auditors<br/>script, layout"]
    HUM["A person approves"]
    SEAL["Seal<br/>files, profile, audits, approval"]
    VER["seal.py verify<br/>INTEGRITY and PUBLISHABLE"]

    CP --> LES
    OBJ --> LES
    AGENT -.-> LES
    LES --> AUD --> HUM --> SEAL --> VER

    classDef planned stroke-dasharray: 5 5
    class AGENT planned
```

### Try it in two minutes

You need Python 3.9 or newer. There is nothing to install.

```bash
git clone https://github.com/nema1502/amauta
cd amauta

python profiles/validate.py profiles                                    # check the cultural profiles
python seal/seal.py verify examples/fractions/valle-ejemplo/seal.json   # verify the seal of a lesson
python -m unittest discover -s tests                                    # run the tools' tests
```

The seal is intact, and the lesson is **not publishable, on purpose**: its profile is a fictitious demo and its "approval" is a labeled demo. Now try to break it: change one character in `examples/fractions/valle-ejemplo/script.md` and run the second command again. It reports `INTEGRITY: BROKEN`. (`git checkout examples/fractions/valle-ejemplo/script.md` undoes your change.)

To render the lesson yourself you need Manim and ffmpeg: see [examples/fractions/](examples/fractions/).

### Roadmap

- [x] Animation engine (Manim) with style themes: see [engine/](engine/)
- [ ] Automatic auditors (layout, sync, audio, script, images, licenses): layout and script are tested on the example lesson; sync and audio are in [engine/](engine/) but not yet tested on new lessons; images and licenses are pending
- [x] Cultural profile format, with a first example: see [profiles/](profiles/) (the examples are fictitious)
- [ ] First cultural profile written with a real community
- [x] First end-to-end example lesson, with its seal: see [examples/fractions/](examples/fractions/) (its approval is a demo)
- [ ] Lesson agent: writes a script from a curriculum objective and a cultural profile
- [ ] Signed seals (cryptographic signatures)
- [ ] Web portal: request, review, comment and approve
- [ ] One-command install with Docker
- [ ] Open-weight models by default
- [ ] Narration in Latin American Spanish and Indigenous languages (Quechua, Aymara, Guarani), reviewed by native speakers
- [ ] Open lesson library (Creative Commons)

---

## Español

La educación pública en Latinoamérica necesita clases que sigan su propio currículo, sus idiomas y su cultura. Las herramientas comerciales de video con IA son cerradas, cobran por usuario en dólares y producen contenido genérico que nadie audita.

Amauta es un estudio de código abierto que un ministerio, una red de colegios o una ONG instala en su propio servidor:

1. **Cada colegio o región tiene un perfil cultural**: su idioma, su currículo regionalizado, sus lugares, fiestas, cultivos y formas de explicar. Lo escriben y revisan los profesores y las comunidades.
2. **El personal pide una clase** en un portal web: un video para el aula, una cápsula vertical para celular o una guía en PDF.
3. **Un agente de IA la produce** siguiendo el currículo oficial y hablando desde ese perfil cultural.
4. **Auditores automáticos la revisan**: diseño, sincronía del audio, guion, imágenes y sus licencias.
5. **Una persona la aprueba.** Nada se publica sin aprobación humana.
6. **Cada pieza sale con su sello**: el objetivo del currículo que cubre, sus fuentes, el perfil cultural usado, los auditores que pasó y quién la aprobó.

### Principios

- **Propio, no alquilado.** Corre en el servidor de la institución, con modelos de pesos abiertos.
- **La cultura la decide la comunidad**, no la IA.
- **Verificable.** Cada clase se puede revisar: qué hizo la IA y quién la aprobó.
- **Barato para un presupuesto público.** Una cápsula vertical cuesta unos centavos.
- **Abierto.** El código con licencia MIT; las clases y los perfiles culturales con Creative Commons.

### Estado

Inicial. El motor detrás de Amauta ya funciona en producción para una institución pública de educación en Bolivia (desde septiembre de 2026). En este repositorio se va publicando su núcleo abierto, paso a paso.

### Qué hay hoy en este repositorio

| Parte | Qué es | Estado |
|---|---|---|
| [`profiles/`](profiles/) | El formato del perfil cultural y un validador que hace cumplir las reglas de gobierno: consentimiento, y revisión de un profesor *y* de alguien de la comunidad | Funciona. Los dos perfiles de ejemplo son ficticios |
| [`engine/`](engine/) | Un kit de [Manim](https://www.manim.community/) con tema visual y auditores automáticos del diseño y del guion de la lección | Funciona. La voz todavía usa un servicio en línea; aún no hay auditor de imágenes ni de licencias |
| [`seal/`](seal/) | Crea, aprueba y verifica el sello de una lección | Funciona. Es un registro de integridad, no una firma criptográfica |
| [`examples/fractions/`](examples/fractions/) | Una lección contada desde dos perfiles culturales, sellada de punta a punta | Funciona. Sus perfiles y su aprobación son demostraciones ficticias |

**Todavía no está publicado:** el agente de IA que escribe una lección a partir de un objetivo del currículo y de un perfil cultural, el portal web y la instalación con Docker. En el ejemplo, el guion y la animación se escribieron a mano.

### Pruébalo en dos minutos

Hace falta Python 3.9 o más nuevo. No hay nada que instalar. Los comandos son los mismos de la sección en inglés:

```bash
git clone https://github.com/nema1502/amauta
cd amauta

python profiles/validate.py profiles                                    # revisa los perfiles culturales
python seal/seal.py verify examples/fractions/valle-ejemplo/seal.json   # verifica el sello de una lección
python -m unittest discover -s tests                                    # corre las pruebas de las herramientas
```

El sello está intacto y la lección **no es publicable, a propósito**: su perfil es una demostración ficticia y su «aprobación» es una demostración marcada como tal. Ahora intenta romperlo: cambia un carácter de `examples/fractions/valle-ejemplo/script.md` y corre de nuevo el segundo comando. Dirá `INTEGRITY: BROKEN`. (`git checkout examples/fractions/valle-ejemplo/script.md` deshace tu cambio.)

### Hoja de ruta

- [x] Motor de animación (Manim) con temas de estilo: ver [engine/](engine/)
- [ ] Auditores automáticos (diseño, sincronía, audio, guion, imágenes, licencias): diseño y guion están probados con la lección de ejemplo; sincronía y audio están en [engine/](engine/) pero aún no se probaron con lecciones nuevas; imágenes y licencias están pendientes
- [x] Formato del perfil cultural, con un primer ejemplo: ver [profiles/](profiles/) (los ejemplos son ficticios)
- [ ] Primer perfil cultural escrito con una comunidad real
- [x] Primera lección de ejemplo de punta a punta, con su sello: ver [examples/fractions/](examples/fractions/) (su aprobación es una demostración)
- [ ] Agente de lecciones: escribe un guion a partir de un objetivo del currículo y un perfil cultural
- [ ] Sellos firmados (firmas criptográficas)
- [ ] Portal web: pedir, revisar, comentar y aprobar
- [ ] Instalación con un solo comando con Docker
- [ ] Modelos de pesos abiertos por defecto
- [ ] Narración en español latinoamericano y en lenguas indígenas (quechua, aimara, guaraní), revisada por hablantes nativos
- [ ] Biblioteca abierta de lecciones (Creative Commons)

---

## Comunidad / Community

Desarrollado en Santa Cruz de la Sierra, Bolivia, en conexión con las comunidades de Bolivia y Santa Cruz.
Built in Santa Cruz de la Sierra, Bolivia, in connection with the communities of Bolivia and Santa Cruz.

Author / Autor: [Nicolas Mejia Agreda](https://www.linkedin.com/in/nicolas-mejia-agreda/) · [@nema1502](https://github.com/nema1502)

## License / Licencia

Code: [MIT](LICENSE). Lessons and cultural profiles: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## Contributing / Contribuir

See [CONTRIBUTING.md](CONTRIBUTING.md). / Mira [CONTRIBUTING.md](CONTRIBUTING.md).

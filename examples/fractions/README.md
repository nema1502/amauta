# Example lesson: fractions, told from two cultural profiles

**English** · [Español](#español)

![The same fractions lesson told from two cultural profiles, side by side](../../docs/demo.gif)

One curriculum objective, one animation, **two cultural profiles**. On the left
a harvest festival where four families share a cake; on the right a port
festival where four crews share a bread. The mathematics is identical. The
setting, what is shared and who shares it come from the profile, so changing
the profile changes the lesson.

This is the whole Amauta path in one folder:

```
profiles/valle-ejemplo/profile.json     cultural profile (fictitious)
examples/fractions/lesson.py            the animation, written for the engine
examples/fractions/valle-ejemplo/
    script.md                           script + the 7-question review checklist
    manifest.json                       what to seal and which auditors to run
    seal.json                           the seal: hashes, audits, approval
examples/fractions/puerto-ejemplo/      the same, for the other profile
```

These two were written by hand. To see what the lesson agent writes on its own,
look at [`../agent-draft/`](../agent-draft/).

## Walk the path

From the root of the repository. Steps 1, 2, 3 and 6 need only Python.

```bash
# 1. Is the cultural profile valid? (and what state is it in?)
python profiles/validate.py profiles/valle-ejemplo/profile.json

# 2. Does the script answer the 7-question checklist, and avoid what the profile asks to avoid?
python engine/auditor/auditar_guion.py examples/fractions/valle-ejemplo/script.md \
    --perfil profiles/valle-ejemplo/profile.json

# 3. Is every equation in the script true?
python engine/auditor/auditar_numeros.py examples/fractions/valle-ejemplo/script.md

# 4. Does the animation fit the screen, stay readable and respect the profile? (needs Manim)
python engine/auditor/auditar.py examples/fractions/lesson.py FractionsValle \
    --perfil profiles/valle-ejemplo/profile.json

# 5. Render it (needs Manim and ffmpeg; about two minutes)
python -m manim render examples/fractions/lesson.py FractionsValle
#    writes media/videos/lesson/1920p30/FractionsValle.mp4 (1080x1920, 44 s)

# 6. Check the seal that travels with it
python seal/seal.py verify examples/fractions/valle-ejemplo/seal.json
```

Replace `valle` with `puerto` (and `FractionsValle` with `FractionsPuerto`) for
the other version.

**Installing what steps 4 and 5 need.** On Windows, `pip install -r
engine/requirements.txt` and ffmpeg in your `PATH`. On Debian or Ubuntu:

```bash
sudo apt-get install ffmpeg libcairo2-dev libpango1.0-dev pkg-config
pip install -r engine/requirements.txt
```

Both ways were tested: Windows 11 with Python 3.13, and a clean Ubuntu 24.04
image on every push (see [`.github/workflows/render.yml`](../../.github/workflows/render.yml)),
which also publishes the videos on the [demo page](https://nema1502.github.io/amauta/). The default font is
Segoe UI on Windows and the system's `Sans` elsewhere; set `AMAUTA_FUENTE` to
use another one.

To make a seal of your own run `python seal/seal.py create` on the manifest,
then `approve`, then `verify`. Running `create` overwrites the seal that is in
the repository; restore it with `git checkout` if you want it back. See
[`seal/`](../../seal/).

## What is real here and what is not

- **The profiles are inventions.** `valle-ejemplo` and `puerto-ejemplo` describe
  no real community, are in `draft`, and are marked `fictitious`.
- **The "approval" in each seal is a demo.** Its role is `demo-reviewer`, it is
  not signed and its note says no real person reviewed the lesson. That is why
  `verify` reports the lessons as intact but **not publishable**.
- **The curriculum reference is made up** (`EJEMPLO-MAT-FRACCIONES-01`).
- **These scripts and animations were written by hand**, not by the lesson
  agent.
- **There is no narration or music.** Everything is written on screen.

What *is* real: the auditors run on the real files, the hashes in the seals
match them, and changing any word of a script, the lesson or a profile breaks
the seal. The approval also records the hash of the video that was rendered when
it was made; those files are attached to the
[release](https://github.com/nema1502/amauta/releases), so `verify --video` can
tell them from any other.

---

## Español

Un objetivo del currículo, una animación y **dos perfiles culturales**. A la
izquierda, una fiesta de la cosecha donde cuatro familias reparten una torta; a
la derecha, una fiesta del puerto donde cuatro tripulaciones reparten un pan. La
matemática es la misma. El escenario, lo que se reparte y quiénes lo reparten
salen del perfil, así que cambiar el perfil cambia la lección.

El recorrido completo está en los comandos de arriba: validar el perfil, auditar
el guion, auditar el diseño de la animación, renderizar y verificar el sello.

**Qué es de verdad y qué no.** Los perfiles son inventados, la «aprobación» del
sello es una demostración (rol `demo-reviewer`, sin firma, ninguna persona
real), la referencia al currículo está inventada, y estos guiones y animaciones
se escribieron a mano (lo que escribe el agente está en
[`../agent-draft/`](../agent-draft/)). Por eso los sellos salen intactos pero no
publicables. Lo que sí es real: los auditores corren sobre los archivos reales y,
si cambias una palabra del guion, de la lección o del perfil, el sello se rompe.

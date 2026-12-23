# Seal · Sello

**English** · [Español](#español)

Every Amauta lesson travels with a **seal**: a small JSON file that says which
files make up the lesson, which curriculum objective it covers, which cultural
profile it was made from, which automatic auditors it passed, and which person
approved *exactly that content*.

`seal.py` creates, approves and verifies seals. It uses only the Python
standard library.

```bash
python seal/seal.py create  examples/fractions/valle-ejemplo/manifest.json
python seal/seal.py approve examples/fractions/valle-ejemplo/seal.json --role teacher
python seal/seal.py verify  examples/fractions/valle-ejemplo/seal.json
```

| Command | What it does |
|---|---|
| `create MANIFEST` | Validates the cultural profile, hashes the lesson files and the profile, **runs every auditor** listed in the manifest, and writes `seal.json` next to it with the approval still `pending`. `--skip-audits` skips the auditors (such a seal can never be approved). |
| `approve SEAL --role ROLE` | Records that a person approved exactly this content. It refuses when the seal is not intact or when any auditor did not pass. `--name` and `--note` are optional; put a name only if the person agrees to it. |
| `verify SEAL` | Checks the seal against the files next to it and prints two separate verdicts. `--production` also exits with code 1 when the lesson is not publishable. |

## Two verdicts, not one

| | Question | When it holds |
|---|---|---|
| **INTEGRITY** | Is everything still what was sealed? | Every file, the profile and the approval match. One changed byte breaks it. |
| **PUBLISHABLE** | May this reach students? | Integrity is intact, **and** every auditor passed, **and** a person approved exactly this content, **and** the cultural profile is `approved`, **and** nothing is marked fictitious. |

This is the output for the example lesson in this repository:

```text
$ python seal/seal.py verify examples/fractions/valle-ejemplo/seal.json

  OK     structure is valid
  OK     file ../lesson.py  sha256 c23a4a8143d8
  OK     file script.md  sha256 e8d1c43c3690
  OK     profile valle-ejemplo v0.1.0 [draft, fictitious]  hash matches and it validates
  BLOCK  profile "valle-ejemplo" is draft, not approved
  BLOCK  profile "valle-ejemplo" is fictitious (a demo)
  OK     lesson digest matches
  BLOCK  the seal is marked fictitious (a demo)
  OK     audit script: APROBADO: 0 errores, 0 avisos  (auditor unchanged)
  OK     audit layout: APROBADO: 0 errores, 0 avisos  (auditor unchanged)
  OK     approval: demo-reviewer on 2026-12-23 (approved content = current content)

INTEGRITY:    intact
PUBLISHABLE:  no
  - profile "valle-ejemplo" is draft, not approved
  - profile "valle-ejemplo" is fictitious (a demo)
  - the seal is marked fictitious (a demo)
```

The example is **intact but not publishable, on purpose**: its profile is an
invention, and the "approval" in it is a labeled demo (`demo-reviewer`, no real
person). The same lesson with a real, approved profile and a real approval
would say `PUBLISHABLE: yes`.

### Try to break it

Change one character in `examples/fractions/valle-ejemplo/script.md` and run
`verify` again:

```text
  FAIL   file script.md: changed since it was sealed (hash differs)
INTEGRITY:    BROKEN
```

Undo it with `git checkout examples/fractions/valle-ejemplo/script.md`. The
same happens if you change `lesson.py` or the profile. And if someone edits
the content, then re-creates the seal, the approval goes back to `pending`:
an approval cannot move to content it never saw.

## The manifest

A manifest says what to seal. Paths are relative to the manifest, except the
commands, which run from `root`.

```json
{
  "id": "fractions-valle-ejemplo",
  "title": "Fracciones: partes iguales de un todo (versión Valle Ejemplo)",
  "language": "es",
  "format": "vertical-capsule",
  "fictitious": true,
  "profile": "../../../profiles/valle-ejemplo/profile.json",
  "root": "../../..",
  "curriculum": {
    "objective_id": "EJEMPLO-MAT-FRACCIONES-01",
    "objective": "Reconocer una fracción como partes iguales de un todo ...",
    "source": "Referencia inventada para el ejemplo. ..."
  },
  "sources": [
    { "type": "generated", "description": "...", "license": "CC BY 4.0" }
  ],
  "files": ["../lesson.py", "script.md"],
  "audits": [
    { "name": "script", "command": "python engine/auditor/auditar_guion.py ... --perfil ..." },
    { "name": "layout", "command": "python engine/auditor/auditar.py examples/fractions/lesson.py FractionsValle" }
  ]
}
```

An auditor is any command that exits with `0` when the lesson passes. If it
prints a line such as `APROBADO: 0 errores, 1 avisos`, the seal records those
counts too. A leading `python` runs with the same interpreter as `seal.py`, so
run `seal.py` from the environment where the auditors' dependencies (Manim,
for the layout auditor) are installed.

## What a seal contains (format 0.1)

| Field | Content |
|---|---|
| `seal_version`, `fictitious` | Format version, and whether the lesson or its profile is a demo |
| `lesson` | `id`, `title`, `language`, `format`, the `files` with their SHA-256, and a `digest` over the files plus the profile |
| `curriculum` | `objective_id`, `objective` and `source`: the reference the lesson covers |
| `sources` | Where each piece of content comes from, with its license |
| `cultural_profile` | The profile's `id`, `version`, `status`, `fictitious`, `path` and SHA-256 |
| `audits` | For each auditor: the command, the SHA-256 of the auditor program, exit code, result, errors and warnings, and when it ran |
| `approval` | `pending`, or `approved` with `role`, `approved_at`, the `digest` that was approved, and optional `name` and `note` |

Text files are hashed with line endings normalized to LF, so a seal made on
Windows still verifies on Linux.

## What a seal does not do

Be careful about what you claim with it:

- **It is not a cryptographic signature.** Format 0.1 is an integrity and
  traceability record. Anyone with write access to the repository can edit a
  seal and its hashes together. Until seals are signed (it is on the
  [roadmap](../README.md)), the protection is the Git history and the
  institution's review of changes.
- **It does not hash the rendered video.** It covers the files the video is
  made from. The video can be regenerated from them.
- **`verify` does not re-run the auditors.** It checks that they ran, that they
  passed, and whether the auditor program has changed since (a warning, so you
  know to run `create` again).
- **`approve` records a role, not an identity.** The seal does not
  authenticate the person who ran it. The name is optional by design: a seal
  is public, and a teacher may not want theirs in it.

---

## Español

Cada lección de Amauta viaja con un **sello**: un archivo JSON que dice qué
archivos la forman, qué objetivo del currículo cubre, con qué perfil cultural se
hizo, qué auditores automáticos pasó y qué persona aprobó *exactamente ese
contenido*.

```bash
python seal/seal.py create  examples/fractions/valle-ejemplo/manifest.json
python seal/seal.py approve examples/fractions/valle-ejemplo/seal.json --role teacher
python seal/seal.py verify  examples/fractions/valle-ejemplo/seal.json
```

`verify` da dos veredictos separados:

- **INTEGRITY** (integridad): ¿todo sigue siendo lo que se selló? Un solo byte
  cambiado la rompe.
- **PUBLISHABLE** (publicable): ¿puede llegar a los estudiantes? Hace falta que
  la integridad esté intacta, que todos los auditores hayan pasado, que una
  persona haya aprobado exactamente este contenido, que el perfil cultural esté
  aprobado y que nada esté marcado como ficticio.

Los ejemplos de este repositorio salen **intactos pero no publicables, a
propósito**: su perfil es inventado y la «aprobación» es una demostración con
rol `demo-reviewer`, sin ninguna persona real.

**Lo que el sello no hace:** no es una firma criptográfica (quien pueda
escribir en el repositorio podría editar el sello y sus hashes juntos; la firma
está en la hoja de ruta), no calcula el hash del video ya renderizado, no vuelve
a correr los auditores al verificar, y registra un rol, no una identidad.

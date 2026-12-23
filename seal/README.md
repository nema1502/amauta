# Seal · Sello

**English** · [Español](#español)

Every Amauta lesson travels with a **seal**: a small JSON file that says which
files make up the lesson, which curriculum objective it covers, which cultural
profile it was made from, which model drafted it (if any), which automatic
auditors it passed, and which person approved *exactly that*.

`seal.py` creates, approves and verifies seals. It needs only the Python
standard library; signatures use OpenSSH's `ssh-keygen`.

```bash
python seal/seal.py create  path/to/manifest.json
python seal/seal.py approve path/to/seal.json --role teacher \
    --video lesson.mp4 --key ~/.ssh/amauta_reviewer --signer teacher-1
python seal/seal.py verify  path/to/seal.json --video lesson.mp4
```

| Command | What it does |
|---|---|
| `create MANIFEST` | Validates the cultural profile, hashes the lesson files and the profile, **runs every auditor** listed in the manifest and writes `seal.json` with the approval `pending`. `--skip-audits` skips them (such a seal can never be approved). |
| `approve SEAL --role ROLE` | Records that a person approved exactly this record. `--video` binds the video they watched; `--key` and `--signer` sign the approval. It refuses when the seal is not intact or any auditor did not pass. `--name` only if the person agrees. |
| `verify SEAL` | Checks the seal against the files next to it and prints two verdicts. `--video` also checks the video file. `--production` is for a publishing step: it needs `--video` for a video lesson and exits 1 unless the lesson is publishable. |

`verify` never runs the commands written in a seal.

## Two verdicts, not one

**INTEGRITY: is everything still what was sealed?** Every lesson file, the
profile and the seal itself match their hashes, and a signature, if there is
one, matches.

**PUBLISHABLE: may this reach students?** Only when all of this holds:

- integrity is intact;
- every auditor passed, the required ones are there (script, numbers and, for a
  video capsule, layout), and each one is **the same auditor code as yours**,
  run on the sealed files and on this lesson's profile;
- the cultural profile is `approved` and its consent has not been withdrawn or
  expired;
- nothing is marked fictitious;
- the approval covers this record, names the video for a video lesson, and is
  **signed by someone on your list of reviewers**.

## Reviewers sign, and the list is yours

```bash
ssh-keygen -t ed25519 -f ~/.ssh/amauta_reviewer     # once, per reviewer
```

The institution keeps the public keys of its reviewers in `seal/allowed_signers`
(or another file given with `--signers`), one per line:

```text
teacher-1 namespaces="amauta-seal" ssh-ed25519 AAAAC3Nza... 
```

The list is read from your copy, never from the seal, so a seal cannot name its
own reviewers. A public seal holds a reviewer id such as `teacher-1`, not a
personal name, unless that person wants it there.

## Try it

The example lessons in this repository are intact and **not publishable, on
purpose**: their profiles are invented and their approvals are labeled demos.

```bash
python seal/seal.py verify examples/fractions/valle-ejemplo/seal.json
```

Change one character in `examples/fractions/valle-ejemplo/script.md` and run it
again: `INTEGRITY: BROKEN`. Undo it with
`git checkout examples/fractions/valle-ejemplo/script.md`. Editing a file and
re-creating the seal sends the approval back to `pending`: an approval cannot
move to content it never saw.

[`examples/agent-draft/`](../examples/agent-draft/) shows the other side: a
draft written by a model whose seal records that the review checklist was never
answered.

## The manifest

A manifest says what to seal. Paths are relative to the manifest, except the
auditor commands, which run from `root`.

```json
{
  "id": "fractions-valle-ejemplo",
  "title": "Fracciones: partes iguales de un todo (versión Valle Ejemplo)",
  "language": "es",
  "format": "vertical-capsule",
  "fictitious": true,
  "profile": "../../../profiles/valle-ejemplo/profile.json",
  "root": "../../..",
  "curriculum": { "objective_id": "...", "objective": "...", "source": "..." },
  "sources": [ { "type": "generated", "description": "...", "license": "CC BY 4.0" } ],
  "files": ["../lesson.py", "script.md", "../../../engine/comun/estilo.py"],
  "audits": [
    { "name": "script",  "command": "python engine/auditor/auditar_guion.py examples/.../script.md --perfil profiles/.../profile.json" },
    { "name": "numbers", "command": "python engine/auditor/auditar_numeros.py examples/.../script.md" },
    { "name": "layout",  "command": "python engine/auditor/auditar.py examples/fractions/lesson.py FractionsValle --perfil profiles/.../profile.json" }
  ]
}
```

A draft made by the agent also has `"ai": {"model": "...", "tool": "...", ...}`.
A leading `python` runs with the same interpreter as `seal.py`, so run `create`
where Manim is installed (the layout auditor needs it).

## What a seal contains (format 0.2)

| Field | Content |
|---|---|
| `seal_version`, `fictitious` | Format version, and whether the lesson or its profile is a demo |
| `lesson` | `id`, `title`, `language`, `format` and the `files` with their SHA-256 |
| `curriculum`, `sources` | The objective it covers, and where each piece comes from, with its license |
| `ai` | The model and tool that drafted it, or `null` when a person wrote it |
| `cultural_profile` | The profile's `id`, `version`, `status`, `fictitious`, `path` and SHA-256 |
| `audits` | For each auditor: command, auditor SHA-256, exit code, verdict, errors, warnings, time |
| `approval` | `pending`, or `approved` with `role`, date, the `digest` of what was approved, and optionally `video`, `signer`, `signature`, `name`, `note` |
| `record_sha256` | Hash of the whole record |

Text files are hashed with line endings normalized to LF, so a seal made on
Windows verifies on Linux.

## What a seal does not do

- **The hash alone does not stop a determined forger.** Someone with write access
  can rewrite a seal and its hashes; only a signature from a key on your list
  cannot be remade. Unsigned seals are never publishable.
- **It does not know who is behind a key.** Adding a person to the list, and
  taking them off, is the institution's process.
- **It does not judge the lesson.** It records that auditors ran and that a person
  signed; it cannot tell whether that person watched carefully.
- **It does not stop anyone from uploading another file.** Publishing tools must
  run `verify --production --video`.

---

## Español

Cada lección de Amauta viaja con un **sello**: un archivo JSON que dice qué
archivos la forman, qué objetivo del currículo cubre, con qué perfil cultural se
hizo, qué modelo escribió el borrador (si hubo uno), qué auditores pasó y qué
persona aprobó *exactamente eso*. Los comandos están arriba.

`verify` da dos veredictos separados:

- **INTEGRITY** (integridad): ¿todo sigue siendo lo que se selló?
- **PUBLISHABLE** (publicable): ¿puede llegar a los estudiantes? Hace falta que
  la integridad esté intacta; que hayan pasado los auditores requeridos (guion,
  cuentas y, en video, diseño), con el mismo código que el tuyo y sobre estos
  archivos; que el perfil esté aprobado y su consentimiento siga vigente; que nada
  sea ficticio; y que la aprobación nombre el video y esté **firmada por alguien de
  tu lista de revisores**.

La lista de revisores (`seal/allowed_signers`) la tiene la institución, no el
sello. Los ejemplos del repositorio salen **intactos pero no publicables, a
propósito**.

**Lo que el sello no hace:** el hash por sí solo no detiene a quien quiera
falsificar (solo la firma), no sabe quién está detrás de una llave, no juzga si
la lección es buena y no impide que alguien suba otro archivo: la herramienta que
publica debe correr `verify --production --video`.

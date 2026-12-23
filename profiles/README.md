# Cultural profiles · Perfiles culturales

**English** · [Español](#español)

## What a cultural profile is

A cultural profile is one JSON file in which a school or a region writes down
how it wants its lessons told: its languages, its local places, festivals and
crops, the ways its teachers explain things, the everyday examples students
already live, and the topics that must **not** be used.

People write and review it. The lesson tools only read it. That is how
*"culture is decided by the community, not by the AI"* becomes something a
program can check.

```
profiles/
  validate.py                 checks the format and the governance rules
  valle-ejemplo/profile.json  fictitious demo
  puerto-ejemplo/profile.json fictitious demo
```

Both profiles in this repository are **inventions made to show the format**.
They describe no real community and must never be used for a real school.
Their `status` is `draft` and `fictitious` is `true`, so the seal of a lesson
made from them can never say it is publishable.

## Format 0.1

| Field | Required | What it holds |
|---|---|---|
| `profile_version` | yes | Always `"0.1"` for now |
| `id` | yes | A slug: lowercase letters, digits and hyphens |
| `fictitious` | yes | `true` for demos, `false` for a real profile |
| `name` | yes | A human-readable name |
| `summary` | no | A short description. If present it cannot be empty |
| `version` | yes | `1.2.3` style. Change it whenever the content changes |
| `status` | yes | `draft`, `in_review` or `approved` |
| `license` | yes | `CC BY 4.0`, `CC BY-SA 4.0`, `CC0 1.0`, or `community-terms` with the conditions written in `license_terms` |
| `languages` | yes | List of `{code, name, role}`. `role` is `instruction`, `narration` or `subtitles`; at least one must be `instruction` |
| `curriculum` | yes | `level`, `framework` and optional `notes`: the regionalized curriculum this profile adapts |
| `places`, `festivals`, `crops` | yes | Lists of items with a `name` and optional `note` (festivals may add `when`). May be empty |
| `ways_of_explaining` | yes | At least one sentence on how people here explain things |
| `everyday_examples` | yes | At least one: `id`, `tags`, `description`, plus the plain-text fields a lesson needs (see below) |
| `avoid` | yes | List of `{topic, reason, keywords}`: what lessons must not use, and the words that reveal it. A keyword matches the start of a word, so `muert` also catches «muertes» |
| `consent` | yes | `{statement, scope, expires, withdrawn}`: how the community agreed, to which uses, until when (`YYYY-MM-DD` or empty) and whether it was withdrawn |
| `sources` | yes | List of `{type, description}`. `type` is `interview`, `workshop`, `document`, `observation` or `invented` |
| `review` | yes | List of `{role, date, decision}` with `date` as `YYYY-MM-DD` and `decision` as `approved`, `changes_requested` or `commented` |

Fields you invent yourself are allowed if their name starts with `x_`. Any other
unknown field is reported as a warning.

### Everyday examples

An example is both a description for people and a set of plain-text fields that
a lesson can drop into its sentences. The fractions lesson in
[`examples/fractions/`](../examples/fractions/) looks for the example tagged
`sharing` and uses:

```json
{
  "id": "share-festival-food",
  "tags": ["sharing", "fractions"],
  "description": "Cuatro familias se reparten, en partes iguales, una torta grande en la fiesta de la cosecha.",
  "setting": "la fiesta de la cosecha",
  "shared_item": "una torta grande",
  "shared_item_definite": "la torta",
  "group_plural": "familias",
  "group_singular": "familia"
}
```

Change those words and the same lesson is told in another setting. The
mathematics does not change.

## Governance rules

`validate.py` enforces what each `status` means:

| Status | What it requires |
|---|---|
| `draft` | Only a valid structure. Lessons must not be produced from it |
| `in_review` | A non-empty `consent.statement` and `consent.scope`, and at least one source |
| `approved` | Everything above, plus: the latest review from a **teacher** is `approved`; the latest review from a **community role** (`community_member`, `community_authority` or `language_speaker`) is `approved`; no role has an open `changes_requested`; the consent has not expired or been withdrawn; and, for a real profile, at least one source that is not `invented` |

**Consent can be taken back.** Set `consent.withdrawn` to the date and the
profile stops being usable: the agent refuses to draft from it, and lessons
already made from it stop being publishable. An expired `consent.expires` does
the same. Under `community-terms`, the conditions in `license_terms` apply to
the profile instead of a Creative Commons license; agree with the community
whether lessons made from it may be shared, and write it there.

Two privacy rules apply to every status. An email address anywhere in a
profile is an **error**, because profiles are public and must not hold
personal data. Something that looks like a phone number is a warning.

What the validator **cannot** do: it cannot know whether the consent is real or
whether the reviewers are who they say they are. A profile's `approved` status
is a record, backed by the institution's own process and by the Git history of
who changed what and when. The tools make it hard to skip the process by
accident. They do not replace the process.

## Using it

```bash
# Check every profile below a folder (Python standard library only)
python profiles/validate.py profiles

# Fail unless the profile is approved (what production tools should ask for)
python profiles/validate.py --require-approved profiles/my-school/profile.json
```

Other parts of Amauta read the same file:

- the script auditor (`engine/auditor/auditar_guion.py --perfil ...`) rejects a
  lesson script that names anything listed in `avoid[].keywords`;
- the lesson itself takes its setting and words from `everyday_examples`;
- the seal records the profile's id, version, status and hash, and refuses to
  call a lesson publishable while the profile is a draft or fictitious. See
  [`seal/`](../seal/).

## Writing a profile for a real community

Do not start from the files. Start from the people:

1. Talk with the teachers and with members of the community, and write down
   what they say in their own words.
2. Agree with them what may be published and for which uses. Write that down in
   `consent.statement` and `consent.scope`, with an expiry date if they want one.
   An open license such as CC BY cannot be taken back once someone has copied the
   file: explain that before they choose it.
3. Fill in the file with them, mark `fictitious` as `false`, and list how each
   part was gathered in `sources`.
4. Ask a teacher and a community member to review it, and record each review.
5. Move `status` from `draft` to `in_review` to `approved` only as the rules above allow.

If you are not part of the community, do not write its profile for it. See
[CONTRIBUTING.md](../CONTRIBUTING.md).

---

## Español

Un perfil cultural es un archivo JSON donde un colegio o una región escribe cómo
quiere que se cuenten sus clases: sus idiomas, sus lugares, fiestas y cultivos,
cómo explican los profesores, los ejemplos de todos los días y los temas que
**no** deben usarse.

Lo escriben y lo revisan personas; las herramientas solo lo leen. Así, «la
cultura la decide la comunidad, no la IA» se vuelve algo que un programa puede
comprobar.

- Los dos perfiles de este repositorio, `valle-ejemplo` y `puerto-ejemplo`, son
  **inventados para mostrar el formato**. No describen a ninguna comunidad real
  y no deben usarse con un colegio.
- Un perfil solo puede ser `approved` si tiene una declaración de
  consentimiento con su alcance, al menos una fuente, la aprobación de un
  profesor **y** la de alguien de la comunidad, y ningún cambio pendiente.
- El consentimiento puede vencer (`expires`) o retirarse (`withdrawn`): desde
  ese día el agente no usa el perfil y sus lecciones dejan de ser publicables.
  La comunidad puede usar sus propias condiciones (`community-terms`) en vez de
  una licencia Creative Commons, que no se puede revocar para las copias ya hechas.
- Un correo electrónico dentro de un perfil es un error: los perfiles son
  públicos y no llevan datos personales.
- El validador no puede saber si el consentimiento es real. Eso lo respalda el
  proceso de la institución y el historial de Git.

Para comprobar los perfiles:

```bash
python profiles/validate.py profiles
```

Si el perfil es de una comunidad real, se escribe **con** esa comunidad, no para
ella. Empieza por conversar con los profesores y las personas de la comunidad;
el archivo viene después. Mira [CONTRIBUTING.md](../CONTRIBUTING.md).

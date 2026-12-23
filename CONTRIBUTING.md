# Contributing · Cómo contribuir

**English** · [Español](#español)

Amauta is early. The most useful things you can do today are to run the
[example](examples/fractions/), try to break it, and tell us what is unclear or
wrong. Open an issue for that: no need to ask first.

## Ground rules

1. **Culture is decided by the community.** A cultural profile of a real
   community is written *with* that community, never for it. It needs a
   consent statement that says how the community agreed to publish it, and it
   is only `approved` after a teacher and a community member have reviewed it.
   Do not add a profile of a community you are not part of. See
   [`profiles/`](profiles/).
2. **No personal data.** No emails, phone numbers, names of students or
   families, photos of people. The profile validator rejects emails.
3. **Every image and every piece of data has a source and a license.** Do not
   add logos, trademarks, fonts, images or music that you do not have the right
   to publish under the license of this repository. If you are unsure, ask in an
   issue first.
4. **Respect what a community asks to avoid.** If a profile lists a topic to
   avoid, lessons made from it must not use that topic, not even as decoration.
5. **Nothing is published without a person's approval.** Do not weaken the
   seal or the auditors to make a lesson pass. If an auditor is wrong, fix the
   auditor and add a test.

## Licenses

Code is [MIT](LICENSE). Lessons and cultural profiles are
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). By contributing you
agree that your contribution is released under the license that applies to it.

## Working on the code

```bash
python -m unittest discover -s tests     # the tools' tests (standard library only)
python profiles/validate.py profiles     # every cultural profile
python seal/seal.py verify examples/fractions/valle-ejemplo/seal.json
```

- The tools in `profiles/`, `seal/`, `studio/` (the agent) and the script and
  arithmetic auditors use only the Python standard library, so they run
  anywhere. The capsule renderer and the layout auditor need Manim.
- A change to a tool comes with a test. A bug comes with a test that fails
  before the fix.
- The animation engine needs Manim and ffmpeg: see [`engine/`](engine/).
- If you change a file that a seal covers (a lesson, its script, a profile, the
  capsule renderer or the engine theme), the seal breaks on purpose. Re-create
  it with `seal/seal.py create` and say so in your pull request.
- Commit messages: short, in the imperative ("Add ...", "Fix ...").

## Be kind

People of very different backgrounds will read this project: teachers,
students, engineers, community members. Be respectful, be patient with each
other's language, and assume good faith.

---

## Español

Amauta está en una etapa inicial. Lo más útil que puedes hacer hoy es correr el
[ejemplo](examples/fractions/), intentar romperlo y contarnos qué no se
entiende o qué está mal. Abre un *issue*: no hace falta pedir permiso.

**Reglas básicas**

1. **La cultura la decide la comunidad.** El perfil cultural de una comunidad
   real se escribe *con* esa comunidad, nunca para ella. Lleva una declaración de
   consentimiento y solo pasa a `approved` cuando lo revisaron un profesor y
   alguien de la comunidad. No agregues el perfil de una comunidad de la que no
   eres parte.
2. **Sin datos personales.** Ni correos, ni teléfonos, ni nombres de estudiantes
   o familias, ni fotos de personas.
3. **Cada imagen y cada dato tiene fuente y licencia.** No agregues logos,
   marcas, tipografías, imágenes ni música que no puedas publicar con la licencia
   de este repositorio. Ante la duda, pregunta primero en un *issue*.
4. **Se respeta lo que la comunidad pide evitar**, ni siquiera como adorno.
5. **Nada se publica sin la aprobación de una persona.** No debilites el sello ni
   los auditores para que una lección pase: si un auditor se equivoca, se
   arregla el auditor y se agrega una prueba.

**Licencias.** Código: [MIT](LICENSE). Lecciones y perfiles culturales:
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

**Para trabajar en el código:** `python -m unittest discover -s tests`,
`python profiles/validate.py profiles` y `python seal/seal.py verify ...`. Los
cambios a una herramienta llevan una prueba. Si cambias un archivo que cubre un
sello, el sello se rompe a propósito: vuelve a crearlo con `seal/seal.py create`
y dilo en tu *pull request*.

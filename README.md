# Amauta

**An open AI lesson studio for public education.**
**Un estudio abierto de clases con IA para la educación pública.**

> *Amauta* was the name the Inca gave to their wise teachers.
> *Amauta* era el nombre que los incas daban a sus sabios maestros.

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

### Roadmap

- [x] Animation engine (Manim) with style themes: see [engine/](engine/)
- [ ] Automatic auditors (layout, sync, audio, script, images, licenses): layout, sync, audio and script are in [engine/](engine/); images and licenses are pending
- [ ] Cultural profile format, with a first example
- [ ] First end-to-end example lesson, with its seal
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

---

## Comunidad / Community

Desarrollado en Santa Cruz de la Sierra, Bolivia, en conexión con las comunidades de Bolivia y Santa Cruz.
Built in Santa Cruz de la Sierra, Bolivia, in connection with the communities of Bolivia and Santa Cruz.

Author / Autor: [Nicolas Mejia Agreda](https://www.linkedin.com/in/nicolas-mejia-agreda/) · [@nema1502](https://github.com/nema1502)

## License / Licencia

Code: [MIT](LICENSE). Lessons and cultural profiles: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

# Plan

One page: what Amauta builds next, for whom, and how you can tell whether it is
working. It is the current direction, not a promise of dates, and it will change
with what the first community tells us.

## The problem

A public school system cannot take AI-made lessons on trust. A lesson has to
follow its curriculum, speak from the culture of its students, be free of errors,
and have someone accountable for it. A finished video from an AI tool does not
show what the model was told, what was checked or who answers for it.

## The bet

Put the institution and the community in control of four things, as open code
they run themselves:

1. **The cultural profile**, written and reviewed by teachers and the community,
   with consent that can be withdrawn.
2. **The model**, open-weight, on their own server.
3. **The checks**, deterministic where possible, that anyone can rerun.
4. **The approval**, a signed record of who approved which lesson and video.

## First users

Teachers and curriculum staff of public schools in Bolivia, starting with
mathematics. A teacher asks for a lesson; a teacher and a community member review
the profile it speaks from; a teacher approves each lesson.

## In this order

| Step | Done means |
|---|---|
| 1. A real profile | One cultural profile written **with** a community, with recorded consent |
| 2. First lessons | Lessons drafted by the agent from that profile and reviewed by teachers, with what they changed written down |
| 3. Easy to run | A web page to request, review and sign a lesson, installed with one command on a modest server |
| 4. A voice | Narration with an open speech model in Spanish, then a first trial in an Indigenous language reviewed by native speakers |
| 5. A second place | Another school network adopts it, and approved lessons are shared openly with their seals |

## What we measure

- How many agent drafts pass the checks, and how many a teacher approves, after
  how much editing.
- Errors **people** find that the checks missed: each one becomes a new test.
- Time and cost per approved lesson on the institution's own hardware.

## Safeguards

- Nothing reaches students without a person's signature.
- A community can withdraw its consent; lessons made from its profile stop being
  publishable.
- No personal data of students or families in the repository or in seals.
- Open code (MIT) and open lessons and profiles (CC BY 4.0, or the terms the
  community sets).

## What could go wrong

- **Small models write weak lessons.** We measure it; the teacher edits, or the
  institution runs a bigger model on its server.
- **Checks give false confidence.** A seal says what was checked and by whom; the
  review checklist stays with a person.
- **A community's words used out of context.** Profiles say what to avoid, carry
  a consent with scope and expiry, and are reviewed by the community itself.

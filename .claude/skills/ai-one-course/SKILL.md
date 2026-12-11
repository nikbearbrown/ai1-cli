---
name: ai-one-course
description: Blueprint and build a course from an AI One book, where every week has Theory (the reading), a Lecture (deck), a Lab (a worked in-class run on one running case) and an Assignment (the same method on the student's own project). Use when the user types `course` or `/course`, asks to blueprint, build, check or adopt a course, or asks for a week's lecture, lab, run sheet, lab deck, assignment, syllabus or term schedule. Not for writing the book's chapters (that is the book spine).
---

# AI One course

Read [AI1.md](../../../AI1.md), then [conductor/course/README.md](../../../conductor/course/README.md), then the course repo's `STATUS.md`. The course gates C0 to C5 sit beside the book's gates. Work one gate's recipe at a time and stop for the human at each gate.

## Where to start

- **No `course.json`, or one in an older format:** run `python3 scripts/course-inventory.py --root .` and show the human what the course already has. Then follow [course-blueprint.md](../../../conductor/course/course-blueprint.md) (C0): the inventory's draft, then the interview, one block at a time.
- **`course.json` exists:** run `python3 scripts/check-course.py` and report the grid in plain words: which weeks are ready, and what each part still needs. Offer the next gate's recipe: [10-theory](../../../conductor/course/10-theory.md), [20-lecture](../../../conductor/course/20-lecture.md), [30-lab](../../../conductor/course/30-lab.md), [40-assignment](../../../conductor/course/40-assignment.md) or [50-term](../../../conductor/course/50-term.md).
- **A single week** ("build week 4's lab"): `python3 scripts/check-course.py --gate C4 --week 4`, fill the fields it names in `course.json`, then `python3 scripts/build-course.py`.

## Rules

- Edit `course.json`, never a generated page. Rebuild after every change. The build refuses to overwrite authored files; use `--adopt` only after a person agrees.
- Never invent the instructor's intent: outcomes, policies, grading, guest permissions and what a lab proves stay `[NEEDS HUMAN INPUT]` until they say.
- Never write `lab.dry_run` and never sign a gate. Only the instructor records a dry run, and only a person signs `STATUS.md` or `course.json` (`verify.py sign`).
- Students never need an API key. A lab names its host and a by-hand fallback; prepared data is never presented as a live result.
- No student names or student work in a course repo.
- Lecture decks follow `brutalist/DESIGN.md` and `brutalist/SLIDES.md`; make new ones with the brutalist-slides skill.
- The human is non-technical (P5). You run every command and report in plain language.

Return: what changed, the check grid after the change, and the specific decisions still waiting on the human.

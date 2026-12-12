# conductor/course/ — teaching a course from a book

**Executive summary.** A book's spine makes the chapters. A course also needs, for every week, a lecture, a lab and an assignment. This folder adds that layer. One file, `course.json`, holds the whole course. `scripts/build-course.py` turns it into every week page, lab run sheet, lab deck, assignment, syllabus and term schedule. `scripts/check-course.py` says, gate by gate, what is still missing. Six course gates (C0 to C5) run alongside the book's seven, and a person signs each one in `STATUS.md`.

Design Engineering (INFO 7375, [github.com/nikbearbrown/design-engineering](https://github.com/nikbearbrown/design-engineering)) is the model. [`examples/`](examples/README.md) holds its full `course.json`, migrated from its own data files.

## Every week has four parts

| Part | What it is | Who leads | Where it lives |
| --- | --- | --- | --- |
| **Theory** | The reading: book chapters, or named sections of them | the book | `chapters/`, listed in `theory.readings` |
| **Lecture** | The week's idea, as a deck shown in class | the lecturer | `lectures/week-NN-slug.html`, or an accepted deck where it already lives (`lecture.source`) |
| **Lab** | A worked, in-class run of the week's method on the **one running case**, using the course's **framework** on the named **AI host** | the lab lead | `labs/NN-slug.md` (run sheet) and `lab-decks/week-NN-slug.html` (process deck) |
| **Assignment** | The same method, applied by each student to **their own project** over the next week | the student | `assignments/NN-slug.md` |

The lab is never the hand-in. A student who copies the lab demo has not done the assignment.

One slug, `NN-slug` (for example `04-interaction-design`), names a week everywhere: the week page, the lab, its deck, the lecture and the assignment.

## Files in a course repo

| File | Who writes it | What it is |
| --- | --- | --- |
| `course.json` | agent and human, through the recipes | **All** course data. Checked against [`course.schema.json`](course.schema.json). Signed with `python scripts/verify.py sign course.json`. |
| `course-spec.md` | human (agent drafts) | Why the course is the way it is: the decisions and their reasons. No week list (that is `course.json`). |
| `project.md` | human | The term project. |
| `syllabus-policies.md` | human only | Attendance, AI use, late work, integrity, accessibility. Embedded in the syllabus. |
| `instructor-notes.md` | human | For the next instructor. Not published. |
| `evidence-templates.md` | copied | Decision receipt, test card and evidence row for students. |
| `terms/<term>/term.json` | human (agent drafts) | The only place dates live. Checked against [`term.schema.json`](term.schema.json). |
| `fixtures/<case>/` | agent and human | The running case's teaching copy: small, fictional or public, no private data. |
| `weeks/`, `labs/`, `lab-decks/`, `assignments/`, `lecture-appendices/`, `syllabus.md`, `terms/<term>/README.md`, `terms/<term>/handouts/` | **generated** | Never edit by hand. Each carries a marker line, and the build refuses to overwrite any file without one. |
| `lectures/week-NN-slug.html` | authored (deck) | Lecture decks. Until one exists, the build writes a placeholder slot page there. |

Seed copies of the human files are in [`templates/`](templates/). They are copied into a course once, at C0, and never synced after that.

## The course gates

| Gate | Recipe | Passes when |
| --- | --- | --- |
| **C0** Course blueprint | [course-blueprint.md](course-blueprint.md) | Every week named with a TL;DR. Running case, framework, AI host and fallback, grading, project and meeting time chosen, with reasons in `course-spec.md`. |
| **C1** Theory map | [10-theory.md](10-theory.md) | Every reading points at a real file; 3 to 5 outcomes a week. |
| **C2** Lectures | [20-lecture.md](20-lecture.md) | A deck for every week, or an external lecturer with permission noted. |
| **C3** Labs | [30-lab.md](30-lab.md) | Every run sheet complete, with pass and fail written before the run; **the instructor has dry-run every lab (human only)**. |
| **C4** Assignments | [40-assignment.md](40-assignment.md) | Parts and points add up to the grading scheme, with an anchor for every quality band. |
| **C5** Term pack | [50-term.md](50-term.md) | Dated term file, policies, project page, nothing left as `[NEEDS HUMAN INPUT]`, generated pages current, `course.json` signed. |

C1 to C4 can be worked week by week and in any order once C0 is signed. A finished week is useful before the whole course is.

The course gates sit beside the book's gates. Append [`templates/STATUS-course.md`](templates/STATUS-course.md) to the course's `STATUS.md`. A week's Theory points at chapter files, so chapters that do not exist yet go through the book spine (Blueprint, Research, Draft and so on), not through the course recipes.

## Commands (the agent runs these; the human never needs to)

```bash
python3 scripts/course-inventory.py --root .                   # what this course already has
python3 scripts/course-inventory.py --root . --draft course.draft.json   # a first course.json (never overwrites)
python3 scripts/check-course.py                                # status grid, week by week
python3 scripts/check-course.py --gate C3 --week 4             # exactly what week 4 still needs, through C3
python3 scripts/build-course.py                                # write every generated page
python3 scripts/build-course.py --check                        # change nothing; fail if any page is stale or orphaned
```

`--course FILE` on either the build or the check uses a draft `course.json` kept somewhere else, so a course can be checked without writing into it.

## Rules that hold in every recipe

1. **Never invent the instructor's intent.** Anything that is their decision (outcomes, policies, grading, what a lab proves) is written as `[NEEDS HUMAN INPUT]` until they say it. The check counts every one that is left.
2. **Prepared data is never a live result.** A lab names its AI host and a by-hand fallback. When the host is down, the AI step is marked **not run**.
3. **Only a person records a dry run.** `lab.dry_run` says that the instructor ran the lab once, on the named host, on a given date. An agent never writes it.
4. **Students never need an API key.** The host is something they sign in to (for example Claude Code on their own plan), with a by-hand route for anyone who cannot.
5. **Dates live only in `terms/<term>/term.json`.** Weeks are numbered, not dated.
6. **Never overwrite an authored file.** The build refuses. To take over an old generated copy, use `--adopt GLOB` once, after a person has looked at it.
7. **No student names or work** in a course repo. Examples are fictional or public.

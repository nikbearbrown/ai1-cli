# C3 — Labs

**A worked, in-class run of the week's method on the one running case, using the framework on the named AI host.** A lab has two outputs: a run sheet (`labs/NN-slug.md`) to follow, and a process deck (`lab-decks/week-NN-slug.html`) to project. Both are built from the week's `lab` block. The lab shows the method; the assignment is where students use it on their own project.

## What a run sheet says, in order

The build writes these sections from `course.json`. Fill the fields, not the page.

| Section | Field(s) | What to write |
| --- | --- | --- |
| 1. Executive summary | `title`, `summary` | One line: what this lab does to the running case. |
| 2. Predict | `predict` | One question everyone answers **before anything runs**, for example "Which of these two drafts will the checker refuse, and why?" The first answer is kept, and a wrong prediction counts as evidence, not as a penalty. |
| 3. What already exists | `exists` | What the running case already has, and the gap this lab closes. The page adds the running case, the framework and the link back to the lecture's point. |
| 4. Methods | `starting_data`, `tools` (optional), `steps`, `record`, `prompt`, `replay` (optional) | The **exact** input, shown on the page, never a pointer to a private file. Two or more steps a person can follow. What students write down while it runs. With a framework: the copyable prompt, with the starting data inside it. `replay` is an offline script that replays prepared data; the page says it is not a live run. |
| 5. Evaluation, written before the run | `pass`, `fail`, `worked_outcome` | What counts as pass and what counts as fail, written **before** the run, and what a correct run produces on the case. |
| 6. Your turn | (from the assignment) | Links to the assignment and says that the demo is not a submission. |
| 7. Sources and limits | `sources`, `limits` | Where the case material comes from (pinned to a commit where possible), and **what this lab does not establish**. |

Host, fallback, minutes and driver come from `course.json`'s `host` and `lab_defaults`, and a lab can override any of them. The page always says what to do when the host is unavailable: take the by-hand route and mark the AI step **not run**.

The process deck needs short slide text in `lab.deck`: a `headline`, then `cases`, `steps` and `outcomes` as `[label, text]` pairs. Keep each to one line. The build makes eight slides: title, Predict, What exists, Input, Process, Live handoff, Evaluation, Your turn.

## Converting an NEU lesson (Predict → Build It → Use It → Ship It → Verify)

Courses with `lessons/NN-*/README.md` already have most of a lab. Map, do not paste:

| Lesson section | Becomes |
| --- | --- |
| Predict | `lab.predict` |
| Build It and Use It | `lab.steps` and `lab.record`. If students build at their own keyboards in class, set `"driver": "students"` and `minutes` to what fits the lab segment. |
| Verify | `lab.pass`, `lab.fail` and `lab.limits` (what a passing run does not prove) |
| Ship It | the **assignment**'s parts and deliverables (40-assignment.md), not the lab |
| Assessments (ungraded self-checks) | stay where they are; link them from `theory.summary` if useful |

The lesson usually works on each student's own problem. A lab works on the **running case**, so rewrite `starting_data`, `exists` and the steps around the case's fixture.

## The dry run: human only

Before a lab is taught, the instructor runs it once on the named host, start to finish, and records it:

```json
"dry_run": {"by": "Name", "date": "2027-01-05", "host": "Claude Code (own plan)", "result": "Passed; step 3 took 12 minutes, trimmed the input."}
```

**An agent never writes `dry_run`,** not even after running the steps itself. An agent's run can go in `x_agent_run` as a note. Only the instructor's run tells you the lab works in their hands, on their host, in the minutes the class has. The check marks this gap `[human only]`.

## Check

```bash
python3 scripts/check-course.py --gate C3 --week 4
python3 scripts/build-course.py
```

Open the lab deck in a browser and step through it once.

## GATE C3 — labs ready (HUMAN)

- [ ] Every run sheet has every section above, with pass and fail written before the run.
- [ ] Every lab fits its minutes.
- [ ] The instructor has dry-run every lab and recorded it.

# C0 — Course blueprint (`/course`)

**Plan the course before building its weeks.** This is the course version of the book's Blueprint. It ends with a `course.json` in which every week is named and the course-wide choices are made, plus a `course-spec.md` that says why.

## When to run

- **A new course from a book.** The book's GATE 0 is signed, so its outline exists. Chapters do not need to be written yet.
- **An existing course** with chapters, decks or lessons but no labs or assignments in this form. Start with the inventory (step 1 below).

## Step 1 — take stock (existing courses)

```bash
python3 scripts/course-inventory.py --root .
python3 scripts/course-inventory.py --root . --draft course.draft.json
```

The inventory lists chapters, decks, lessons, labs, assignments, syllabus and planning files. It proposes one week per lesson, or per numbered chapter when there are no lessons. Decks are matched to weeks by the words in their titles. A matching number helps but never decides alone. Show the human the proposed week map and the unmatched decks. Every guess in the draft is marked `[NEEDS HUMAN INPUT]` or kept under an `x_` key (`x_source`, `x_more_sources`, `x_legacy`, `x_inventory`) for the human to confirm.

If the course already has a `course.json` in an older format, **do not overwrite it.** Search the repo for scripts that read it (`grep -rn "course.json" --include=*.py --include=*.sh --include=*.mjs .`). Only after the human agrees, rename it (for example `git mv course.json course.legacy.json`), update those scripts, and move the draft into place.

For a new course, copy `conductor/course/templates/course.json` instead.

## Step 2 — the interview

Ask one block at a time and stop for an answer after each. Write each answer into `course.json` and its reason into `course-spec.md`. Where the human has no answer yet, leave `[NEEDS HUMAN INPUT]`. Do not fill it in for them.

1. **The course.** Code, title, audience, the catalog description, and 4 to 7 outcomes for the whole course.
2. **The weeks.** Confirm the week map: which chapter or chapters each week reads, which weeks are practice (`"kind": "practice"`, ungraded), and where the project milestones fall. One sentence of TL;DR per week, saying what a student can do after it. The agent may draft TL;DRs from each chapter's own "what you will be able to do" text, but it puts them in `x_tldr_proposed` until the human approves them. When the human has asked the agent to build straight through without stopping, the agent writes its drafts into `tldr` (and the other fields) instead, marks each with an `x_note` saying it is an unapproved draft, and lists them for approval at the end. The gate is still the human's to sign.
   - **Assignment rhythm.** The template assumes one graded assignment a week. If the course grades less often (for example one assignment per three chapters), put each graded assignment on the week it is due, with `"covers": [4, 5, 6]`, and give the weeks in between `"graded": false`: their assignment is ungraded practice, and their pages link to the graded one they build toward.
3. **The running case.** The one project every lab works on, the same all term. Each lab adds to it or tests it. It needs a teaching copy in `fixtures/<case>/` that is small and has no private data. Design Engineering uses Jung AI.
4. **The framework.** The toolkit labs use on that case, for example Madison, or `none`. With a framework, every lab gets a copyable prompt.
5. **The AI host and the fallback.** Where the AI runs in class, for example Claude Code on each student's own plan: never an API key. Then the by-hand route for when the host is down. These are course defaults; a lab can override them.
6. **How a lab runs.** Who drives (the instructor demonstrating, or students at their own keyboards), how many minutes, and what a student shows before leaving (`lab_defaults.completion`, if anything).
7. **Meeting time.** Total minutes a week and the split, for example 75 lecture + 75 lab. The lab minutes cap every lab. A class that meets twice a week (one lecture session, one lab session) is two segments that add up to the week, with `meeting_day` a list in the term file. Until the human confirms, `meeting.note` keeps `[NEEDS HUMAN INPUT]` and C0 stays open.
8. **Grading.** The default is 80 points of requirements (from each assignment's parts) plus 20 points of relative quality (compared across students on the same assignment), with five bands. Other splits are expressed as components, for example the NEU split of 60 implementation + 10 Frictional + 10 GitHub posting + 20 relative quartile. Exactly one component comes from the parts; at most one is relative quality.
9. **Routes (optional).** Named ways to do the same assignment, for example Creative, Creative Engineer and Engineering. Each assignment then says what each route builds.
10. **The term project.** Its title, its page (`project.md`) and its milestones.
11. **Who teaches what.** Instructors and which segments each leads. A guest lecturer's weeks use `"status": "external"` with `owner` and `permission`.

Then copy the other templates into the course root if they are missing (`course-spec.md`, `project.md`, `syllabus-policies.md`, `instructor-notes.md`, `evidence-templates.md`), and append `templates/STATUS-course.md` to `STATUS.md`.

## Step 3 — check and build

```bash
python3 scripts/check-course.py --gate C0
python3 scripts/build-course.py
```

The build works from C0 onward. Unfinished fields show on the pages as `[NEEDS HUMAN INPUT]`, so a half-built course is visibly half-built. If the build refuses to overwrite files, they are authored. Rename them, or, if a person confirms they are old generated copies, rerun once with `--adopt`.

## GATE C0 — course blueprint approved

- [ ] `check-course.py --gate C0` passes.
- [ ] The human has read the week map (`weeks/README.md`) and agrees it is the right course.
- [ ] `course-spec.md` gives the reason for each course-wide choice.

Record the sign-off in `STATUS.md` (C0). Then work C1 to C4, week by week.

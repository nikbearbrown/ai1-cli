## Course gates

This block goes at the end of the course repo's `STATUS.md`, after the book's spine. The book gates cover the chapters. These cover the teaching: one lecture, one lab and one assignment per week. A course gate can be worked while the book is still moving, but a week's Theory points at real chapter files, so C1 needs the chapters to exist.

`python3 scripts/check-course.py --gate C<n>` lists what is missing for each gate. It never signs one.

- [ ] **C0 — Course blueprint**
  - Every week named, with a TL;DR. Running case, framework, AI host and fallback, grading, project and meeting time chosen. `course-spec.md` gives the reasons.
  - Signed: ______  Date: ______  Evidence: `check-course.py --gate C0`

- [ ] **C1 — Theory map**
  - Every week's readings point at real files; 3 to 5 outcomes per week.
  - Signed: ______  Date: ______  Evidence: ______

- [ ] **C2 — Lectures**
  - Every week has an authored deck at `lectures/week-NN-slug.html`, or an external lecturer with permission noted.
  - Signed: ______  Date: ______  Evidence: ______

- [ ] **C3 — Labs  (dry runs are HUMAN ONLY)**
  - Every run sheet complete (Predict, starting data, steps, pass and fail written before the run, limits), and the instructor has run each lab once on the named host and recorded it in `lab.dry_run`.
  - Signed (human): ______  Date: ______

- [ ] **C4 — Assignments**
  - Every graded week has complete parts and points that add up to the grading scheme, with a quality anchor for each band.
  - Signed: ______  Date: ______  Evidence: ______

- [ ] **C5 — Term pack**
  - `terms/<term>/term.json` dated; policies, project page and description written; no `[NEEDS HUMAN INPUT]` left; `build-course.py --check` passes; `course.json` signed (`python scripts/verify.py sign course.json`).
  - Signed: ______  Date: ______  Evidence: ______

**→ When C0 to C5 are signed, the course is ready to teach for that term.**

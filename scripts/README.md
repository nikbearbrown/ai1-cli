# scripts/

Runnable code for this book (run from the book root). **Prompts live in
`conductor/`, not here.**

## svg-to-png.mjs
Converts every `images/**/*.svg` to a 300dpi PNG. Idempotent.
```bash
node scripts/svg-to-png.mjs
```
**Requires:** `sharp`, `glob` (`npm install`).

## svg-visual-audit.mjs
Semantic + geometric figure audit — bad sub/superscripts, broken math notation,
text overflow. Used in Phase 6 (Check Images).
```bash
DRY_RUN=1 node scripts/svg-visual-audit.mjs          # report only
ANTHROPIC_API_KEY=sk-ant-... node scripts/svg-visual-audit.mjs   # AI fixer
```

## build-course.py, check-course.py, course-inventory.py, course_lib.py
The course layer (see `../conductor/course/README.md`). `course-inventory.py`
takes stock of an existing course and drafts a `course.json` (never overwrites).
`build-course.py` generates the week pages, lab run sheets, lab decks,
assignments, syllabus and term schedules from `course.json`, and never
overwrites a file without its generator marker. `check-course.py` reports what
each course gate (C0 to C5) still needs. Python 3.9+, standard library only.
```bash
python3 scripts/course-inventory.py --root . [--draft course.draft.json]
python3 scripts/build-course.py [--check] [--course FILE] [--adopt GLOB]
python3 scripts/check-course.py [--gate C3] [--week 4] [--json] [--course FILE]
```

## sync-to-book.sh
Propagates canonical scripts & recipes from this (source-of-truth) repo into
another book repo, per `../SOURCE-MANIFEST.md`. Overwrites canonical files, seeds
blank templates from `../templates/seed/` only if missing, never touches the
book's content/data/secrets. Runs on macOS's stock `/bin/bash` (3.2).
```bash
scripts/sync-to-book.sh [--dry-run] <target-book-dir>
```

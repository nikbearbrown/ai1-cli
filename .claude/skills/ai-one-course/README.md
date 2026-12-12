# ai-one-course

A skill for turning an AI One book into a course where every week has a Theory reading, a Lecture deck, a Lab and an Assignment.

- **Procedure:** [`conductor/course/`](../../../conductor/course/README.md): one recipe per course gate (C0 to C5).
- **Data:** one `course.json` per course, checked against [`conductor/course/course.schema.json`](../../../conductor/course/course.schema.json).
- **Scripts:** `scripts/course-inventory.py` (take stock of an existing course), `scripts/build-course.py` (generate the pages), `scripts/check-course.py` (what each gate still needs).
- **Example:** Design Engineering, in [`conductor/course/examples/`](../../../conductor/course/examples/README.md).

Canonical in `ai1-cli`; synced to course repos by `scripts/sync-to-book.sh`.

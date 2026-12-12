# C2 — Lectures

**One deck per week, defending one point.** The lecture teaches the week's idea. It does not depend on the lab; the lab applies the idea.

## For each week

1. **The point.** Write `lecture.point`: the one claim the lecture defends, in a sentence. It also appears on the lab sheet as the lab's link back to the lecture.
2. **The deck.** There are three cases:
   - **An existing deck in this repo.** Put its path in `lecture.source` and set `lecture.status` to `draft`. It stays where it is, and the week pages link to it there, so links already given out (Canvas, email) keep working. Do not copy it.
   - **No deck yet.** Make one with the **brutalist-slides** skill (`.claude/skills/brutalist-slides/`), following `brutalist/DESIGN.md` and `brutalist/SLIDES.md`. Save it at `lectures/week-NN-slug.html` and set `status` to `draft`. Until then, the build writes a placeholder slot page at that path that says "materials pending".
   - **Someone else teaches it.** Set `status` to `external`, `owner` to their name, and `permission` to what they have agreed to (credit, reuse, recording). A pending permission blocks C5, not C2.
3. **Bridge (optional).** When the lecturer is outside the AI part of the course (a guest, or a design lecturer), add `lecture.bridge`: a question, two or three lenses (`[label, text]` pairs), and how to apply them. The build makes a short appendix deck from it in `lecture-appendices/`.
4. **Sign.** When the human has taught from it or approved it, set `status` to `signed`.

Motion follows `brutalist/DESIGN.md` (or the course's existing deck style, when a new deck must match decks already in use): fades and small translates only, and `prefers-reduced-motion` turns every animation off.

## Check

```bash
python3 scripts/check-course.py --gate C2
```

## GATE C2 — lectures ready

- [ ] Every week has a point and an authored deck, or an external owner with permission recorded.
- [ ] The human has looked at every deck.

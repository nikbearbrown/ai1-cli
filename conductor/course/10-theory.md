# C1 — Theory map

**The reading for each week, pointed at real files, with outcomes a student can be checked on.** The course does not rewrite the book. It picks what each week reads.

## For each week

1. **Readings.** List each reading in `theory.readings` with `title` and `file` (a path in this repo), or `url` for outside material. Use `sections` to name only the part to read (for example `"Part B"` or `"§2 to §4"`). When a week draws on two kinds of reading, name them with `strand` (Design Engineering uses `Design theory` and `AI theory`). The check warns when one strand is more than three times the other in words.
2. **Outcomes.** Three to five per week. Each starts with a verb whose result can be checked ("compare two recovery paths and name the one a first-time user finishes"), not "understand". They come from the chapter's spec (`chapters-spec.md`) when it has one. A reading-only claim is not an outcome.
3. **Summary (optional).** One or two sentences in `theory.summary` on why this reading comes now.

A chapter that does not exist yet is a book problem, not a course problem. Leave the reading's `file` as `[NEEDS HUMAN INPUT] chapter not written yet` and take the chapter through the book spine.

## Check

```bash
python3 scripts/check-course.py --gate C1
```

## GATE C1 — theory mapped

- [ ] Every reading's file exists (or has a working URL).
- [ ] Every week has 3 to 5 checkable outcomes.
- [ ] The human has read the reading list and agrees with the load per week.

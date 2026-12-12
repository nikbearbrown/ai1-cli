# C4 — Assignments

**The week's method, used by each student on their own project, graded against parts they can check before handing in.** The assignment page is built from the week's `assignment` block and the course's `grading`.

## For each graded week

1. **Purpose, scope and what to bring.** `purpose`: one sentence on what the student gets out of it. `scope`: how big, and what may be mocked or prototyped (say that mocked states and real AI actions must be labelled). `bring`: what to have before starting, usually last week's output.
2. **Parts.** Usually four. Each has a `title`, the `standard` it is held to, three to four `checks` each with `points`, an `example` (fictional or public), and a `deliverable` (the exact thing to hand in). **The check points across all parts add up to the grading component whose source is `parts`**: 80 in the default scheme, 60 in the NEU one. Design Engineering uses 8 + 8 + 4 per part.
3. **Relative quality.** `quality.standout`: what standout looks like for *this* assignment. `quality.anchors`: one sentence per band that can earn points, from the top down (four for the five default bands, whose last is 0; four for a quartile rubric, whose bottom band is 0–4). These say how work is compared, not a quota.
4. **Routes (if the course has them).** `routes`: what each named route builds for this assignment. The task and rubric stay the same whatever the route.
5. **Pitfalls, starter, next.** Common mistakes; a blank-page outline (`starter`); how the output feeds next week (`next`, not needed in the last week).

A practice week (`"kind": "practice"`) gets an assignment page with no points.

**Assignments that span weeks.** When one graded assignment covers several weeks, put it on the week it is due with `"covers"` (for example `[4, 5, 6]` on week 6), and set `"graded": false` on the weeks it covers. Those weeks keep an ungraded practice assignment (often the lesson's existing Assessment), and their pages say which graded assignment they build toward. The check warns when two graded assignments cover the same week.

The page adds the parts the course sets once: the grading table, the quality bands, how to submit, where to get unstuck (`assignment_defaults`), and a checklist before handing in. Fixed components (for example 10 points for GitHub posting) appear in the table from `grading.components`.

## When converting old assignments

Keep what was asked, and change the shape: split it into checkable parts, put the points on checks rather than on vague criteria, and move any dates into the term file. Note in `instructor-notes.md` where each old assignment now lives.

## Check

```bash
python3 scripts/check-course.py --gate C4 --week 4
```

## GATE C4 — assignments ready

- [ ] Every graded week's points add up.
- [ ] Every check can be verified from what is handed in.
- [ ] The human has read every assignment as a student would.

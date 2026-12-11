# Course examples

## Design Engineering (INFO 7375)

[`design-engineering.course.json`](design-engineering.course.json) is the complete course from [github.com/nikbearbrown/design-engineering](https://github.com/nikbearbrown/design-engineering) at commit `f2c6696` (December 2026): 15 weeks (Week 0 is practice), an external design lecturer with an AI lab, Jung AI as the running case, Madison as the framework, three routes, and 80 + 20 grading.

It was produced by [`migrate-design-engineering.py`](migrate-design-engineering.py) from the six data files that course used before this template existed. The script is kept as a worked example of moving an existing course onto the template. It copies content only. Where the old course never recorded something the template requires, it writes `[NEEDS HUMAN INPUT]` rather than inventing it, so the check shows exactly what is missing:

- the Predict question for every lab;
- the meeting time budget;
- the named AI host (the course said "a supported assistant");
- course outcomes, the catalog description and the term project;
- per-week Theory outcomes;
- the instructor's dry run of each lab (human only).

Building it reproduces the course's run sheets and assignments with the same content in the template's section order. Week 4's run sheet, for example, gains a Predict section and the host-and-fallback line, and keeps its starting data, steps, prompt, pass and fail criteria, sources and limits.

To look at it built:

```bash
git clone https://github.com/nikbearbrown/design-engineering /tmp/de && cd /tmp/de
mv course.json legacy-course.json
cp <ai1-cli>/conductor/course/examples/design-engineering.course.json course.json
python3 <ai1-cli>/scripts/build-course.py --root . --adopt 'labs/*.md' --adopt 'assignments/*.md' \
  --adopt 'lab-decks/README.md' --adopt 'lectures/README.md'
python3 <ai1-cli>/scripts/check-course.py --root .
```

The `--adopt` flags are needed once, because that course's pages were generated before the template's marker line existed.

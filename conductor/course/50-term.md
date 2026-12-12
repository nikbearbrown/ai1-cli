# C5 — Term pack

**Everything a specific term needs: dates, policies, the project page, and a signed course.** Weeks are numbered; the term file is the only place they get dates.

## Steps

1. **The term file.** Copy `conductor/course/templates/term.json` to `terms/<term>/term.json` (for example `terms/spring-2027/term.json`). List each class meeting: its date, the week it teaches, and any guest. A class that meets twice a week sets `"meeting_day": ["Tuesday", "Friday"]` and gives each session a `"segment"` (`"lecture"` or `"lab"`): the schedule then shows the deck on the lecture day and the run sheet, handout and due date on the lab day. Add `no_class` days. The human confirms every date against the official calendar. The check catches dates that fall on the wrong weekday and weeks that are missing or taught twice.
2. **Build.** `python3 scripts/build-course.py` writes `terms/<term>/README.md` (the dated schedule, with due dates computed as each session plus `grading.due_after_days`) and one lab handout per week in `terms/<term>/handouts/`.
3. **Policies.** `syllabus-policies.md` is written by the instructor, with the institution's required statements pasted in unchanged. An agent may lay out the headings and nothing else.
4. **Project page and description.** `project.md` and `course.json`'s `description`.
5. **Nothing left open.** `check-course.py --gate C5` lists every remaining `[NEEDS HUMAN INPUT]`, every lecture that is not yet signed, and every guest whose permission is still pending.
6. **Pages current.** `python3 scripts/build-course.py --check` must pass: no stale pages and no orphaned ones. An orphan is an old generated page that `course.json` no longer produces. Delete it once nothing links to it, after the human agrees.
7. **Sign the course.** The human signs `course.json`: `python scripts/verify.py sign course.json --by NAME`. That signature covers every generated page. If `course.json` changes afterwards, the build says the signature no longer covers the pages, and the course needs signing again.

## GATE C5 — ready to teach this term

- [ ] `python3 scripts/check-course.py --gate C5` passes.
- [ ] The human has opened the term schedule and one week page as a student would.

When C0 to C5 are signed, the course is ready to teach for that term. The next term needs only a new `terms/<term>/term.json` and a C5 pass.

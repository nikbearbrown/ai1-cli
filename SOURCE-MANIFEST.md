# SOURCE-MANIFEST.md

**ai1-cli is the source of truth for scripts and recipes.** This manifest declares
exactly which files propagate to other book repos, which are seeded once, and
which are never touched. `scripts/sync-to-book.sh` reads the lists below.

Three categories:

- **CANONICAL** — overwritten on every sync. The shared tooling and prompt-sets.
  Never edit these in a downstream book; edit them here and re-sync.
- **SEED** — copied only if missing in the target. Per-book templates you fill in
  (planning docs, configs, status, an empty fact dictionary). Copied from the
  blank templates in `templates/seed/`, never from ai1-cli's own root copies.
- **PROTECTED** — never copied or overwritten. The book's own content, generated
  outputs, data, secrets, and audit trail.

> The blocks below (between the `sync:` markers) are the machine-readable lists
> the sync script parses. Keep edits inside the markers. Paths are relative to a
> book root; a trailing `/` means the whole directory.

---

## CANONICAL — overwrite on every sync

<!-- sync:canonical -->
AI1.md
CONDUCTOR.md
CLAUDE.md
AGENTS.md
HELP.md
HOW-TO-USE.md
MODES.md
KEYS.md
SOURCE-MANIFEST.md
.gitignore
.env.example
build.sh
graphs.sh
build-canvas.sh
build-site.sh
build-imscc-standard.py
build-react-site.py
build-anki.py
build-quizzes.py
build-exercises.py
scripts/verify.py
scripts/svg-to-png.mjs
scripts/svg-visual-audit.mjs
scripts/extract-cards.py
scripts/gen-audio.py
scripts/build-apkg.py
scripts/sync-to-book.sh
scripts/README.md
scripts/course_lib.py
scripts/build-course.py
scripts/check-course.py
scripts/course-inventory.py
.claude/skills/ai-one-textbook/README.md
.claude/skills/ai-one-textbook/SKILL.md
.claude/skills/ai-one-course/README.md
.claude/skills/ai-one-course/SKILL.md
conductor/
voices/README.md
voices/wonder/VOICE.md
voices/generic/VOICE.md
voices/socratic/VOICE.md
voices/sardonic/VOICE.md
voices/narrative/VOICE.md
voices/pragmatist/VOICE.md
voices/teardown/VOICE.md
facts/facts_store.py
facts/facts.py
facts/extract-facts.py
facts/facts-sources.yaml
facts/README.md
facts/CONTRIBUTING.md
facts/EXTRACTING-FROM-OPENSTAX.md
facts/FACTCHECKER-INTEGRATION.md
<!-- /sync:canonical -->

`conductor/` is copied whole — it holds only recipes (phase prompts, the editions
menu, design, VERIFICATION.md, and `conductor/course/`: the course recipes, schemas,
deck assets and blank course templates); no generated data lives there. The course
templates are copied into a course by the `/course` recipe at C0, not by the sync,
so a book that is not a course never gets a `course.json`. `voices/` copies
only the README and the `VOICE.md` specs — never the rewritten chapter outputs.

---

## SEED — copy only if missing (per-book templates)

<!-- sync:seed -->
README.md
STATUS.md
metadata.yaml
package.json
anki-config.yaml
quiz-config.yaml
exercises-config.yaml
book.md
outline.md
vision.md
architecture.md
chapters-spec.md
risks.md
styles/kindle.css
styles/kindle-book.css
facts/facts.json
facts/facts.json.verified.json
<!-- /sync:seed -->

These carry per-book values (title, gate state, configs, filled planning docs, the
book's own fact dictionary). A new book gets them; an existing book keeps its own.

The source for each path is `templates/seed/<path>`: a blank template with
`[BOOK TITLE]` and `[NEEDS HUMAN INPUT]` placeholders. ai1-cli is itself a book,
so its root copies of these files hold the AI1 CLI book's own title, plan, and
gate state, and are never seeded. To change what a new book starts with, edit
the template. Every path in this list needs a template; the sync warns and skips
any that is missing. `templates/` lives only in ai1-cli and is never synced.

---

## PROTECTED — never copied, never overwritten

<!-- sync:protected -->
chapters/
images/
d3/
output/
pantry/
editions/
.env
.git/
node_modules/
**/*.verified.json
voices/*/[0-9]*.md
facts/facts.json
facts/facts.json.verified.json
course.json
course-spec.md
project.md
syllabus-policies.md
instructor-notes.md
evidence-templates.md
terms/
weeks/
lectures/
lecture-appendices/
labs/
lab-decks/
assignments/
fixtures/
<!-- /sync:protected -->

The book's content (`chapters/`), figures, built artifacts, generated edition and
voice outputs, the fact dictionary's data, secrets (`.env`), every
`.verified.json` sign-off sidecar, and a course's own files (`course.json`, its
planning pages, terms, weeks, lectures, labs, assignments and fixtures) are
off-limits. `facts.json` and its sidecar
appear in both SEED and PROTECTED: seeded empty for a new book, never overwritten
after.

---

## How to propagate

```bash
# from the ai1-cli repo root — push canonical files into one book
scripts/sync-to-book.sh ../some-other-book

# preview without writing
scripts/sync-to-book.sh --dry-run ../some-other-book

# update every sibling book
for b in ../*/ ; do [ "$b" = "../ai1-cli/" ] || scripts/sync-to-book.sh "$b"; done
```

The sync **overwrites CANONICAL**, **seeds SEED only if missing**, and **never
touches PROTECTED**. Because downstream books treat canonical files as read-only,
the only place to change a script or recipe is here — then re-sync.

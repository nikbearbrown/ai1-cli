#!/usr/bin/env python3
"""One-off migration: Design Engineering's six data files -> one course.json (ai1-course/1).

  python3 migrate-design-engineering.py <design-engineering checkout> > design-engineering.course.json

Kept as a worked example of moving an existing course onto the template. It
copies content only; where the old course never recorded something the
template requires (Predict questions, a meeting time budget, the term project,
the named AI host, course outcomes), it writes [NEEDS HUMAN INPUT] instead of
inventing it, so check-course.py shows exactly what is missing.
"""
import json
import re
import sys
from pathlib import Path

NEEDS = "[NEEDS HUMAN INPUT]"
src = Path(sys.argv[1]).resolve()


def load(name):
    return json.loads((src / name).read_text(encoding="utf-8"))


course = load("course.json")["studios"]
details = load("assignment-details.json")
labs = load("jung-lab-briefs.json")
decks = load("lab-deck-content.json")
design = load("design-theory.json")
bridges = load("lecture-application-content.json")
upstream = load("jung-upstream-plan.json")
proof = load("labs/workbench/upstream-evidence.json")
cite = proof["source"]["repository"] + "/blob/" + proof["source"]["commit"] + "/"

RECORD = ("Keep a short row with input or case, where it came from (provided fictional example, saved Jung AI "
          "result, or new observation), what actually ran, and your decision. Do not collect personal details.")
REPLAY = {4, 7, 9, 10, 11, 14}
PEER = {3, 5, 8, 9, 10, 11, 13}
PROBE = (" If a peer is available, write down their first response and whether you gave them a hint. "
         "Otherwise mark the human check **not run** or explicitly label a solo walkthrough.")
DEMO = {1: "labs/workbench/studio.html?week=01", 3: "labs/workbench/original-evidence.html?week=03",
        4: "labs/workbench/studio.html?week=04", 5: "labs/workbench/original-evidence.html?week=05"}

related = []
for line in (src / "related-skills.md").read_text(encoding="utf-8").splitlines():
    m = re.match(r"- \[([^\]]+)\]\(([^)]+)\): (.+)", line)
    if m:
        related.append({"name": m[1], "url": m[2], "summary": m[3]})


def first_heading(path):
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return path.stem


weeks = []
for w, d, b, k, dt, br, up in zip(course, details, labs, decks, design, bridges, upstream):
    n = w["number"]
    slug = (w["source"] or "00-start-here.md").removesuffix(".md")
    readings = [{"title": dt[0], "file": f"chapters/design-theory/{slug}.md", "strand": "Design theory"}]
    if w["source"]:
        readings.append({"title": first_heading(src / "chapters/source" / w["source"]),
                         "file": f"chapters/source/{w['source']}", "strand": "AI theory"})
    else:
        readings.append({"title": "Madison orientation", "file": f"chapters/{slug}.md", "sections": "Part B",
                         "strand": "AI theory"})
    demo = (f"[Open the optional browser demo](../{DEMO[n]}). " if n in DEMO else "")
    lab = {
        "title": b["title"], "summary": b["summary"], "predict": NEEDS, "exists": b["intro"],
        "starting_data": b["input"],
        "tools": (f"Use `Madison {w['command']}` to draft or critique. Keep a scratch note or whiteboard for the "
                  f"comparison and final decision. {demo}No paid API credits, prior files, or clone are required "
                  "for the in-page walkthrough."),
        "steps": b["steps"], "prompt": b["prompt"], "record": RECORD + (PROBE if n in PEER else ""),
        "pass": b["pass"], "fail": b["fail"], "worked_outcome": b["expected"],
        "sources": [{"title": "Original Jung AI artifact", "url": cite + up["source"]},
                    {"title": "Recorded evidence and scope of verification",
                     "file": f"labs/workbench/original-evidence.html?week={n:02}"},
                    {"title": "Instructor verification record", "file": "labs/workbench/UPSTREAM.md"}],
        "limits": up["limit"],
        "deck": {"headline": k["headline"], "cases": k["cases"], "steps": k["steps"], "outcomes": k["outcomes"]},
    }
    if n in REPLAY:
        lab["replay"] = f"python3 labs/workbench/run.py {n:02}"
    asg = {
        "title": w["assignment_title"], "purpose": d["purpose"], "bring": d["bring"], "scope": d["scope"],
        "routes": dict(zip(["creative", "creative-engineer", "engineering"], w["routes"])),
        "parts": [{"title": crit, "standard": req,
                   "checks": [{"text": t, "points": pts} for t, pts in zip(part["checks"], (8, 8, 4))],
                   "example": part["example"], "deliverable": part["deliverable"]}
                  for crit, req, part in zip(w["criteria"], w["requirements"], d["parts"])],
        "quality": {"standout": w["quality"], "anchors": d["quality"]},
        "pitfalls": d["pitfalls"], "starter": d["starter"], "next": d["next"],
    }
    if n == 14:
        asg["due"] = "Both final presentation groups use the same deadline; see Canvas and the syllabus."
    weeks.append({
        "n": n, "slug": slug, "title": w["title"], **({"kind": "practice"} if n == 0 else {}),
        "tldr": w["summary"],
        "theory": {"readings": readings},
        "lecture": {"title": dt[0], "point": w["focus"], "owner": "Nina Harris", "status": "external",
                    "permission": "pending",
                    "bridge": {"question": w["question"],
                               "lenses": [list(x) for x in zip(["The Creative Engineer", "Design Engineering", "Madison"], br)],
                               "apply": [["First move", w["work"][0]], ["Next move", w["work"][1]]]}},
        "lab": lab,
        "assignment": asg,
    })

out = {
    "schema": "ai1-course/1",
    "code": "INFO 7375",
    "title": "Design Engineering",
    "slug": "design-engineering",
    "banner": "Faculty review draft · Course adapted from *The Creative Engineer* and Branding & AI.",
    "description": NEEDS,
    "outcomes": [NEEDS],
    "book": {"title": "The Creative Engineer"},
    "lms": "Canvas",
    "instructors": [{"name": "Nina Harris", "role": "Design lecture", "segments": ["lecture"]},
                    {"name": "Nik Bear Brown", "role": "Madison AI lab", "segments": ["lab"]}],
    "running_case": {"name": "Jung AI",
                     "summary": "a local prototype for reviewing the apparent brand voice of a piece of writing.",
                     "repo": "https://github.com/nikbearbrown/jung-ai", "fixture": "fixtures/jung-ai/"},
    "framework": {"name": "Madison", "summary": "the AI toolkit we use to work on that project.",
                  "repo": "https://github.com/nikbearbrown/madison"},
    "host": {"name": NEEDS + " a supported assistant", "fallback": "work through the supplied example by hand"},
    "lab_defaults": {"minutes": 20, "driver": "instructor", "completion": ""},
    "routes": [{"key": "creative", "name": "Creative"}, {"key": "creative-engineer", "name": "Creative Engineer"},
               {"key": "engineering", "name": "Engineering"}],
    "grading": {
        "total": 100,
        "components": [
            {"key": "requirements", "name": "Requirements", "points": 80, "source": "parts",
             "description": "Four published parts worth 20 points each. Incomplete or uncheckable evidence cannot be replaced by polish."},
            {"key": "quality", "name": "Relative quality", "points": 20, "source": "quality",
             "description": "Compare work on the same assignment across routes, using its specific quality criterion."}],
        "bands": [[20, "Standout judgment or execution relative to comparable work; the refinement materially improves the result."],
                  [15, "Strong and professional; a clear rationale and purposeful refinement go beyond the checklist."],
                  [10, "Solid; design or technical choices are coherent and the evidence is useful."],
                  [5, "Meets basics, with limited differentiation or refinement."],
                  [0, "No reasonable basis to award quality points."]],
        "policy": ("Public publishing is optional. Students may submit privately via course-approved access. "
                   "Course-level weighting and late policy are not set by this draft."),
        "due_after_days": 7},
    "assignment_defaults": {"own_project": "your own project or an instructor-approved variant"},
    "project": {"title": NEEDS, "milestones": [{"week": 8, "name": "Midterm defense"},
                                              {"week": 13, "name": "Final reviews: Group 1"},
                                              {"week": 14, "name": "Final reviews: Group 2 and synthesis"}]},
    "deck": {"footer": "Northeastern University · College of Engineering · Design Engineering"},
    "related": related,
    "weeks": weeks,
}
json.dump(out, sys.stdout, indent=1, ensure_ascii=False)
sys.stdout.write("\n")

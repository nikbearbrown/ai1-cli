#!/usr/bin/env python3
"""course-inventory.py — take stock of a course that already exists, and draft its course.json.

Read-only on the course unless --draft is given, and --draft never overwrites.

  python3 scripts/course-inventory.py --root ../info-7375-prompt-engineering-for-generative-ai
  python3 scripts/course-inventory.py --root X --json inventory.json   # the stock-take as data
  python3 scripts/course-inventory.py --root X --draft course.json     # a draft for C0 (refuses to overwrite)

It finds chapters, lecture decks, lessons, labs, assignments, a syllabus and any
existing course.json, then proposes one week per lesson (or per numbered
chapter when there are no lessons). Every mapping it guesses is marked
[NEEDS HUMAN INPUT] or kept in an x_ key so the human confirms it at C0.
Nothing is inferred about intent: TL;DRs, the running case, the framework,
the host and the project stay blank for the human.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import course_lib as cl  # noqa: E402

NEEDS = cl.NEEDS
STOP = set("a an and the of to in on for with your you is are be from by as at or vs into how what why".split())


STUDENT_DIR = re.compile(r"(?i)(^individual[_-]|submissions?|^students?$|^team[_-]|^group[_-])")


def heading(path):
    try:
        for line in path.read_text(encoding="utf-8", errors="ignore").splitlines()[:40]:
            if line.startswith("# "):
                return re.sub(r"\s+", " ", line[2:]).strip()
    except OSError:
        pass
    return path.stem


def words(path):
    try:
        return len(re.findall(r"\w+", path.read_text(encoding="utf-8", errors="ignore")))
    except OSError:
        return 0


def number(name):
    m = re.match(r"^(\d{1,2})(?!\d)", name) or re.search(r"\b(?:chapter|ch|week|lesson|lab|assignment)[\s_\-]*(\d{1,2})(?!\d)", name, re.I)
    return int(m.group(1)) if m else None


def tokens(text):
    return {t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in STOP and not t.isdigit() and len(t) > 2}


def similarity(deck, week):
    """Share of the deck title's words that appear in the week's title or readings."""
    ta, tb = tokens(deck), tokens(week)
    return len(ta & tb) / len(ta) if ta and tb else 0.0


def slugify(text, n):
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    s = re.sub(r"^(chapter|lesson|week|lab)-?\d*-?", "", s)
    s = re.sub(r"^\d+-", "", s)
    s = "-".join(s.split("-")[:6]) or "week"
    return f"{n:02}-{s}"


def rel(root, p):
    return p.relative_to(root).as_posix()


def inventory(root):
    root = Path(root).resolve()
    inv = {"root": str(root), "chapters": [], "decks": [], "lessons": [], "labs": [], "assignments": [],
           "syllabus": None, "course_json": None, "planning": [], "design_md": (root / "brutalist/DESIGN.md").exists(),
           "notes": []}
    ch = root / "chapters"
    if ch.exists():
        for p in sorted(ch.glob("*.md")):
            if p.name.lower() == "readme.md":
                continue
            if p.name.startswith(("_", ".")) or re.search(r"before-\d{4}|report|crosswalk|factcheck", p.name, re.I):
                inv["notes"].append(f"chapters/: working file, not a chapter: {p.name}")
                continue
            inv["chapters"].append({"file": rel(root, p), "n": number(p.name), "title": heading(p), "words": words(p)})
    for d in ("decks", "lectures", "slides"):
        base = root / d
        if base.exists():
            for p in sorted(list(base.glob("*.html")) + list(base.glob("*/index.html"))):
                name = p.parent.name if p.name == "index.html" else p.stem
                if re.search(r"before-\d{4}|backup|old|copy", name, re.I):
                    inv["notes"].append(f"deck looks like an old copy, skipped: {rel(root, p)}")
                    continue
                inv["decks"].append({"file": rel(root, p), "n": number(name), "title": re.sub(r"^\d+\s*[·_\-]?\s*", "", name)})
    ls = root / "lessons"
    if ls.exists():
        for d in sorted(x for x in ls.iterdir() if x.is_dir() and number(x.name) is not None):
            readme = d / "README.md"
            doc = next((x for x in (readme, d / "docs" / "en.md", d / "index.md") if x.exists() and heading(x)), None)
            title = heading(doc) if doc else re.sub(r"^\d+[-_]", "", d.name).replace("-", " ").capitalize()
            title = re.sub(r"^Lesson\s+\d+\s*[—:.-]+\s*", "", title)
            inv["lessons"].append({"file": rel(root, readme if readme.exists() else d), "n": number(d.name), "title": title})
    lb = root / "labs"
    if lb.exists():
        for p in sorted(lb.glob("*.md")):
            if p.name.lower() != "readme.md":
                inv["labs"].append({"file": rel(root, p), "n": number(p.name), "title": heading(p)})
    skipped_student = set()
    for d in ("assignments", "Assignments"):
        base = root / d
        if base.exists():
            for p in sorted(base.rglob("*.md")):
                if p.name.lower() == "readme.md" or any(part.startswith(".") for part in p.parts):
                    continue
                depth = len(p.relative_to(base).parts)
                if depth > 2:
                    continue  # deeper folders are usually student work or runs
                if depth == 2 and STUDENT_DIR.search(p.parent.name):
                    skipped_student.add(p.parent.name)
                    continue  # never read or record student work
                inv["assignments"].append({"file": rel(root, p), "n": number(p.stem) or number(p.parent.name), "title": heading(p)})
    if skipped_student:
        inv["notes"].append(f"skipped {len(skipped_student)} assignment folder(s) that look like student work (not read, not listed)")
    for name in ("SYLLABUS.md", "syllabus.md", "Syllabus/README.md"):
        if (root / name).exists():
            inv["syllabus"] = name
            break
    if not inv["syllabus"]:
        docs = sorted(p.name for p in root.glob("*") if p.suffix.lower() in (".docx", ".pdf") and re.search(r"syllab|\d{4}", p.name, re.I))
        if docs:
            inv["notes"].append(f"no Markdown syllabus; possible syllabus documents (not read): {docs[:3]}")
    inv["planned"] = []
    if not inv["chapters"]:
        for name in ("chapters-spec.md", "outline.md", "book.md"):
            f = root / name
            if f.exists():
                for line in f.read_text(encoding="utf-8", errors="ignore").splitlines():
                    m = re.match(r"^#{2,3}\s+(?:Chapter\s+)?(\d{1,2})[.:)]?\s+(.+)$", line)
                    if m:
                        inv["planned"].append({"n": int(m[1]), "title": m[2].strip(), "file": name})
                if inv["planned"]:
                    inv["notes"].append(f"no chapters written; {len(inv['planned'])} planned chapters read from {name}")
                    break
    cj = root / "course.json"
    if cj.exists():
        try:
            data = json.loads(cj.read_text(encoding="utf-8"))
            inv["course_json"] = {"schema": data.get("schema") if isinstance(data, dict) else None,
                                  "keys": sorted(data)[:30] if isinstance(data, dict) else f"{type(data).__name__}"}
        except json.JSONDecodeError as err:
            inv["notes"].append(f"course.json is not valid JSON: {err}")
    for name in ("book.md", "vision.md", "architecture.md", "chapters-spec.md", "outline.md", "STATUS.md", "docs/reading-map.md"):
        if (root / name).exists():
            inv["planning"].append(name)
    dup = {}
    for c in inv["chapters"]:
        if c["n"] is not None:
            dup.setdefault(c["n"], []).append(c["file"])
    for n, files in sorted(dup.items()):
        if len(files) > 1:
            inv["notes"].append(f"chapter {n} has {len(files)} files: {files}")
    return inv


def legacy(root):
    """The Fall 2026 NEU course.json (lessons with readings, assignments with lesson lists, points)."""
    p = Path(root) / "course.json"
    if not p.exists():
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) and data.get("schema") != cl.SCHEMA_ID else {}


def draft(inv):
    root = Path(inv["root"])
    old = legacy(root)
    by_n = lambda items: {x["n"]: x for x in items if x["n"] is not None}
    lessons, chapters = by_n(inv["lessons"]), {}
    for c in inv["chapters"]:
        if c["n"] is not None:
            chapters.setdefault(c["n"], []).append(c)
    old_lessons = {x.get("lesson"): x for x in old.get("lessons", []) if isinstance(x, dict)}
    old_weeks = {x.get("week"): x for x in old.get("weeks", []) if isinstance(x, dict)} if isinstance(old.get("weeks"), list) else {}
    planned = {x["n"]: x for x in inv.get("planned", [])}
    numbers = sorted(lessons) or sorted(chapters) or sorted(old_weeks) or sorted(planned)
    weeks = []
    for n in numbers:
        les = lessons.get(n)
        chs = chapters.get(n, [])
        ow, pl = old_weeks.get(n), planned.get(n)
        title = ((les or {}).get("title") or (chs[0]["title"] if chs else None) or (ow or {}).get("title")
                 or (pl or {}).get("title") or f"Week {n}")
        title = re.sub(r"^(?:Chapter|Lesson|Week)\s+\d+\s*[:.·—-]\s*", "", title)
        readings = []
        ol = old_lessons.get(n)
        if ol and ol.get("reading"):
            readings.append({"title": heading(root / ol["reading"]) if (root / ol["reading"]).exists() else ol["reading"],
                             "file": ol["reading"], **({"sections": ol["selection"]} if ol.get("selection") else {})})
        else:
            readings += [{"title": c["title"], "file": c["file"], "words": c["words"]} for c in chs]
        if not readings and pl:
            readings.append({"title": pl["title"], "x_planned_in": pl["file"], "file": NEEDS + " chapter not written yet"})
        week = {"n": n, "slug": slugify(title, n), "title": title, "tldr": NEEDS,
                "theory": {"readings": readings, "outcomes": [NEEDS]},
                "lecture": {"status": "pending", "point": NEEDS},
                "lab": {"title": NEEDS}, "assignment": {"title": NEEDS}}
        if not readings:
            week["theory"]["readings"] = [{"title": NEEDS}]
        if les:
            week["lab"]["x_source"] = les["file"]
            week["lab"]["title"] = NEEDS + " from " + les["title"]
        if ow:
            week["x_legacy"] = {k: v for k, v in ow.items() if k != "week"}
            if ow.get("path") and "x_source" not in week["lab"]:
                week["lab"]["x_source"] = ow["path"]
        weeks.append(week)
    # decks: each deck goes to the week whose title and readings share most of its words
    # (a matching number helps but never decides alone); the best one becomes lecture.source,
    # any others are kept in lecture.x_more_sources; the rest are left for the human.
    unplaced, placed = [], {}
    for d in inv["decks"]:
        best, score = None, 0.0
        for w in weeks:
            text = w["title"] + " " + " ".join(r["title"] for r in w["theory"]["readings"])
            sc = similarity(d["title"], text) + (0.3 if d["n"] is not None and d["n"] == w["n"] else 0.0)
            if sc > score:
                best, score = w, sc
        if best is not None and score >= 0.5:
            placed.setdefault(best["n"], []).append((score, d["file"]))
        else:
            unplaced.append(d["file"])
    for w in weeks:
        found = sorted(placed.get(w["n"], []), key=lambda x: -x[0])
        if found:
            w["lecture"]["source"] = found[0][1]
            if len(found) > 1:
                w["lecture"]["x_more_sources"] = [f for _, f in found[1:]]
    # assignments: an old assignment list names its lessons; otherwise match by number
    old_asg = [x for x in old.get("assignments", []) if isinstance(x, dict)]
    by_week = {w["n"]: w for w in weeks}
    if old_asg:
        for x in old_asg:
            last = max(x.get("lessons") or [0])
            if last in by_week:
                by_week[last]["assignment"] = {"title": NEEDS + " from " + x.get("title", ""), "x_source": x.get("path", "")}
    else:
        for a in inv["assignments"]:
            if a["n"] in by_week and "x_source" not in by_week[a["n"]]["assignment"]:
                by_week[a["n"]]["assignment"]["x_source"] = a["file"]
    pts = old.get("points") or {}
    grading = {"total": 100, "components": [
        {"key": "requirements", "name": "Requirements", "points": 80, "source": "parts"},
        {"key": "quality", "name": "Relative quality", "points": 20, "source": "quality"}],
        "bands": [[20, "Standout relative to comparable work."], [15, "Strong; purposeful beyond the checklist."],
                  [10, "Solid and coherent."], [5, "Meets basics."], [0, "No reasonable basis to award quality points."]],
        "due_after_days": 7}
    if pts:
        names = {"implementation": ("Implementation", "parts"), "frictional": ("Frictional: honest effort and learning", "fixed"),
                 "github": ("Proper GitHub version posting", "fixed"), "relative_quartile": ("Relative quartile", "quality")}
        grading["components"] = [{"key": k, "name": names.get(k, (k, "fixed"))[0], "points": v,
                                  "source": names.get(k, (k, "fixed"))[1]} for k, v in pts.items()]
        grading["total"] = sum(pts.values())
        top = next((v for k, v in pts.items() if names.get(k, ("", ""))[1] == "quality"), 20)
        grading["bands"] = [[top, NEEDS], [round(top * .75), NEEDS], [round(top * .5), NEEDS], [round(top * .25), NEEDS], [0, NEEDS]]
        if old.get("assignment_interval_days"):
            grading["due_after_days"] = old["assignment_interval_days"]
    course = {
        "schema": cl.SCHEMA_ID,
        "code": old.get("course") or NEEDS,
        "title": old.get("title") or (heading(root / "README.md") if (root / "README.md").exists() else NEEDS),
        "description": NEEDS,
        "lms": NEEDS + " e.g. Canvas",
        "outcomes": [NEEDS],
        "instructors": [{"name": NEEDS, "segments": ["lecture", "lab"]}],
        "meeting": {"minutes": 150, "segments": [{"key": "lecture", "name": "Lecture", "minutes": 75},
                                                 {"key": "lab", "name": "Lab", "minutes": 75}],
                    "note": NEEDS + " confirm the meeting length and split"},
        "running_case": {"name": NEEDS, "summary": NEEDS},
        "framework": {"name": NEEDS},
        "host": {"name": NEEDS, "fallback": NEEDS},
        "lab_defaults": {"minutes": 45, "driver": "instructor", "completion": NEEDS},
        "grading": grading,
        "assignment_defaults": {"own_project": "your own project or an instructor-approved variant"},
        "project": {"title": NEEDS},
        "weeks": weeks,
        "x_inventory": {"unplaced_decks": unplaced, "notes": inv["notes"],
                        "pedagogy": old.get("pedagogy"), "syllabus": inv["syllabus"]},
    }
    return course


def summary(inv, course=None):
    L = [f"Course at {inv['root']}", ""]
    for key in ("chapters", "decks", "lessons", "labs", "assignments"):
        items = inv[key]
        numbered = sum(1 for x in items if x["n"] is not None)
        L.append(f"  {key:<12} {len(items):>3} found, {numbered} numbered")
    L.append(f"  syllabus     {inv['syllabus'] or 'none'}")
    cj = inv["course_json"]
    L.append(f"  course.json  " + ("none" if not cj else ("already ai1-course/1" if cj["schema"] == cl.SCHEMA_ID else f"older format, keys {cj['keys']}")))
    L.append(f"  planning     {', '.join(inv['planning']) or 'none'}")
    L.append(f"  DESIGN.md    {'yes' if inv['design_md'] else 'no (decks use ai1-cli defaults)'}")
    if course:
        L += ["", f"Proposed weeks: {len(course['weeks'])}"]
        for w in course["weeks"]:
            src = w["lecture"].get("source", "no deck matched")
            more = len(w["lecture"].get("x_more_sources", []))
            lab = "lab src" if w["lab"].get("x_source") else "no lab src"
            asg = "asg src" if w["assignment"].get("x_source") else "no asg src"
            L.append(f"  {w['slug'][:38]:<39} {lab:<10} {asg:<10} deck {src[:42]}{f' +{more}' if more else ''}")
        un = course["x_inventory"]["unplaced_decks"]
        if un:
            L.append(f"  {len(un)} deck(s) not matched to a week: {un[:4]}{' …' if len(un) > 4 else ''}")
    if inv["notes"]:
        L += ["", "Notes:"] + [f"  - {n}" for n in inv["notes"][:12]]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", default=".")
    ap.add_argument("--json", metavar="FILE", help="write the inventory as JSON")
    ap.add_argument("--draft", metavar="FILE", help="write a draft course.json (refuses to overwrite)")
    args = ap.parse_args()
    inv = inventory(args.root)
    course = draft(inv)
    print(summary(inv, course))
    if args.json:
        Path(args.json).write_text(json.dumps(inv, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"\nInventory written to {args.json}")
    if args.draft:
        out = Path(args.draft)
        if out.exists():
            print(f"\n{out} exists; not overwritten. Write the draft somewhere else and merge by hand.")
            return 1
        out.write_text(json.dumps(course, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"\nDraft written to {out}. Every guess is marked {NEEDS}; confirm the week map at C0.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

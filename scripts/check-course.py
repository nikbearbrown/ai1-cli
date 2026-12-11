#!/usr/bin/env python3
"""check-course.py — is this course ready, gate by gate?

Run from the course repo root (or pass --root):

  python3 scripts/check-course.py                  # status grid; exit 2 only on structural errors
  python3 scripts/check-course.py --gate C3        # every requirement through C3; exit 1 on any gap
  python3 scripts/check-course.py --gate C3 --week 4   # one week at a time
  python3 scripts/check-course.py --json           # the same report as JSON, for agents

Gates (signed by a human in STATUS.md; this script never signs anything):
  C0  Course Blueprint   every week named, running case / framework / grading / project chosen
  C1  Theory map         every week's readings point at real files; outcomes per week
  C2  Lectures           an authored deck per week, or an external lecturer with permission noted
  C3  Labs               complete run sheet + deck fields; the instructor's dry run recorded (HUMAN ONLY)
  C4  Assignments        complete parts; points add up to the grading scheme; anchors per band
  C5  Term pack          dated term file, policies, project page, no drafts left, pages up to date
"""
import argparse
import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import course_lib as cl  # noqa: E402

GATES = ["C0", "C1", "C2", "C3", "C4", "C5"]
PARTS = {"C1": "Theory", "C2": "Lecture", "C3": "Lab", "C4": "Assignment"}
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def words(path):
    try:
        return len(re.findall(r"\w+", Path(path).read_text(encoding="utf-8", errors="ignore")))
    except OSError:
        return 0


class Checker:
    def __init__(self, root, course, course_file=None):
        self.course_file = course_file
        self.root = Path(root)
        self.c = course
        self.fw = course.get("framework", {}).get("name")
        self.gaps = {g: [] for g in GATES}       # (week n or None, text, human_only)
        self.warnings = []

    def need(self, gate, week, ok, text, human=False):
        if not ok:
            self.gaps[gate].append((week, text, human))

    def course_signed(self):
        """True when course.json has a signed sidecar whose sha256 still matches."""
        cj = Path(self.course_file) if self.course_file else self.root / "course.json"
        side = cj.with_name(cj.name + ".verified.json")
        try:
            meta = json.loads(side.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return False
        import hashlib
        return bool(meta.get("verified")) and meta.get("sha256") == hashlib.sha256(cj.read_bytes()).hexdigest()

    def exists(self, rel):
        return bool(rel) and (self.root / rel.split("#")[0]).exists()

    # ------------------------------------------------------------ course level
    def course_level(self):
        c, f = self.c, cl.filled
        need = self.need
        need("C0", None, f(c.get("instructors")), "instructors: name who leads the lecture and the lab")
        need("C0", None, f(c.get("running_case", {}).get("name")), "running_case.name: the one project every lab works on")
        need("C0", None, f(self.fw), "framework.name: the toolkit labs operate (or 'none')")
        need("C0", None, f(c.get("host", {}).get("name")), "host.name: where the AI runs in labs")
        need("C0", None, f(c.get("host", {}).get("fallback")), "host.fallback: the by-hand route when the host is unavailable")
        need("C0", None, f(c.get("project", {}).get("title")), "project.title: the term project")
        m = c.get("meeting", {})
        need("C0", None, f(m.get("minutes")) and f(m.get("segments")), "meeting: minutes and segments")
        need("C0", None, cl.NEEDS not in m.get("note", ""), "meeting: the minutes are a placeholder until meeting.note is confirmed")
        if m.get("minutes") and m.get("segments"):
            total = sum(s["minutes"] for s in m["segments"])
            need("C0", None, total == m["minutes"], f"meeting: segments add up to {total} minutes, meeting is {m['minutes']}")
            keys = {s["key"] for s in m["segments"]}
            need("C0", None, {"lecture", "lab"} <= keys, "meeting.segments: needs a 'lecture' and a 'lab' segment")
        g = c.get("grading", {})
        comps = g.get("components", [])
        need("C0", None, f(g.get("total")) and f(comps), "grading: total and components")
        if comps and g.get("total"):
            s = sum(x["points"] for x in comps)
            need("C0", None, s == g["total"], f"grading: components add up to {s}, total is {g['total']}")
            need("C0", None, sum(1 for x in comps if x["source"] == "parts") == 1, "grading: exactly one component with source 'parts'")
            q = [x for x in comps if x["source"] == "quality"]
            if q:
                bands = g.get("bands", [])
                need("C0", None, bool(bands), "grading.bands: the relative-quality bands")
                if bands:
                    need("C0", None, cl.band(bands[0])[1] == q[0]["points"] and cl.band(bands[-1])[0] == 0,
                         f"grading.bands: should run from {q[0]['points']} down to 0")
        need("C1", None, f(c.get("outcomes")), "outcomes: course outcomes")
        rc = c.get("running_case", {})
        need("C3", None, self.exists(rc.get("fixture")) or f(rc.get("repo")),
             "running_case: a fixture folder in this repo (running_case.fixture) or a repo link")
        need("C4", None, f(c.get("assignment_defaults", {}).get("own_project")),
             "assignment_defaults.own_project: what students apply each lab's method to")
        need("C5", None, f(c.get("description")), "description: the catalog description")
        need("C5", None, self.exists("syllabus-policies.md"), "syllabus-policies.md: attendance, AI use, late work, accommodations, integrity")
        for want, have in cl.case_clashes(self.root):
            need("C5", None, False, f"{have}/ differs from the generated {want}/ only by letter case; macOS and Windows treat them as "
                 f"one folder, so the build refuses to run until the old folder is renamed or moved", human=True)
        pol = self.root / "syllabus-policies.md"
        if pol.exists():
            need("C5", None, cl.NEEDS not in pol.read_text(encoding="utf-8"),
                 f"syllabus-policies.md: a section still says {cl.NEEDS}; the instructor writes the policies", human=True)
        need("C5", None, self.exists(c.get("project", {}).get("page", "project.md")), "project.md: the term project page")
        need("C5", None, f(c.get("deck", {}).get("footer")), "deck.footer: the line on every slide (check institutional-mark rules)")
        drafts = cl.needs_paths(c)
        need("C5", None, not drafts, f"{len(drafts)} field(s) still say {cl.NEEDS}, e.g. {drafts[:3]}")
        terms = sorted((self.root / "terms").glob("*/term.json")) if (self.root / "terms").exists() else []
        need("C5", None, bool(terms), "terms/<term>/term.json: the dated schedule")
        need("C5", None, self.course_signed(), "course.json is not signed, or changed since it was signed "
             "(python scripts/verify.py sign course.json)", human=True)
        for t in terms:
            self.term(t)

    def term(self, path):
        rel = path.relative_to(self.root).as_posix()
        td = cl.load_json(path)
        errs = cl.validate(td, cl.load_json(cl.find_asset(self.root, "conductor/course/term.schema.json")))
        for err in errs:
            self.need("C5", None, False, f"{rel}: {err}")
        if errs:
            return
        weeks = {w["n"] for w in self.c["weeks"]}
        days = cl.meeting_days(td)
        bad = [x for x in days if x not in WEEKDAYS]
        self.need("C5", None, bool(days) and not bad, f"{rel}: meeting_day must be weekday names, got {td.get('meeting_day')}")
        said = " or ".join(x + "s" for x in days)
        segs = {s["key"] for s in self.c.get("meeting", {}).get("segments", [])}
        seen, seen_seg = [], []
        for s in td["sessions"]:
            d = dt.date.fromisoformat(s["date"])
            self.need("C5", None, WEEKDAYS[d.weekday()] in days,
                      f"{rel}: {s['date']} is a {WEEKDAYS[d.weekday()]}, class meets on {said}")
            self.need("C5", None, s["week"] in weeks, f"{rel}: session {s['date']} teaches week {s['week']}, which is not in course.json")
            if s.get("segment"):
                self.need("C5", None, s["segment"] in segs, f"{rel}: session {s['date']} segment '{s['segment']}' is not a meeting segment {sorted(segs)}")
            seen.append(s["week"])
            seen_seg.append((s["week"], s.get("segment")))
        for x in td.get("no_class", []):
            d = dt.date.fromisoformat(x["date"])
            if WEEKDAYS[d.weekday()] not in days:
                self.warnings.append(f"{rel}: no-class date {x['date']} is not a {said[:-1] if len(days) == 1 else 'meeting day'}")
        dup = sorted({n for n, g in seen_seg if seen_seg.count((n, g)) > 1})
        if dup:
            self.warnings.append(f"{rel}: weeks taught twice: {dup}")
        missing = sorted(weeks - set(seen))
        if missing:
            self.warnings.append(f"{rel}: weeks never scheduled: {missing}")
        if td.get("last_class_day"):
            end = dt.date.fromisoformat(td["last_class_day"])
            after = self.c.get("grading", {}).get("due_after_days", 7)
            byn = {w["n"]: w for w in self.c["weeks"]}
            for s in td["sessions"]:
                w = byn.get(s["week"])
                if w and cl.is_graded(w) and s.get("segment") != "lecture":
                    due = dt.date.fromisoformat(s["date"]) + dt.timedelta(days=after)
                    if due > end:
                        self.warnings.append(f"{rel}: week {s['week']}'s computed due date {due} falls after the last day of classes {end}")

    # ------------------------------------------------------------ week level
    def week(self, w, last):
        n, f, need = w["n"], cl.filled, self.need
        th, lec, lab, a = (w.get(k, {}) for k in ("theory", "lecture", "lab", "assignment"))
        p = cl.week_paths(w)
        # C0 — named
        need("C0", n, f(w.get("tldr")), "tldr")
        need("C0", n, f(lab.get("title")), "lab.title")
        need("C0", n, f(a.get("title")), "assignment.title")
        # C1 — theory
        rs = th.get("readings", [])
        need("C1", n, bool(rs), "theory.readings: at least one reading")
        strands = {}
        for i, r in enumerate(rs):
            if r.get("file"):
                need("C1", n, self.exists(r["file"]), f"theory.readings[{i}].file not found: {r['file']}")
                count = r.get("words") or (words(self.root / r["file"]) if self.exists(r["file"]) else 0)
                strands[r.get("strand", "")] = strands.get(r.get("strand", ""), 0) + count
            else:
                need("C1", n, f(r.get("url")), f"theory.readings[{i}]: needs a file or a url")
        need("C1", n, f(th.get("outcomes")), "theory.outcomes")
        if f(th.get("outcomes")) and not 3 <= len(th["outcomes"]) <= 5:
            k = len(th["outcomes"])
            self.warnings.append(f"week {n}: {k} outcome{'s' if k != 1 else ''}; 3 to 5 is the target")
        for o in th.get("outcomes") or []:
            first = o.strip().split(" ", 1)[0].lower().strip(",.:")
            if first in ("understand", "know", "learn", "appreciate", "grasp", "be", "become", "gain", "explore"):
                self.warnings.append(f"week {n}: outcome starts with '{first}', which cannot be checked: {o[:60]}")
        sized = {k: v for k, v in strands.items() if v}
        if len(sized) > 1 and max(sized.values()) > 3 * min(sized.values()):
            self.warnings.append(f"week {n}: reading strands are unbalanced: " +
                                 ", ".join(f"{k or 'unlabelled'} {v:,} words" for k, v in sized.items()))
        # C2 — lecture
        status = lec.get("status", "pending")
        need("C2", n, f(lec.get("point")), "lecture.point: the one claim the lecture makes")
        deck = cl.lecture_deck(self.root, w)
        authored = self.exists(deck) and not cl.is_generated(self.root / deck)
        if status == "external":
            need("C2", n, f(lec.get("owner")), "lecture.owner: who teaches it")
            need("C2", n, f(lec.get("permission")), "lecture.permission: record credit and permission for their material")
            need("C5", n, f(lec.get("permission")) and "pending" not in lec.get("permission", "").lower(),
                 "lecture.permission is still pending")
        else:
            need("C2", n, status in ("draft", "signed") and authored,
                 f"lecture: no authored deck at {p['lecture']}" + (f" (accept {lec['source']} by setting lecture.status to draft?)" if lec.get("source") else ""))
            need("C5", n, status == "signed", "lecture.status is not signed")
            if authored and status == "pending":
                self.warnings.append(f"week {n}: an authored deck exists but lecture.status is 'pending'")
        if lec.get("source") and not self.exists(lec["source"]):
            self.warnings.append(f"week {n}: lecture.source not found: {lec['source']}")
        # C3 — lab
        for key in ("summary", "predict", "exists", "starting_data", "record", "pass", "fail", "worked_outcome", "limits"):
            need("C3", n, f(lab.get(key)), f"lab.{key}")
        need("C3", n, len([s for s in lab.get("steps", []) if f(s)]) >= 2, "lab.steps: at least two steps")
        if self.fw and self.fw != "none":
            need("C3", n, f(lab.get("prompt")), f"lab.prompt: the copyable {self.fw} prompt with the starting data in it")
        for key in ("host", "fallback", "minutes"):
            need("C3", n, f(cl.lab_setting(self.c, lab, key)), f"lab.{key} (or the course default)")
        d = lab.get("deck", {})
        need("C3", n, f(d.get("headline")) and f(d.get("cases")) and f(d.get("steps")) and f(d.get("outcomes")),
             "lab.deck: headline, cases, steps and outcomes (short slide text)")
        seg = next((s for s in self.c.get("meeting", {}).get("segments", []) if s["key"] == "lab"), None)
        minutes = cl.lab_setting(self.c, lab, "minutes")
        if seg and minutes:
            need("C3", n, minutes <= seg["minutes"], f"lab runs {minutes} minutes but the lab segment is {seg['minutes']}")
        dr = lab.get("dry_run", {})
        need("C3", n, all(f(dr.get(k)) for k in ("by", "date", "host", "result")),
             "lab.dry_run: the instructor has not recorded running this lab once on the named host", human=True)
        # C4 — assignment
        graded = cl.is_graded(w)
        cov = a.get("covers")
        if cov:
            ns = {x["n"] for x in self.c["weeks"]}
            need("C0", n, w["n"] in cov and set(cov) <= ns, f"assignment.covers {cov}: must include week {w['n']} and only weeks that exist")
            others = [x["n"] for x in self.c["weeks"] if x is not w and cl.is_graded(x)
                      and set(cov) & set(x.get("assignment", {}).get("covers") or [x["n"]])]
            if others:
                self.warnings.append(f"week {n}: assignment covers weeks also covered by week(s) {others}")
        for key in ("purpose", "scope", "starter"):
            need("C4", n, f(a.get(key)), f"assignment.{key}")
        need("C4", n, f(a.get("bring")), "assignment.bring")
        need("C4", n, f(a.get("pitfalls")), "assignment.pitfalls")
        if not last:
            need("C4", n, f(a.get("next")), "assignment.next: where this goes next week")
        parts = a.get("parts", [])
        need("C4", n, bool(parts), "assignment.parts")
        for i, part in enumerate(parts, 1):
            need("C4", n, bool(part.get("checks")), f"assignment part {i}: checks")
            need("C4", n, f(part.get("deliverable")), f"assignment part {i}: deliverable")
        if graded and parts:
            want = cl.component_points(self.c, "parts")
            got = sum(ch["points"] for part in parts for ch in part.get("checks", []))
            need("C4", n, got == want, f"assignment: checks add up to {got}, the 'parts' component is {want}")
            if cl.component_points(self.c, "quality"):
                bands = self.c.get("grading", {}).get("bands", [])
                anchors = a.get("quality", {}).get("anchors", [])
                need("C4", n, f(a.get("quality", {}).get("standout")), "assignment.quality.standout")
                want_a = len(cl.anchored_bands(bands))
                need("C4", n, len(anchors) == want_a,
                     f"assignment.quality.anchors: {len(anchors)} given, the course has {want_a} band(s) that earn points")
        routes = [r["key"] for r in self.c.get("routes", [])]
        if routes:
            got = set((a.get("routes") or {}).keys())
            need("C4", n, set(routes) <= got, f"assignment.routes: missing {sorted(set(routes) - got)}")

    # ------------------------------------------------------------ outputs
    def outputs_current(self):
        build = Path(__file__).resolve().parent / "build-course.py"
        cmd = [sys.executable, str(build), "--root", str(self.root), "--check"]
        if self.course_file:
            cmd += ["--course", str(self.course_file)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        self.need("C5", None, r.returncode == 0,
                  "generated pages are stale or have broken links; run build-course.py (" +
                  "; ".join(x.strip() for x in r.stdout.splitlines()[1:4]) + ")")

    def run(self, only_week=None):
        self.course_level()
        weeks = self.c["weeks"]
        for i, w in enumerate(weeks):
            if only_week is None or w["n"] == only_week:
                self.week(w, i == len(weeks) - 1)
        if only_week is None:
            self.outputs_current()


def part_status(chk, n):
    out = {}
    for gate, part in PARTS.items():
        gaps = [g for g in chk.gaps[gate] if g[0] == n]
        if not gaps:
            out[part] = "ready"
        elif all(h for _, _, h in gaps):
            out[part] = "awaits human"
        else:
            out[part] = f"{len(gaps)} gap{'s' if len(gaps) != 1 else ''}"
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", default=".")
    ap.add_argument("--course", metavar="FILE", help="use this course.json instead of <root>/course.json (drafts)")
    ap.add_argument("--gate", choices=GATES, help="require everything through this gate")
    ap.add_argument("--week", type=int, help="only this week number")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    root = Path(args.root).resolve()
    course = cl.load_course(root, args.course)
    errs = cl.structure_errors(course, cl.load_schema(root))
    if errs:
        print("course.json has structural errors:", *errs, sep="\n  ")
        return 2
    chk = Checker(root, course, Path(args.course).resolve() if args.course else None)
    chk.run(args.week)
    weeks = [w for w in course["weeks"] if args.week is None or w["n"] == args.week]
    upto = GATES[: GATES.index(args.gate) + 1] if args.gate else GATES
    report = {
        "course": f"{course['code']} · {course['title']}",
        "weeks": [{"n": w["n"], "slug": w["slug"], **part_status(chk, w["n"])} for w in weeks],
        "gates": {g: [{"week": wk, "gap": t, "human_only": h} for wk, t, h in chk.gaps[g]] for g in GATES},
        "warnings": chk.warnings,
        "drafts": len(cl.needs_paths(course)),
    }
    failing = [g for g in upto if report["gates"][g]]
    if args.json:
        print(json.dumps(report, indent=1, ensure_ascii=False))
    else:
        print(report["course"] + (f" · week {args.week}" if args.week is not None else ""))
        print()
        print(f"{'Week':<34} {'Theory':<14} {'Lecture':<14} {'Lab':<14} {'Assignment':<14}")
        for row in report["weeks"]:
            print(f"{row['slug'][:33]:<34} {row['Theory']:<14} {row['Lecture']:<14} {row['Lab']:<14} {row['Assignment']:<14}")
        print()
        for g in GATES:
            gaps = report["gates"][g]
            mark = "pass" if not gaps else f"{len(gaps)} gap(s)"
            print(f"{g}: {mark}")
            if g in upto and gaps and args.gate:
                for item in gaps[:40]:
                    who = "course" if item["week"] is None else f"week {item['week']}"
                    print(f"   - {who}: {item['gap']}" + ("  [human only]" if item["human_only"] else ""))
                if len(gaps) > 40:
                    print(f"   … {len(gaps) - 40} more")
        if chk.warnings:
            print()
            print("Warnings:")
            for wmsg in chk.warnings:
                print("   - " + wmsg)
        print()
        if args.gate:
            print(f"Through {args.gate}: " + ("ready for the human to sign." if not failing
                                               else f"not ready ({', '.join(failing)} have gaps)."))
        else:
            print("Run with --gate C0 … C5 to list the gaps for a gate. Gates are signed by a human in STATUS.md.")
    return 1 if (args.gate and failing) else 0


if __name__ == "__main__":
    sys.exit(main())

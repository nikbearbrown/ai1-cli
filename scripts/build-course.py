#!/usr/bin/env python3
"""build-course.py — generate a course's pages from course.json.

Run from the course repo root (or pass --root):

  python3 scripts/build-course.py            # write every generated page
  python3 scripts/build-course.py --check    # change nothing; exit 1 if any page is stale
  python3 scripts/build-course.py --adopt 'labs/*.md'   # allow overwriting files that
                                             # predate the marker (one-time migration)

Generates, for every week NN-slug in course.json:
  weeks/NN-slug.md               the week page: Theory, Lecture, Lab, Assignment
  lectures/week-NN-slug.html     a slot page ONLY while no authored deck exists there
  lecture-appendices/week-NN-slug.html   when the week has a lecture bridge
  labs/NN-slug.md                the lab run sheet
  lab-decks/week-NN-slug.html    the lab process deck
  assignments/NN-slug.md         the assignment
plus weeks/README.md (course map), lectures/, labs/, lab-decks/ and
assignments/ indexes, the grading guide (assignments/README.md, or outputs.grading), syllabus.md,
and for every terms/<term>/term.json a dated schedule and lab handouts.

Every generated file carries a marker line. A file without the marker is
authored (a lecture deck, a hand-written README) and is never overwritten.
Generated pages are rebuildable outputs; their sign-off is course.json's
sidecar (python scripts/verify.py sign course.json).
"""
import argparse
import datetime as dt
import fnmatch
import hashlib
import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import course_lib as cl  # noqa: E402

e = html.escape
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def cell(text):
    return (text or "").replace("|", "\\|").replace("\n", " ")


class Course:
    def __init__(self, root, data):
        self.root = Path(root)
        self.c = data
        self.weeks = data["weeks"]
        self.files = {}
        self.css = cl.themed_css(cl.find_asset(root, "conductor/course/assets/deck.css").read_text(encoding="utf-8"), root)
        self.js = cl.find_asset(root, "conductor/course/assets/deck.js").read_text(encoding="utf-8")
        self.footer = data.get("deck", {}).get("footer") or f"{data['code']} · {data['title']}"
        self.rc = data.get("running_case", {})
        self.fw = data.get("framework", {})
        self.lab_lead = cl.lead_for(data, "lab") or "Instructor"
        self.lecture_lead = cl.lead_for(data, "lecture")
        syl = data.get("outputs", {}).get("syllabus", True)
        # true -> syllabus.md; a string -> that path (e.g. a course that keeps its own
        # SYLLABUS.md, which macOS treats as the same file); false -> none
        self.syllabus = (syl if isinstance(syl, str) else "syllabus.md") if syl else None
        self.lms = data.get("lms") or "the course site"
        self.map_path = "README.md" if data.get("outputs", {}).get("readme") else "weeks/README.md"
        # the grading guide; a path when the course keeps its own assignments/README.md
        self.grading_path = data.get("outputs", {}).get("grading") or "assignments/README.md"

    # ------------------------------------------------------------ helpers
    def out(self, path, body):
        if path.endswith(".md"):
            body = cl.MD_MARK + "\n\n" + body
        self.files[path] = body if body.endswith("\n") else body + "\n"

    def link(self, src, dest, text):
        return f"[{text}]({cl.md_link_target(cl.rel(src, dest))})"

    def a(self, src, dest, text):
        return f'<a href="{e(cl.rel(src, dest))}">{e(text)}</a>'

    def exists(self, path):
        return path in self.files or (self.root / path).exists()

    def week_label(self, w):
        return f"Week {w['n']:02} · {w['title']}"

    def text(self, value, fallback=""):
        """A value for a page; unfilled drafts show the marker so nobody mistakes them for content."""
        if value in (None, "", []):
            return fallback or cl.NEEDS
        return value

    def lecture_is_authored(self, w):
        p = self.root / cl.lecture_deck(self.root, w)
        return p.exists() and not cl.is_generated(p)

    # ------------------------------------------------------------ decks
    def slide(self, kicker, title, body, notes, dark=False):
        h = "h1" if dark else "h2"
        return (f'<section class="slide{" dark" if dark else ""}" aria-roledescription="slide" '
                f'data-title="{e(title)}" data-notes="{e(notes)}"><p class="kicker">{e(kicker)}</p>'
                f'<{h} tabindex="-1">{e(title)}</{h}>{body}<p class="deck-foot">{e(self.footer)}</p></section>')

    def cards(self, pairs, numbered=False):
        return ('<div class="grid' + (" flow" if numbered else "") + '">' + "".join(
            '<article class="card step">' + (f'<span class="number">{i + 1}</span>' if numbered else "") +
            f'<h3>{e(t)}</h3><p>{e(x)}</p></article>' for i, (t, x) in enumerate(pairs)) + "</div>")

    def deck(self, title, slides):
        return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
                '<meta name="viewport" content="width=device-width,initial-scale=1">' + cl.HTML_MARK +
                f'<title>{e(title)} · {e(self.c["title"])}</title><style>{self.css}</style></head>'
                f'<body><main aria-label="{e(title)}">{"".join(slides)}</main>'
                f'<progress id="progress" aria-label="Slide progress" max="{len(slides)}" value="1"></progress>'
                '<nav id="viewer" aria-label="Slide controls"><button id="back">Previous</button>'
                '<output id="status" aria-live="polite"></output><button id="next" class="primary">Next / Reveal</button>'
                '<select id="jump" aria-label="Go to slide"></select>'
                '<button id="toggle" aria-expanded="false" aria-controls="notes">Notes</button>'
                '<button id="full">Full screen</button></nav>'
                f'<aside id="notes" hidden aria-label="Presenter notes"></aside><script>{self.js}</script></body></html>\n')

    # ------------------------------------------------------------ week page
    def week_page(self, w):
        p = cl.week_paths(w)
        src = p["week"]
        th, lec, lab, asg = (w.get(k, {}) for k in ("theory", "lecture", "lab", "assignment"))
        L = [f"# {self.week_label(w)}", "",
             " · ".join(x for x in [self.link(src, self.map_path, "Course map"),
                                    self.link(src, self.syllabus, "Syllabus") if self.syllabus else ""] if x), "",
             f"**TL;DR:** {self.text(w.get('tldr'))}", ""]
        if w.get("kind") == "practice":
            L += ["This is a practice week: the assignment is not graded.", ""]
        elif not cl.is_graded(w):
            g = cl.covering(self.c, w["n"])
            L += ["This week's assignment is ungraded practice" + (
                f"; it builds toward {self.link(src, cl.week_paths(g)['assignment'], 'the week ' + str(g['n']) + ' assignment')}, "
                f"{self.text(g.get('assignment', {}).get('title'))}." if g else ".") , ""]
        L += ["## Theory", ""]
        if th.get("summary"):
            L += [th["summary"], ""]
        if th.get("outcomes"):
            L += ["**By the end of this week you can:**", ""] + [f"- {o}" for o in th["outcomes"]] + [""]
        if th.get("readings"):
            L += ["**Read:**", ""]
            for r in th["readings"]:
                target = r.get("file") or r.get("url")
                head = self.link(src, target, r["title"]) if target else r["title"]
                meta = [x for x in [r.get("sections") if r.get("sections") not in (None, "all") else "",
                                    r.get("strand", ""), f"about {r['words']:,} words" if r.get("words") else ""] if x]
                L.append(f"- {head}" + (" · " + " · ".join(meta) if meta else ""))
            L.append("")
        else:
            L += ["Readings not selected yet.", ""]
        status = lec.get("status", "pending")
        owner = lec.get("owner") or self.lecture_lead
        label = {"pending": "materials pending", "draft": "draft", "signed": "",
                 "external": f"taught by {owner}" if owner else "taught by a guest lecturer"}[status]
        L += ["## Lecture", "",
              " · ".join(x for x in [self.link(src, cl.lecture_deck(self.root, w), lec.get("title") or "Lecture deck"),
                                     owner if owner and status != "external" else "", label] if x), ""]
        if lec.get("point"):
            L += [f"**The point:** {lec['point']}", ""]
        if lec.get("bridge"):
            L += [self.link(src, p["bridge"], "Application deck: from the lecture to the lab"), ""]
        minutes = cl.lab_setting(self.c, lab, "minutes")
        L += ["## Lab · in class", "",
              f"**{self.text(lab.get('title'))}** · " + " · ".join(
                  [self.link(src, p["lab"], "Run sheet"), self.link(src, p["lab_deck"], "Process deck")] +
                  ([f"about {minutes} minutes"] if minutes else [])), ""]
        if lab.get("summary"):
            L += [lab["summary"], ""]
        L += ["## Assignment", "",
              f"{self.link(src, p['assignment'], self.text(asg.get('title')))}. "
              f"{asg.get('due') or self.default_due(w)}", ""]
        seg = self.c.get("meeting", {}).get("segments")
        if seg:
            L += ["## In class", "", "| Segment | Minutes | Lead |", "| --- | ---: | --- |"]
            for s in seg:
                lead = cl.lead_for(self.c, s["key"]) or ""
                if s["key"] == "lecture" and lec.get("owner"):
                    lead = lec["owner"]
                L.append(f"| {cell(s['name'])} | {s['minutes']} | {cell(lead)} |")
            L.append("")
        return "\n".join(L)

    def default_due(self, w):
        if not cl.is_graded(w):
            return "Practice; not graded."
        days = self.c.get("grading", {}).get("due_after_days", 7)
        return (f"Due {days} days after the lab; {self.lms} confirms the date." if days != 7
                else f"Due one week after the lab; {self.lms} confirms the date.")

    # ------------------------------------------------------------ course map + indexes
    def course_map(self):
        src = self.map_path
        c = self.c
        L = [f"# {c['code']} · {c['title']}", ""]
        if c.get("banner"):
            L += [c["banner"], ""]
        if c.get("description"):
            L += [c["description"], ""]
        L += ["Every week has four parts. **Theory** is the reading. **Lecture** is the slides shown in class. "
              f"**Lab** is the in-class hands-on, worked on {self.rc.get('name') or 'the running case'}"
              + (f" with {self.fw['name']}" if self.fw.get("name") and self.fw["name"] != "none" else "") +
              "; it is not the graded hand-in. **Assignment** is what students do on their own project before the next week.", ""]
        nav = []
        if self.syllabus:
            nav.append(self.link(src, self.syllabus, "Syllabus"))
        proj = c.get("project", {}).get("page", "project.md")
        if self.exists(proj):
            nav.append(self.link(src, proj, "Term project"))
        nav.append(self.link(src, self.grading_path, "Grading"))
        fx = self.rc.get("fixture")
        if fx and self.exists(fx.rstrip("/") + "/README.md"):
            nav.append(self.link(src, fx.rstrip("/") + "/README.md", f"{self.rc.get('name', 'Running case')} teaching copy"))
        if self.exists("instructor-notes.md"):
            nav.append(self.link(src, "instructor-notes.md", "Instructor notes"))
        for t in self.terms():
            nav.append(self.link(src, f"terms/{t}/README.md", f"{self.term_data(t).get('term', t)} schedule"))
        L += [" · ".join(nav), "", "## Weeks", "",
              "| Week | TL;DR | Theory | Lecture | Lab | Assignment |", "| --- | --- | --- | --- | --- | --- |"]
        for w in self.weeks:
            p = cl.week_paths(w)
            readings = w.get("theory", {}).get("readings", [])
            theory = f"{len(readings)} reading{'s' if len(readings) != 1 else ''}" if readings else "not selected"
            L.append(f"| {self.link(src, p['week'], self.week_label(w))} | {cell(self.text(w.get('tldr')))} | "
                     f"{theory} | {self.link(src, cl.lecture_deck(self.root, w), 'Deck')} | "
                     f"{self.link(src, p['lab'], 'Run sheet')} · {self.link(src, p['lab_deck'], 'Slides')} | "
                     f"{self.link(src, p['assignment'], 'Practice' if not cl.is_graded(w) else 'Assignment')} |")
        L.append("")
        if c.get("related"):
            L += ["## Related tools", ""]
            for r in c["related"]:
                L.append(f"- " + (f"[{r['name']}]({r['url']})" if r.get("url") else r["name"]) +
                         (f": {r['summary']}" if r.get("summary") else ""))
            L.append("")
        return "\n".join(L)

    def indexes(self):
        lec = ["# Lectures", "", "One deck per week. A week whose deck is not written yet shows a slot page.", ""]
        labs = ["# Labs", "",
                f"Every lab works on {self.rc.get('name') or 'the running case'}. The lab is the in-class worked example, "
                "not the graded assignment.", "",
                "| Week | Lab | Process deck | Connection to the lecture |", "| --- | --- | --- | --- |"]
        decks = ["# Lab process decks", "", "Use Next to reveal steps and Notes for the run cues.", ""]
        for w in self.weeks:
            p = cl.week_paths(w)
            lw = w.get("lecture", {})
            st = lw.get("status", "pending")
            lec.append(f"- {self.link('lectures/README.md', cl.lecture_deck(self.root, w), self.week_label(w))}"
                       + ("" if st == "signed" else f" · {st}"))
            labs.append(f"| {w['n']:02} | {self.link('labs/README.md', p['lab'], cell(self.text(w.get('lab', {}).get('title'))))} | "
                        f"{self.link('labs/README.md', p['lab_deck'], 'Open deck')} | {cell(lw.get('point', ''))} |")
            decks.append(f"- {self.link('lab-decks/README.md', p['lab_deck'], self.week_label(w))}")
        self.out("lectures/README.md", "\n".join(lec))
        self.out("labs/README.md", "\n".join(labs))
        self.out("lab-decks/README.md", "\n".join(decks))

    # ------------------------------------------------------------ lecture slot + bridge
    def lecture_slot(self, w):
        p = cl.week_paths(w)
        src = p["lecture"]
        lec = w.get("lecture", {})
        owner = lec.get("owner") or self.lecture_lead or "Lecturer"
        if lec.get("status") == "external":
            msg = f"<strong>Taught by {e(owner)}.</strong> The lecture materials are not in this repository."
        else:
            msg = "<strong>Lecture materials pending.</strong> This is the slot for this week's deck, not a finished lecture."
        links = []
        if lec.get("source") and self.exists(lec["source"]):
            links.append(self.a(src, lec["source"], "Existing deck to review"))
        if lec.get("bridge"):
            links.append(self.a(src, p["bridge"], "Application deck"))
        links += [self.a(src, p["lab_deck"], "Lab process deck"), self.a(src, p["lab"], "Lab run sheet")]
        body = f'<p class="intro">{msg}</p>' + "".join(f"<p>{x}</p>" for x in links)
        return self.deck(self.week_label(w), [self.slide(f"Lecture · {owner}", self.week_label(w), body,
                                                         "Slot page. Replace it with the authored deck at this same path.", True)])

    def bridge_deck(self, w):
        p = cl.week_paths(w)
        src = p["bridge"]
        lec, lab, b = w.get("lecture", {}), w.get("lab", {}), w["lecture"]["bridge"]
        q = b.get("question", "")
        s = [self.slide("After the lecture · Application", lec.get("point") or w["title"],
                        f'<div class="rule"></div><p class="intro">{e(q)}</p><p>{e(self.week_label(w))}</p>',
                        "Name one idea from the lecture, then connect it to practice without reteaching it.", True)]
        if b.get("lenses"):
            s.append(self.slide("Lenses", "Apply the idea to this course", self.cards(b["lenses"], True),
                                "One card at a time. Ask for a concrete example under each lens."))
        s.append(self.slide("Critique", "What is the evidence?",
                            f'<p class="activity">{e(q)}</p>' + self.cards([
                                ("Observe", "Say what you actually saw or what the source says."),
                                ("Interpret", "Say what it might mean, and what would change your mind.")]),
                            "Pairs, one minute. Separate taste, observed behaviour and a checkable constraint."))
        if b.get("apply"):
            s.append(self.slide("Apply", "Try it on another case", self.cards(b["apply"]),
                                "A short application, not the lab demo. Collect one answer, then hand over."))
        s.append(self.slide("Handoff", "See it built, then try it yourself",
                            f'<p class="intro">{e(lab.get("summary", ""))}</p><p>{self.a(src, p["lab_deck"], "Open the lab process deck")}</p>'
                            f'<p>{self.a(src, p["lab"], "Open the lab run sheet")}</p>',
                            "Stop the deck here and switch to the lab."))
        return self.deck(f"{self.week_label(w)} · application", s)

    # ------------------------------------------------------------ lab
    def lab_sheet(self, w):
        p = cl.week_paths(w)
        src = p["lab"]
        lab, lec = w.get("lab", {}), w.get("lecture", {})
        minutes = cl.lab_setting(self.c, lab, "minutes")
        driver = cl.lab_setting(self.c, lab, "driver") or "instructor"
        host = cl.lab_setting(self.c, lab, "host")
        fallback = cl.lab_setting(self.c, lab, "fallback")
        completion = self.c.get("lab_defaults", {}).get("completion", "")
        fw = self.fw.get("name") if self.fw.get("name") not in (None, "", "none") else None
        who = (f"{self.lab_lead} drives on screen; students follow on their own host if it works, or take the by-hand route."
               if driver == "instructor" else "Every student runs it live on their own host.")
        L = [f"# Lab {w['n']:02} · {self.text(lab.get('title'))}", "",
             f"**In-class lab · {self.lab_lead}" + (f" · about {minutes} minutes" if minutes else "") + f".** {who} "
             + (f"Before class ends, submit: {completion} " if completion else "")
             + "This is not the graded assignment.", "",
             " · ".join([self.link(src, p["lab_deck"], "Projection deck"), self.link(src, p["week"], "Week page")]), "",
             "## 1. Executive summary", "", self.text(lab.get("summary")), "",
             "## 2. Predict", "",
             f"Before anything runs, everyone writes down an answer: **{self.text(lab.get('predict'))}** "
             "Keep the first answer. A wrong prediction is useful evidence, not a penalty.", "",
             "## 3. What already exists", ""]
        if self.rc.get("name"):
            fx = self.rc.get("fixture")
            fx_link = (" " + self.link(src, fx.rstrip("/") + "/README.md", "Open the teaching copy") + "."
                       if fx and self.exists(fx.rstrip("/") + "/README.md") else "")
            L += [f"**The running case:** {self.rc['name']}" + (f": {self.rc['summary']}" if self.rc.get("summary") else ".") + fx_link
                  + (f" **The framework:** {fw}" + (f": {self.fw['summary']}" if self.fw.get("summary") else ".") if fw else ""), ""]
        L += [self.text(lab.get("exists")), ""]
        if lec.get("point"):
            L += [f"**Connection to the lecture:** {self.link(src, cl.lecture_deck(self.root, w), lec['point'])}", ""]
        L += ["## 4. Methods", "",
              f"**Starting data, supplied here:** {self.text(lab.get('starting_data'))}", ""]
        if lab.get("tools"):
            L += [f"**Tools and access:** {lab['tools']}", ""]
        L += [f"**Host and fallback:** Run it in {self.text(host)}."
              + (f" {self.c['host']['access']}" if self.c.get("host", {}).get("access") else "")
              + f" If the host is unavailable: {self.text(fallback)}"
              + (f", and mark the step that uses {fw} **not run**" if fw else ", and mark the AI step **not run**")
              + ". Prepared data never counts as a live result.", "",
              "**Work it live:**", ""]
        L += [f"{i}. {s}" for i, s in enumerate(lab.get("steps") or [cl.NEEDS], 1)] + [""]
        L += [f"**What to record:** {self.text(lab.get('record'))}", ""]
        if lab.get("prompt") or fw:
            L += [f"**Copyable prompt** ({'uses ' + fw + '; ' if fw else ''}includes this lab's starting data):", "",
                  "```text", self.text(lab.get("prompt")), "```", ""]
        if lab.get("replay"):
            L += [f"**Offline replay:** `{lab['replay']}`. This replays prepared data; it is not a live run.", ""]
        L += ["## 5. Evaluation, written before the run", "",
              f"- **Pass:** {self.text(lab.get('pass'))}",
              f"- **Fail or revise:** {self.text(lab.get('fail'))}",
              f"- **Worked outcome to compare against:** {self.text(lab.get('worked_outcome'))}", "",
              "## 6. Your turn", "",
              f"{self.link(src, p['assignment'], 'Open the assignment')}. Use the same method on "
              f"{self.c.get('assignment_defaults', {}).get('own_project') or 'your own project'}. "
              "The output of this demonstration is not your submission.", ""]
        if lab.get("sources") or lab.get("limits"):
            L += ["## 7. Sources and limits", ""]
            for s in lab.get("sources", []):
                target = s.get("url") or s.get("file")
                L.append(f"- {self.link(src, target, s['title']) if target else s['title']}")
            if lab.get("limits"):
                L.append(f"- **What this lab does not establish:** {lab['limits']}")
            L.append("")
        return "\n".join(L)

    def lab_deck(self, w):
        p = cl.week_paths(w)
        src = p["lab_deck"]
        lab = w.get("lab", {})
        d = lab.get("deck", {})
        host = cl.lab_setting(self.c, lab, "host") or "the course host"
        fallback = cl.lab_setting(self.c, lab, "fallback") or "the by-hand route"
        fw = self.fw.get("name") if self.fw.get("name") not in (None, "", "none") else "the AI"
        steps = d.get("steps") or [(f"Step {i}", s if len(s) < 110 else s[:107] + "…") for i, s in enumerate(lab.get("steps", []), 1)]
        cases = d.get("cases") or ([("Starting data", lab["starting_data"][:160])] if lab.get("starting_data") else [])
        outcomes = d.get("outcomes") or [("Pass", lab.get("pass", "")), ("Fail or revise", lab.get("fail", ""))]
        sheet = self.a(src, p["lab"], "Open the full run sheet")
        s = [
            self.slide(f"In-class lab · {self.lab_lead}", d.get("headline") or lab.get("title") or w["title"],
                       f'<div class="rule"></div><p class="intro">{e(lab.get("summary", ""))}</p><p>{e(self.week_label(w))}</p>',
                       "What we are doing and why anyone should care. No implementation detail in the first minute.", True),
            self.slide("01 · Predict", "Write it down before anything runs",
                       f'<p class="activity">{e(lab.get("predict", ""))}</p>',
                       "Everyone writes an answer and a confidence. Keep the first answer; we compare at the end."),
            self.slide("02 · What exists", "Start from what is already there",
                       f'<p class="intro">{e(lab.get("exists", ""))}</p><p>{sheet}</p>',
                       "Say what the running case already does before changing anything."),
            self.slide("03 · Input", "Put the case on screen", self.cards(cases) +
                       '<p class="legend">Supplied example data. No private material.</p>',
                       lab.get("starting_data", "")),
            self.slide("04 · Process", "Work through the steps", self.cards(steps, numbered=True),
                       "\n".join(f"{i}. {x}" for i, x in enumerate(lab.get("steps", []), 1))),
            self.slide("05 · Live handoff", f"Put {fw} to work",
                       f'<p class="activity"><code>{e(lab.get("prompt", ""))}</code></p>'
                       f'<p class="legend">Switch out of the slides. Run it in {e(host)}. If that is unavailable: {e(fallback)}; '
                       'mark the AI step not run. Prepared data never counts as a live result.</p>',
                       f"Record: {lab.get('record', '')}"),
            self.slide("06 · Evaluation", "A check that can disagree", self.cards(outcomes),
                       f"Pass: {lab.get('pass', '')}\nFail or revise: {lab.get('fail', '')}\nWorked outcome: {lab.get('worked_outcome', '')}"),
            self.slide("Your turn", "Take it into your own project",
                       '<p class="intro">Use the same method on your own case. Submit your own result, rationale and evidence.</p>'
                       f'<p>{self.a(src, p["assignment"], "Open the assignment")}</p><p>{sheet}</p>',
                       "The worked example is the instructor demo, not what students hand in."),
        ]
        return self.deck(f"Lab {w['n']:02} · {lab.get('title') or w['title']}", s)

    # ------------------------------------------------------------ assignment
    def total_text(self, w):
        if not cl.is_graded(w):
            return "none"
        g = self.c.get("grading", {})
        comps = g.get("components", [])
        parts = " + ".join(f"{c['points']} {c['name']}" for c in comps)
        return f"{g.get('total', sum(c['points'] for c in comps))} points ({parts})" if comps else cl.NEEDS

    def assignment(self, w):
        p = cl.week_paths(w)
        src = p["assignment"]
        a = w.get("assignment", {})
        graded = cl.is_graded(w)
        d = self.c.get("assignment_defaults", {})
        g = self.c.get("grading", {})
        label = f"Week {w['n']} assignment" if graded else f"Week {w['n']} practice"
        L = [f"# {label} · {self.text(a.get('title'))}", "",
             " · ".join([self.link(src, p["week"], "Week page"), self.link(src, cl.lecture_deck(self.root, w), "Lecture"),
                         self.link(src, p["lab"], "Worked lab"), self.link(src, self.grading_path, "Grading guide")]), "",
             f"**When:** {a.get('due') or self.default_due(w)} **Points:** {self.total_text(w)}."
             + (f" **Covers:** {cl.span(a['covers'])}." if graded and a.get("covers") else "")
             + (f" **Builds toward:** {self.link(src, cl.week_paths(cl.covering(self.c, w['n']))['assignment'], 'the week ' + str(cl.covering(self.c, w['n'])['n']) + ' assignment')}."
                if not graded and w.get("kind") != "practice" and cl.covering(self.c, w["n"]) else ""), "",
             "## What you are building and why", "", self.text(w.get("tldr")), ""]
        if a.get("purpose"):
            L += [a["purpose"], ""]
        L += [f"The lab works the method on the running case" + (f" ({self.rc['name']})" if self.rc.get('name') else "") + ". Use "
              f"{d.get('own_project') or 'your own project or an instructor-approved variant'}. "
              "Do not submit the worked demo unchanged.", "",
              "## Start here", ""]
        if a.get("bring"):
            L += ["Gather these before you begin:", ""] + [f"- {x}" for x in a["bring"]] + [""]
        L += [f"**Scope:** {self.text(a.get('scope'))}", "",
              d.get("stuck") or ("If you are stuck, return to the worked lab and reproduce its smallest step on a safe sample "
                                 "before expanding. If access blocks a tool, report the exact blocker, use the course-approved "
                                 "route, and label what is simulated or unverified."), ""]
        routes = {r["key"]: r for r in self.c.get("routes", [])}
        if routes and a.get("routes"):
            L += ["## Choose your route", ""]
            L += [f"- **{routes[k]['name']}:** {v}" for k, v in a["routes"].items()]
            L += ["", "Use the same task and rubric whichever route you choose. Do not drop a required check because one "
                      "route builds less. A mock interface and a genuine AI run are different artifacts; label both.", ""]
        L += ["## Instructions", ""]
        parts = a.get("parts") or []
        for i, part in enumerate(parts, 1):
            pts = sum(c["points"] for c in part.get("checks", []))
            L += [f"### Part {i}. {part['title']}" + (f" ({pts} points)" if graded and pts else ""), ""]
            for j, ch in enumerate(part.get("checks", []), 1):
                L.append(f"{j}. {ch['text']}" + (f" **({ch['points']} pts)**" if graded else ""))
            L.append("")
            if part.get("example"):
                L += [f"**Illustrative example, not a result to copy:** {part['example']}", ""]
            L += [f"**Deliverable:** {self.text(part.get('deliverable'))}", ""]
        if not parts:
            L += [cl.NEEDS, ""]
        if a.get("starter"):
            L += ["## Copyable starting template", "",
                  "Use this to open a blank page. It is a starting structure, not a substitute for the deliverables.", "",
                  "```text", a["starter"], "```", ""]
        if graded:
            L += ["## Grading at a glance", "", "| Part | Full-credit standard | Points |", "| --- | --- | ---: |"]
            core = 0
            for i, part in enumerate(parts, 1):
                pts = sum(c["points"] for c in part.get("checks", []))
                core += pts
                L.append(f"| {i}. {cell(part['title'])} | {cell(part.get('standard') or part.get('deliverable', ''))} | {pts} |")
            parts_comp = next((c for c in g.get("components", []) if c["source"] == "parts"), None)
            L.append(f"| **{cell(parts_comp['name'] if parts_comp else 'Core total')}** | All parts above | **{core}** |")
            for comp in g.get("components", []):
                if comp["source"] == "fixed":
                    L.append(f"| {cell(comp['name'])} | {cell(comp.get('description', ''))} | {comp['points']} |")
            L += ["", "A complete, checkable item earns its listed points; useful but incomplete evidence earns partial credit. "
                      "Missing, inaccessible or unsupported evidence earns nothing for that item. Polish does not replace evidence.", ""]
            q = next((c for c in g.get("components", []) if c["source"] == "quality"), None)
            if q:
                bands = g.get("bands", [])
                anchors = a.get("quality", {}).get("anchors", [])
                L += [f"### {q['name']} (up to {q['points']} points)", ""]
                if a.get("quality", {}).get("standout"):
                    L += [f"**What stands out on this assignment:** {a['quality']['standout']}", ""]
                L += ["Compare judgment, craft and usefulness of evidence within the same assignment, whatever the route. "
                      "These are anchors, not quotas.", "",
                      "| Points | What this looks like on this assignment |", "| ---: | --- |"]
                for i, b in enumerate(bands):
                    _, _, desc, label = cl.band(b)
                    L.append(f"| {label} | {cell(anchors[i] if i < len(anchors) else desc)} |")
                L.append("")
        else:
            L += ["## Check yourself", "", "Use the parts above as a practice checklist. No points are awarded.", ""]
        if a.get("pitfalls"):
            L += ["## What not to do", ""] + [f"- {x}" for x in a["pitfalls"]] + [""]
        L += ["## Submission checklist", "",
              d.get("submission") or (f"Submit one reviewable document or repo landing page through {self.lms}, with the parts above "
                                      "as headings. Link to the evidence beside each part. Open the links as a reviewer before "
                                      "submitting. Public posting is not required."), ""]
        L += [f"- [ ] **Part {i}:** {part.get('deliverable') or part['title']}" for i, part in enumerate(parts, 1)]
        L += [f"- [ ] {x}" for x in (d.get("checklist") or [
            "Note what you did, what AI did, what you checked, and what remains uncertain.",
            "Remove private inputs, secrets and unrelated conversation history. Check the instructor can open every link you keep."])] + [""]
        if a.get("next"):
            L += ["## Where this goes next", "", a["next"], ""]
        return "\n".join(L)

    def grading_guide(self):
        g = self.c.get("grading", {})
        L = ["# Assignments and grading", ""]
        graded = [w for w in self.weeks if cl.is_graded(w)]
        practice = [w for w in self.weeks if not cl.is_graded(w)]
        L += [f"{len(graded)} graded assignment{'s' if len(graded) != 1 else ''}"
              + (f" and {len(practice)} practice week{'s' if len(practice) != 1 else ''}" if practice else "")
              + f". Each graded assignment is worth {g.get('total', cl.NEEDS)} points. "
              + self.default_due(graded[0] if graded else self.weeks[0]) + " The in-class lab is not a graded deliverable.", ""]
        for comp in g.get("components", []):
            desc = comp.get("description") or {
                "parts": "The published parts of each assignment, each with its scored checks.",
                "quality": "Compared against other work on the same assignment, using that assignment's anchors.",
                "fixed": ""}[comp["source"]]
            L.append(f"- **{comp['points']} points: {comp['name']}.** {desc}")
        L.append("")
        if g.get("bands"):
            L += ["Relative-quality bands:", ""] + [f"- **{cl.band(b)[3]}:** {cl.band(b)[2]}" for b in g["bands"]] + [""]
        if g.get("policy"):
            L += [g["policy"], ""]
        L += ["## Weekly assignments", ""]
        for w in self.weeks:
            L.append(f"- {self.link(self.grading_path, cl.week_paths(w)['assignment'], self.week_label(w))}"
                     + ("" if cl.is_graded(w) else " · practice"))
        return "\n".join(L)

    # ------------------------------------------------------------ syllabus
    def syllabus_page(self):
        c = self.c
        src = self.syllabus
        L = [f"# {c['code']} · {c['title']}: syllabus", ""]
        if c.get("banner"):
            L += [c["banner"], ""]
        L += ["## Course description", "", self.text(c.get("description")), ""]
        if c.get("audience"):
            L += ["## Who this course is for", "", c["audience"], ""]
        L += ["## Outcomes", "", "By the end of the course, students can:", ""] + [f"- {o}" for o in c.get("outcomes") or [cl.NEEDS]] + [""]
        m = c.get("meeting", {})
        L += ["## How each week works", "",
              "Every week has four parts: **Theory** (the reading), **Lecture** (slides in class), **Lab** (the in-class "
              "hands-on, not graded) and **Assignment** (graded work on your own project).", ""]
        if m.get("segments"):
            L += [f"Each meeting is {m.get('minutes', sum(s['minutes'] for s in m['segments']))} minutes:", "",
                  "| Segment | Minutes | Lead |", "| --- | ---: | --- |"]
            L += [f"| {cell(s['name'])} | {s['minutes']} | {cell(cl.lead_for(c, s['key']) or '')} |" for s in m["segments"]]
            L.append("")
        if m.get("note"):
            L += [m["note"], ""]
        L += ["## Running case and tools", ""]
        if self.rc.get("name"):
            L.append(f"- **Running case:** {self.rc['name']}" + (f": {self.rc['summary']}" if self.rc.get("summary") else ""))
        if self.fw.get("name") and self.fw["name"] != "none":
            L.append(f"- **Framework:** " + (f"[{self.fw['name']}]({self.fw['repo']})" if self.fw.get("repo") else self.fw["name"])
                     + (f": {self.fw['summary']}" if self.fw.get("summary") else ""))
        h = c.get("host", {})
        L.append(f"- **Where the AI runs:** {self.text(h.get('name'))}. {h.get('access', '')}".rstrip())
        L.append(f"- **When it is unavailable:** {self.text(h.get('fallback'))}")
        L += ["", "## Schedule", "", "| Week | Theory | Lab | Assignment |", "| --- | --- | --- | --- |"]
        for w in self.weeks:
            p = cl.week_paths(w)
            L.append(f"| {self.link(src, p['week'], self.week_label(w))} | {cell(self.text(w.get('tldr')))} | "
                     f"{cell(self.text(w.get('lab', {}).get('title')))} | {cell(self.text(w.get('assignment', {}).get('title')))} |")
        L.append("")
        terms = self.terms()
        if terms:
            L += ["Dated schedules: " + " · ".join(self.link(src, f"terms/{t}/README.md", self.term_data(t).get("term", t)) for t in terms), ""]
        pr = c.get("project", {})
        L += ["## Term project", "", f"**{self.text(pr.get('title'))}.** {pr.get('summary', '')}".rstrip(), ""]
        page = pr.get("page", "project.md")
        if self.exists(page):
            L += [self.link(src, page, "Read the full project description"), ""]
        if pr.get("milestones"):
            L += [f"- Week {m['week']}: {m['name']}" for m in pr["milestones"]] + [""]
        g = c.get("grading", {})
        L += ["## Grading", "", f"Each graded assignment is worth {g.get('total', cl.NEEDS)} points:", ""]
        L += [f"- {comp['points']}: {comp['name']}" for comp in g.get("components", [])] + [""]
        L += [self.link(src, self.grading_path, "Full grading guide"), ""]
        pol = self.root / "syllabus-policies.md"
        L += ["## Policies", "", pol.read_text(encoding="utf-8").strip() if pol.exists() else cl.NEEDS + " Write syllabus-policies.md.", ""]
        return "\n".join(L)

    # ------------------------------------------------------------ term packs
    def terms(self):
        base = self.root / "terms"
        return sorted(p.parent.name for p in base.glob("*/term.json")) if base.exists() else []

    def term_data(self, t):
        return cl.load_json(self.root / "terms" / t / "term.json")

    def term_pack(self, t):
        td = self.term_data(t)
        base = f"terms/{t}"
        src = f"{base}/README.md"
        days = self.c.get("grading", {}).get("due_after_days", 7)
        byn = {w["n"]: w for w in self.weeks}
        L = [f"# {self.c['title']} · {td.get('term', t)}", ""]
        if td.get("note"):
            L += [td["note"], ""]
        mdays = cl.meeting_days(td)
        L += [f"Class meets on {' and '.join(d + 's' for d in mdays) or cl.NEEDS}. {self.lms[0].upper() + self.lms[1:]} confirms every due date.", "",
              "| Date | Week | Guest | Lecture | Lab | Assignment due |", "| --- | --- | --- | --- | --- | --- |"]
        rows = [(s["date"], s) for s in td.get("sessions", [])] + [(x["date"], {"no_class": x}) for x in td.get("no_class", [])]
        for date, s in sorted(rows, key=lambda r: r[0]):
            d = dt.date.fromisoformat(date)
            shown = d.strftime("%a %b ") + str(d.day)
            if "no_class" in s:
                L.append(f"| {shown} | No class | | {cell(s['no_class'].get('reason', ''))} | | |")
                continue
            w = byn.get(s["week"])
            if not w:
                L.append(f"| {shown} | {cl.NEEDS} week {s['week']} is not in course.json | | | | |")
                continue
            p = cl.week_paths(w)
            due = d + dt.timedelta(days=days)
            hand = f"{base}/handouts/{w['slug']}.md"
            seg = s.get("segment")          # set when a week has more than one session
            lec_cell = self.link(src, cl.lecture_deck(self.root, w), "Deck") if seg in (None, "lecture") else ""
            lab_cell = (f"{self.link(src, p['lab'], 'Run sheet')} · {self.link(src, hand, 'Handout')}"
                        if seg in (None, "lab") else "")
            if seg == "lecture":
                due_cell = ""
            elif cl.is_graded(w):
                due_cell = self.link(src, p["assignment"], due.strftime("%a %b ") + str(due.day))
            else:
                due_cell = "practice"
            L.append(f"| {shown} | {self.link(src, p['week'], self.week_label(w))} | {cell(s.get('guest', ''))} | "
                     f"{lec_cell} | {lab_cell} | {due_cell} |")
            if seg in (None, "lab"):
                self.out(hand, self.handout(w, s, hand))
        L.append("")
        self.out(src, "\n".join(L))

    def handout(self, w, session, src):
        lab = w.get("lab", {})
        p = cl.week_paths(w)
        minutes = cl.lab_setting(self.c, lab, "minutes")
        completion = self.c.get("lab_defaults", {}).get("completion", "")
        d = dt.date.fromisoformat(session["date"])
        L = [f"# Week {w['n']} lab handout · {self.text(lab.get('title'))}", "",
             f"**{d.strftime('%A %B ')}{d.day}**" + (f" · about {minutes} minutes" if minutes else "") + " · "
             + self.link(src, p["lab"], "Full run sheet"), "",
             "## What we are doing", "", self.text(lab.get("summary")), "",
             "## Before anything runs: predict", "", self.text(lab.get("predict")), "",
             "My prediction and how sure I am:", "", "> ", "",
             "## Starting data", "", self.text(lab.get("starting_data")), "",
             "## Steps", ""] + [f"{i}. {s}" for i, s in enumerate(lab.get("steps") or [cl.NEEDS], 1)] + [""]
        if lab.get("prompt"):
            L += ["## Prompt to copy", "", "```text", lab["prompt"], "```", ""]
        L += ["## Record as you go", "", self.text(lab.get("record")), "",
              "## How we will know", "", f"- **Pass:** {self.text(lab.get('pass'))}",
              f"- **Fail or revise:** {self.text(lab.get('fail'))}", ""]
        if completion:
            L += ["## Before you leave", "", f"Submit: {completion}", ""]
        return "\n".join(L)

    # ------------------------------------------------------------ build all
    def build(self):
        for w in self.weeks:
            p = cl.week_paths(w)
            self.out(p["week"], self.week_page(w))
            if not self.lecture_is_authored(w):
                self.files[p["lecture"]] = self.lecture_slot(w)
            if w.get("lecture", {}).get("bridge"):
                self.files[p["bridge"]] = self.bridge_deck(w)
            self.out(p["lab"], self.lab_sheet(w))
            self.files[p["lab_deck"]] = self.lab_deck(w)
            self.out(p["assignment"], self.assignment(w))
        self.indexes()
        self.out(self.grading_path, self.grading_guide())
        if self.syllabus:
            self.out(self.syllabus, self.syllabus_page())
        for t in self.terms():
            self.term_pack(t)
        self.out(self.map_path, self.course_map())  # last: it links whatever exists
        return self.files


# ---------------------------------------------------------------- links + writing

LINK_MD = re.compile(r"\]\((<[^>]+>|[^)\s]+)\)")
LINK_HTML = re.compile(r'href="([^"]+)"')


def broken_links(root, files):
    bad = []
    for path, body in files.items():
        targets = LINK_MD.findall(body) if path.endswith(".md") else LINK_HTML.findall(body)
        for t in targets:
            t = html.unescape(t.strip("<>"))
            if "://" in t or t.startswith(("#", "mailto:")):
                continue
            target = t.split("#")[0].split("?")[0]
            if not target:
                continue
            resolved = (Path(path).parent / target).as_posix()
            norm = str(Path(resolved)).replace("\\", "/")
            parts = []
            for seg in norm.split("/"):
                if seg == "..":
                    parts = parts[:-1]
                elif seg not in ("", "."):
                    parts.append(seg)
            norm = "/".join(parts)
            if norm not in files and not (Path(root) / norm).exists():
                bad.append(f"{path} -> {t}")
    return bad


def course_sidecar_warning(root):
    side = Path(root) / "course.json.verified.json"
    if not side.exists():
        return None
    meta = json.loads(side.read_text(encoding="utf-8"))
    if meta.get("verified") and meta.get("sha256"):
        now = hashlib.sha256((Path(root) / "course.json").read_bytes()).hexdigest()
        if now != meta["sha256"]:
            return "course.json changed after it was signed; the signature no longer covers these pages."
    return None


def orphans(root, files):
    """Generated files (they carry the marker) that this build no longer produces,
    e.g. after a week's slug or the syllabus path changed. Reported, never deleted."""
    found = []
    for d in ("weeks", "lectures", "lecture-appendices", "labs", "lab-decks", "assignments", "terms"):
        base = root / d
        if base.exists():
            for p in base.rglob("*"):
                if p.suffix in (".md", ".html") and p.is_file():
                    found.append(p)
    found += [p for p in root.glob("*.md") if p.is_file()]
    known = {(root / f).resolve() for f in files}
    return sorted(p.relative_to(root).as_posix() for p in found if p.resolve() not in known and cl.is_generated(p))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", default=".", help="course repo root (default: current directory)")
    ap.add_argument("--course", metavar="FILE", help="use this course.json instead of <root>/course.json (drafts)")
    ap.add_argument("--check", action="store_true", help="change nothing; exit 1 if a generated page is stale")
    ap.add_argument("--adopt", action="append", default=[], metavar="GLOB",
                    help="allow overwriting existing files without the marker that match GLOB (one-time migration)")
    args = ap.parse_args()
    root = Path(args.root).resolve()
    course = cl.load_course(root, args.course)
    errs = cl.structure_errors(course, cl.load_schema(root))
    if errs:
        print("course.json has structural errors; nothing built:", *errs, sep="\n  ")
        return 1
    clashes = cl.case_clashes(root)
    if clashes and not args.check:
        print("nothing built: these folders differ from generated folders only by letter case, and macOS and Windows treat "
              "them as the same folder, so the build would write into them:",
              *[f"{have}/ (the build writes {want}/)" for want, have in clashes],
              "Rename or move the old folder first; that is the human's decision.", sep="\n  ")
        return 1
    files = Course(root, course).build()
    problems = []
    bad = broken_links(root, files)
    if bad:
        problems += ["broken link: " + b for b in bad]
    written = stale = 0
    conflicts = []
    for path, body in sorted(files.items()):
        p = root / path
        data = body.encode("utf-8")
        current = p.read_bytes() if p.exists() else None
        if current == data:
            continue
        if current is not None and not cl.is_generated(p) and not any(fnmatch.fnmatch(path, g) for g in args.adopt):
            conflicts.append(path)
            continue
        if args.check:
            stale += 1
            problems.append(f"stale: {path}")
            continue
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        written += 1
    for c in conflicts:
        problems.append(f"not overwritten (authored file, no generator marker): {c} — rename it, or rerun with --adopt '{c}' if it is an old generated copy")
    for o in orphans(root, files):
        problems.append(f"orphan: {o} was generated earlier but course.json no longer produces it — delete it once nothing links to it")
    warn = course_sidecar_warning(root)
    weeks = len(course["weeks"])
    verb = "checked" if args.check else f"wrote {written} file(s) of"
    print(f"{course['code']} · {course['title']}: {verb} {len(files)} generated pages for {weeks} weeks.")
    if warn:
        print("warning:", warn)
    for msg in problems:
        print("  " + msg)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

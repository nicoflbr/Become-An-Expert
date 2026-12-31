"""Writes a learning record: what the learner has shown so far.

    python export.py [--open | --share] [course folder]      without a folder: the active course

The first page looks like a certificate. The pages after it list the passed modules
with their topics, where the learner practised, what they did and what they can explain
(`record` in course.json), and which of them were partly done with hints (`helped`). Pass criteria, gaps, failed attempts,
points and notes stay out. Without `learner` in course.json there is
a line to write the name on. The result is a PDF in the course folder under exports/,
or a web page if there is no Edge, Chrome or Chromium. Once every module is passed, a picture and a text
for a post lie beside it, and --share opens the folder and LinkedIn. Nothing is sent anywhere.
"""

import base64
import html
import json
import os
import re
import subprocess
import sys
import tempfile
import webbrowser
from datetime import date
from pathlib import Path

import course as c
import media

WORDS = {
    "en": {
        "name": "Learning record", "partial": "Interim record", "complete": "Course completed", "learner": "Name",
        "has": "has passed {} of {} modules of the course", "has_all": "has passed all {1} modules of the course",
        "modules": "Modules passed", "count": "{} of {}", "helped": "assessment partly with hints: {}", "period": "Period", "to": "to",
        "issued": "Issued", "by": "Assessed by", "tutor": "AI tutor", "format": "{:%Y-%m-%d}",
        "details": "Practice and knowledge", "topics": "Topics", "setting": "Practised in", "done": "Done in practice", "explains": "Can explain", "last": "last confirmed", "hints": "Part of the assessment was only passed with hints so far.",
        "passed": "Passed so far", "whole": "Course goal", "works": "Own work", "how": "How this was assessed",
        "method": "The course and its pass criteria were made with AI. An AI tutor checked the criteria with exercises, questions and work results. This record shows knowledge and practice, not job experience.",
        "alone": "All criteria were met without help, while hints were allowed during practice.",
        "some": "The criteria were met without help, except where the module says otherwise. Hints were allowed during practice.",
        "open": "A later review is still open for {} of {} passed modules.",
        "limits": "The learner created this record on their own computer. Nobody supervised the assessment or checked the learner's identity.",
        "note": "Self-directed study, assessed by an AI tutor. This is not a recognised certificate.",
        "all": "All {} modules passed", "short": "Self-directed study, assessed by an AI tutor",
        "post": "I completed the course \"{}\": all {} modules passed.\n\nWhat it covered:\n{}\n\nAn AI tutor assessed every module against fixed pass criteria. It was self-directed study, not a recognised certificate.",
    },
    "de": {
        "name": "Lernnachweis", "partial": "Zwischenstand", "complete": "Kurs abgeschlossen", "learner": "Name",
        "has": "hat {} von {} Modulen bestanden im Kurs", "has_all": "hat alle {1} Module bestanden im Kurs",
        "modules": "Bestandene Module", "count": "{} von {}", "helped": "Prüfung teils mit Hinweisen: {}", "period": "Zeitraum", "to": "bis",
        "issued": "Ausgestellt am", "by": "Geprüft durch", "tutor": "KI-Tutor", "format": "{:%d.%m.%Y}",
        "details": "Praxis und Kenntnisse", "topics": "Themen", "setting": "Umgebung", "done": "Praktisch umgesetzt", "explains": "Kann erklären", "last": "zuletzt bestätigt", "hints": "Ein Teil der Prüfung gelang bisher nur mit Hinweisen.",
        "passed": "Bisher bestanden", "whole": "Kursziel", "works": "Eigene Arbeiten", "how": "So wurde geprüft",
        "method": "Kurs und Kriterien sind mit KI erstellt. Ein KI-Tutor hat die Kriterien mit Übungen, Fragen und Arbeitsergebnissen geprüft. Der Nachweis zeigt Wissen und Übung, keine Berufserfahrung.",
        "alone": "Alle Kriterien waren ohne Hilfe erfüllt, beim Üben waren Hinweise erlaubt.",
        "some": "Die Kriterien waren ohne Hilfe erfüllt, außer wo es beim Modul anders steht. Beim Üben waren Hinweise erlaubt.",
        "open": "Eine spätere Wiederholung steht noch aus bei {} von {} bestandenen Modulen.",
        "limits": "Der Nachweis wurde auf dem eigenen Computer der lernenden Person erstellt. Prüfungsaufsicht und Identitätsprüfung gab es nicht.",
        "note": "Selbstständig gelernt, geprüft von einem KI-Tutor. Dies ist kein anerkanntes Zertifikat.",
        "all": "Alle {} Module bestanden", "short": "Selbstständig gelernt, geprüft von einem KI-Tutor",
        "post": "Ich habe den Kurs \"{}\" abgeschlossen: alle {} Module bestanden.\n\nDarum ging es:\n{}\n\nEin KI-Tutor hat jedes Modul nach festen Kriterien geprüft. Es war Selbststudium, kein anerkanntes Zertifikat.",
    },
}

PROJECT = "github.com/nicoflbr/Become-An-Expert"
LINKEDIN = "https://www.linkedin.com/feed/?shareActive=true"

# The plugin's own logo, see docs/images/logo.svg
LOGO = (
    '<svg aria-hidden="true" viewBox="0 0 128 128"><rect width="128" height="128" rx="28" fill="#1f3d36"/><path d="M62.4 77.8L63.7 76.5L64.8 74.9'
    'L65.7 73.1L66.3 71.2L66.7 69.1L66.7 66.8L66.3 64.6L65.6 62.3L64.5 60.1L63.1 58.0L61.2 56.2L59.0 54.5L56.6 53.2L53.8 52.3L50.9 51.7L47.8 51.7'
    'L44.6 52.1L41.4 53.0L38.3 54.5L35.4 56.4L32.7 58.9L30.4 61.9L28.5 65.3L27.1 69.0L26.2 73.1L26.0 77.4L26.5 81.8L27.6 86.2L29.5 90.5L32.1 94.7'
    'L35.5 98.4L39.5 101.8L44.0 104.5L49.2 106.6L54.7 108.0L60.6 108.4L66.7 108.0L72.9 106.6L78.9 104.2L84.7 100.7L90.0 96.3L94.8 91.0L98.8 84.8'
    'L101.9 77.8L103.9 70.2L104.9 62.1L104.5 53.7L102.8 45.2L99.7 36.8L95.3 28.7L87.1 36.9L90.5 43.6L92.8 50.4L94.0 57.3L94.1 64.0L93.2 70.4L91.4 76.3'
    'L88.8 81.8L85.5 86.5L81.7 90.6L77.4 93.9L72.9 96.4L68.2 98.2L63.4 99.1L58.8 99.3L54.3 98.8L50.1 97.7L46.3 96.0L42.9 93.9L40.0 91.3L37.6 88.4'
    'L35.8 85.3L34.5 82.1L33.7 78.8L33.5 75.6L33.7 72.5L34.4 69.6L35.5 66.9L36.9 64.5L38.6 62.4L40.6 60.7L42.7 59.3L44.9 58.4L47.1 57.7L49.3 57.5'
    'L51.5 57.6L53.6 58.0L55.5 58.6L57.2 59.6L58.7 60.7L60.0 62.0L61.0 63.5L61.7 65.0L62.2 66.5L62.5 68.1L62.5 69.6L62.3 71.1L61.9 72.5L61.3 73.7'
    'L60.5 74.9L59.6 75.8z" fill="#dfeee2"/><circle cx="61.0" cy="76.8" r="1.7" fill="#dfeee2"/>'
    '<circle cx="91.2" cy="32.8" r="14.0" fill="#f0c25a" stroke="#1f3d36" stroke-width="4"/></svg>'
)

STYLE = """
@page { size: A4 landscape; margin: 13mm 20mm }
@page cover { margin: 0 }
* { box-sizing: border-box; margin: 0; print-color-adjust: exact; -webkit-print-color-adjust: exact }
body { font: 10pt/1.5 "Segoe UI", system-ui, "Helvetica Neue", Arial, sans-serif; color: #26332f; overflow-wrap: anywhere }
code { font-family: Consolas, Menlo, monospace; font-size: .92em }
.cover { page: cover; break-after: page; width: 297mm; height: 209.5mm; padding: 9mm; background: #fbf8f0; overflow: hidden }
.frame { height: 100%; border: .6mm solid #1f3d36; outline: .25mm solid #b98a2e; outline-offset: -2.2mm; padding: 13mm 20mm 10mm;
  display: flex; flex-direction: column }
.brand { display: flex; align-items: center; gap: 4mm; font-weight: 600; font-size: 12pt; color: #1f3d36 }
.brand svg { width: 13mm; height: 13mm }
.brand span { margin-left: auto; border: .3mm solid #b98a2e; border-radius: 5mm; padding: 1mm 4.5mm; color: #76530f; font-size: 10pt }
.award { margin: auto 0 }
.award p { font-size: 12pt; color: #52605b }
h1, .learner, .title { font-family: Georgia, Cambria, "Times New Roman", serif; font-weight: 400; line-height: 1.18; text-wrap: balance }
h1 { font-size: 21pt; color: #76530f; margin-bottom: 7mm }
.award .learner { font-size: 27pt; color: #1f3d36; margin-bottom: 2mm }
.blank { width: 105mm; height: 11mm; border-bottom: .3mm solid #52605b }
.award .under { font-size: 9pt; margin-bottom: 3mm }
.award .title { font-size: 38pt; color: #1f3d36; margin: 2mm 0 3mm }
.award .long { font-size: 26pt }
.award .goal { max-width: 200mm; font-size: 12.5pt; color: #26332f }
.award .many { font-size: 10.5pt }
dl { display: flex; gap: 6mm; border-top: .3mm solid #b98a2e; padding-top: 4mm }
dl div { flex: 1 }
dl div.wide { flex: 1.5 }
dt { font-size: 9pt; color: #52605b }
dd { margin: 0; font-size: 12pt; font-weight: 600; color: #1f3d36 }
dd small { display: block; font-size: 9pt; font-weight: 400; color: #7a4b00 }
.note { margin-top: 5mm; font-size: 8.5pt; color: #52605b }
.details header { display: flex; justify-content: space-between; align-items: baseline; gap: 8mm; border-bottom: .5mm solid #1f3d36; padding-bottom: 2.5mm; margin-bottom: 5mm }
h2 { white-space: nowrap; font: 400 17pt/1.2 Georgia, Cambria, "Times New Roman", serif; color: #1f3d36 }
.details header p { color: #52605b; text-align: right }
.columns { columns: 2; column-gap: 12mm }
section { break-inside: avoid; margin-bottom: 4mm }
h3 { font-size: 10.5pt; color: #1f3d36; line-height: 1.35; display: flex; justify-content: space-between; align-items: baseline; gap: 5mm }
h3 span { font-weight: 400; white-space: nowrap }
h3 span, .label { font-size: 8.5pt; color: #52605b }
.topics { margin-top: .5mm }
.label { margin-top: .8mm }
ul { padding-left: 4.5mm }
li::marker { color: #b98a2e }
.hints { margin-top: 1mm; color: #7a4b00; font-size: 9pt }
footer { break-inside: avoid; margin-top: 5mm; padding-top: 3mm; border-top: .3mm solid #b98a2e; font-size: 9pt; color: #52605b }
a { color: #1f3d36 }
@media screen { .details { max-width: 297mm; padding: 15mm 20mm } }
"""


# The picture for a post, 1200 x 627, the size LinkedIn shows in full
BANNER = """
body { width: 1200px; height: 627px; overflow: hidden; position: relative; background: radial-gradient(circle at 80% 38%, #2f5a4f, #1f3d36 55%, #19322c) }
.words { position: absolute; left: 70px; top: 0; width: 560px; height: 100%; display: flex; flex-direction: column; justify-content: center; color: #fbf8f0; z-index: 2 }
.words .from { display: flex; align-items: center; gap: 14px; font-size: 19px; font-weight: 600; margin-bottom: 40px }
.words .from svg { width: 50px; height: 50px }
.words .state { color: #f0c25a; font-size: 23px; font-weight: 600; margin-bottom: 8px }
.words h1 { color: #fbf8f0; font-size: 58px; line-height: 1.1; margin: 0 0 18px }
.words h1.long { font-size: 42px }
.words .who { font-size: 27px }
.words .count { font-size: 21px; color: #dfe8e0; margin-top: 4px }
.words .short { font-size: 15px; color: #b9c9bf; margin-top: 34px }
.sheet { position: absolute; left: 660px; top: 137px; transform-origin: 0 0; transform: rotate(4deg) scale(.455); box-shadow: 0 30px 80px #0009 }
.sheet .cover { break-after: auto }
i { position: absolute; width: 13px; height: 13px; border-radius: 3px }
.line { position: absolute; left: 0; bottom: 0; width: 100%; height: 9px; background: linear-gradient(90deg, #5fae6e 62%, #f0c25a 62%) }
"""
CONFETTI = ((600, 70, 20, "#f0c25a"), (690, 45, 60, "#5fae6e"), (800, 80, 35, "#fff4d6"), (930, 38, 10, "#f0c25a"), (1050, 85, 50, "#5fae6e"), (1150, 50, 25, "#f0c25a"),
            (625, 560, 40, "#5fae6e"), (720, 585, 15, "#f0c25a"), (870, 575, 65, "#fff4d6"), (1165, 575, 30, "#5fae6e"), (605, 330, 50, "#fff4d6"))


def text(markdown):
    """Markdown of one line as safe HTML text."""
    plain = re.sub(r"\*\*|__", "", c.plain(markdown))
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", html.escape(plain))


def work(markdown):
    """One piece of own work. Web addresses, bare or as [name](address), become links and stay exactly as written."""
    links = []

    def keep(label, address):
        links.append(f'<a href="{html.escape(address)}">{label}</a>')
        return f"\0{len(links) - 1}\0"

    def bare(found):
        address = found[0].rstrip(".,;:!?")
        while address.endswith(")") and address.count(")") > address.count("("):
            address = address[:-1].rstrip(".,;:!?")
        return keep(html.escape(address.split("://")[1]), address) + found[0][len(address):]

    line = re.sub(r"\[([^\]]+)\]\((https?://(?:[^\s()]|\([^\s()]*\))+)\)", lambda m: keep(text(m[1]), m[2]), markdown)
    line = text(re.sub(r"https?://[^\s<>\"\0]+", bare, line))
    return re.sub(r"\0(\d+)\0", lambda m: links[int(m[1])], line)


def ready(entry):
    """Claims are only shown together with where they come from. The tutor writes them after the module is passed."""
    return bool(entry.get("setting", "").strip() and (entry.get("done") or entry.get("explains")))


def active_folder():
    data = c.load_registry()
    found = [x["path"] for x in data["courses"] if x["id"] == data["active"]]
    if not found:
        raise SystemExit("No active course.")
    return Path(found[0])


def collect(folder):
    """What the record shows. Criteria, gaps and notes are never read into it, that there were hints is."""
    info = c.read_course(folder)
    progress = c.read(folder / info.get("progress", "progress.md"))
    rows, ticks = {}, []
    for raw in progress.splitlines():
        found = c.MODULE.match(c.plain(raw))
        if found:
            ticks.append((found[1], f"{found[1]} {found[2]}", c.plain(raw)[3] in "xX"))
    for nr, day, review in c.journal(progress):
        rows.setdefault(nr, []).append((day, review))
    record = info.get("record", {})
    passed = [
        {"title": name, "topics": "", "done": [], "explains": [], **record.get(nr, {}), "nr": nr,
         "last": c.iso_date(record.get(nr, {}).get("confirmed", "")),  # not the newest row: that may be a review that failed
         "open": any(review for _, review in rows.get(nr, [])[-1:]), "helped": nr in info.get("helped", {})}
        for nr, name, ticked in ticks if ticked
    ]
    days = [day for m in passed for day, _ in rows.get(m["nr"], [])]
    return info, passed, len(ticks), (min(days), max(days)) if days else None


def cover(info, w, show, passed, total, period, today):
    """The first page: who, what, how much of it, when and assessed by whom."""
    done, helped = len(passed) == total, sum(bool(m["helped"]) for m in passed)
    name, title, goal = (text(info.get(key) or "") for key in ("learner", "title", "goal"))
    who = f'<p class="learner">{name}</p>' if name else f'<div class="blank"></div><p class="under">{w["learner"]}</p>'
    count = w["count"].format(len(passed), total) + (f"<small>{w['helped'].format(helped)}</small>" if helped else "")
    facts = [
        ("", w["modules"], count),
        ("wide", w["period"], f"{show(period[0])} {w['to']} {show(period[1])}" if period else ""),
        ("", w["issued"], show(today)),
        ("", w["by"], w["tutor"]),
    ]
    names = ", ".join(text(m["title"]) for m in passed)
    about = f"{w['whole']}: {goal}" if done and goal else "" if done else f"{w['passed']}: {names}"
    many = " many" if len(about) > 220 else ""
    shown = "".join(f'<div class="{kind}"><dt>{k}</dt><dd>{v}</dd></div>' for kind, k, v in facts if v)
    return (
        f'<div class="cover"><div class="frame"><div class="brand">{LOGO}Become an Expert<span>{w["complete" if done else "partial"]}</span></div>'
        f'<div class="award"><h1>{w["name"]}</h1>{who}<p>{w["has_all" if done else "has"].format(len(passed), total)}</p>'
        f'<p class="title{" long" if len(info["title"]) > 34 else ""}">{title}</p>' + (f'<p class="goal{many}">{about}</p>' if about else "") + "</div>"
        f"<dl>{shown}</dl>"
        f'<p class="note">{w["note"]}</p></div></div>')


def details(info, w, show, passed):
    """The pages after it: every passed module with what was done and what the learner can explain, own work and how it was assessed."""
    def module(m):
        last = f'<span>{w["last"]} {show(m["last"])}</span>' if m["last"] else ""
        topics = f'<p class="topics">{w["topics"]}: {text(m["topics"])}</p>' if m["topics"] else ""
        claims = ""
        if ready(m):
            claims = f'<p class="topics">{w["setting"]}: {text(m["setting"])}</p>' + "".join(
                f'<p class="label">{w[key]}</p><ul>{"".join(f"<li>{text(x)}</li>" for x in m[key])}</ul>' for key in ("done", "explains") if m[key])
        hints = f'<p class="hints">{w["hints"]}</p>' if m["helped"] else ""
        return f"<section><h3>{text(m['title'])}{last}</h3>{topics}{claims}{hints}</section>"

    works = "".join(f"<li>{work(x)}</li>" for x in info.get("works", []))
    own = f"<section><h3>{w['works']}</h3><ul>{works}</ul></section>" if works else ""
    who = " · ".join(x for x in (text(info.get("learner") or ""), text(info["title"])) if x)
    rule = w["some" if any(m["helped"] for m in passed) else "alone"]
    waiting = sum(m["open"] for m in passed)
    later = w["open"].format(waiting, len(passed)) if waiting else ""
    return (
        f'<div class="details"><header><h2>{w["details"]}</h2><p>{who}</p></header><div class="columns">{"".join(map(module, passed))}{own}</div>'
        f"<footer><h3>{w['how']}</h3><p>{w['method']} {rule} {later} {w['limits']}</p>"
        f'<p>Become an Expert, <a href="https://{PROJECT}">{PROJECT}</a></p></footer></div>')


def wording(folder):
    """What was shown, with title and goal in the language of the record, and the labels for it."""
    info, passed, total, period = collect(folder)
    if not passed:
        raise SystemExit("No module is passed yet, so there is nothing to show.")
    info = info | {k: v for k, v in info.get("export", {}).items() if k in ("title", "goal")}
    language = c.export_language(info)
    return info, passed, total, period, language, WORDS["de" if language.lower().startswith("de") else "en"]


def build(folder, today):
    info, passed, total, period, language, w = wording(folder)
    show = w["format"].format
    page = (
        f'<!doctype html><html lang="{html.escape(language)}"><meta charset="utf-8"><title>{w["name"]}: {text(info["title"])}</title><style>{STYLE}</style>'
        f"{cover(info, w, show, passed, total, period, today)}{details(info, w, show, passed)}</html>")
    return page, f"{w['name'].lower().replace(' ', '-')}-{today}"


def award(folder, today=None):
    """After the last module: a picture and a text for a post, beside the learning record. Nothing before that."""
    info, passed, total, period, _, w = wording(folder)
    if len(passed) < total:
        return []
    today = today or date.today()
    title = text(info["title"])
    name = text(info.get("learner") or "")
    target = folder / "exports"
    target.mkdir(exist_ok=True)
    post = target / "linkedin-post.txt"
    plain = lambda markdown: html.unescape(re.sub(r"<[^>]+>", "", text(markdown)))  # noqa: E731
    topics = "\n".join(f"- {re.sub(r'^M[0-9]+ ', '', plain(m['title']))}" for m in passed)
    post.write_text(w["post"].format(plain(info["title"]), total, topics) + "\n", encoding="utf-8")
    if not media.find_browser():
        return [post]
    pieces = "".join(f'<i style="left:{x}px;top:{y}px;transform:rotate({turn}deg);background:{colour}"></i>' for x, y, turn, colour in CONFETTI)
    page = (
        f'<!doctype html><meta charset="utf-8"><style>{STYLE}{BANNER}</style><div class="words"><div class="from">{LOGO}Become an Expert</div>'
        f'<p class="state">{w["complete"]}</p><h1{" class=long" if len(info["title"]) > 34 else ""}>{title}</h1>' + (f'<p class="who">{name}</p>' if name else "") +
        f'<p class="count">{w["all"].format(total)}</p><p class="short">{w["short"]}</p></div>'
        f'<div class="sheet">{cover(info, w, w["format"].format, passed, total, period, today)}</div>{pieces}<div class="line"></div>')
    banner = target / "course-completed.png"
    with tempfile.TemporaryDirectory(prefix="course-export-") as temporary, media.Browser(1200, 627, 2) as browser:
        source = Path(temporary) / "banner.html"
        source.write_text(page, encoding="utf-8")
        browser.open(source)
        banner.write_bytes(browser.picture())
    return [banner, post]


def show_file(file):
    if sys.platform == "win32":
        os.startfile(file)
    else:
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(file)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def export(folder, today=None):
    page, name = build(folder, today or date.today())
    target = folder / "exports" / f"{name}.pdf"
    target.parent.mkdir(exist_ok=True)
    if not media.find_browser():
        target = target.with_suffix(".html")
        target.write_text(page, encoding="utf-8")
        return target
    with tempfile.TemporaryDirectory(prefix="course-export-") as temporary, media.Browser(1123, 794) as browser:
        source = Path(temporary) / "record.html"
        source.write_text(page, encoding="utf-8")
        browser.open(source)
        pdf = browser.call("Page.printToPDF", printBackground=True, preferCSSPageSize=True)["data"]
    try:
        target.write_bytes(base64.b64decode(pdf))
    except PermissionError:
        raise SystemExit(f"Close {target.name} first, it is open in another program.") from None
    return target


def main(arguments):
    sys.stdout.reconfigure(encoding="utf-8")
    wants_open = "--open" in arguments
    wants_share = "--share" in arguments
    rest = [a for a in arguments if a not in ("--open", "--share")]
    if len(rest) > 1 or any(a.startswith("-") for a in rest):
        print(__doc__)
        return 2
    try:
        folder = Path(rest[0]).expanduser().resolve() if rest else active_folder()
        file = export(folder)
        extras = award(folder)
    except c.Unusable as error:
        raise SystemExit(str(error)) from None
    for written in [file, *extras]:
        print(f"Written: {written}")
    if extras:
        print("Course completed.")
    bare = [m["nr"] for m in collect(folder)[1] if not ready(m)]
    if bare:
        print(f"Shown without practice and knowledge: {', '.join(bare)}. Write setting, confirmed and done or explains under record in course.json")
    if wants_open:
        show_file(file)
    if wants_share:
        if not extras:
            raise SystemExit("The picture and text for a post come with the last passed module.")
        show_file(file.parent)
        webbrowser.open(LINKEDIN)  # nothing is sent along: the learner adds picture and text and posts it
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

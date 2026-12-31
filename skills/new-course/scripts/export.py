"""Writes a learning record: what the learner has shown so far.

    python export.py [--open] [course folder]      without a folder: the active course

The first page looks like a certificate, the pages after it list the passed modules,
their criteria and what was only done with hints (`helped` in course.json). Gaps,
failed attempts, points and notes stay out. Without `learner` in course.json there is
a line to write the name on. The result is a PDF in the course folder under exports/,
or a web page if there is no Edge, Chrome or Chromium. Nothing is sent anywhere.
"""

import base64
import html
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

import course as c
import media

WORDS = {
    "en": {
        "name": "Learning record", "partial": "Interim record", "complete": "Course completed", "learner": "Name",
        "has": "has passed {} of {} modules of the course", "has_all": "has passed all {1} modules of the course",
        "modules": "Modules passed", "count": "{} of {}", "helped": "{} partly with hints", "period": "Period", "to": "to",
        "issued": "Issued", "by": "Assessed by", "tutor": "AI tutor", "format": "{:%Y-%m-%d}",
        "details": "Modules and criteria", "when": "Passed when", "last": "last checked", "hints": "With hints, not yet shown alone",
        "works": "Own work", "how": "How this was assessed",
        "method": "Every module has fixed pass criteria. An AI tutor checked them with the learner, using exercises, questions and work results.",
        "alone": "All criteria listed here were met without help.",
        "some": "The criteria were met without help, except where hints are named.",
        "limits": "The learner created this record on their own computer. Nobody supervised the assessment or checked the learner's identity.",
        "note": "Self-directed study, assessed by an AI tutor. This is not a recognised certificate.",
    },
    "de": {
        "name": "Lernnachweis", "partial": "Zwischenstand", "complete": "Kurs abgeschlossen", "learner": "Name",
        "has": "hat {} von {} Modulen bestanden im Kurs", "has_all": "hat alle {1} Module bestanden im Kurs",
        "modules": "Bestandene Module", "count": "{} von {}", "helped": "{} teils mit Hinweisen", "period": "Zeitraum", "to": "bis",
        "issued": "Ausgestellt am", "by": "Geprüft durch", "tutor": "KI-Tutor", "format": "{:%d.%m.%Y}",
        "details": "Module und Kriterien", "when": "Bestanden, wenn", "last": "zuletzt geprüft", "hints": "Mit Hinweisen, noch nicht allein gezeigt",
        "works": "Eigene Arbeiten", "how": "So wurde geprüft",
        "method": "Jedes Modul hat feste Kriterien. Ein KI-Tutor hat sie mit Übungen, Fragen und Arbeitsergebnissen geprüft.",
        "alone": "Alle hier genannten Kriterien waren ohne Hilfe erfüllt.",
        "some": "Die Kriterien waren ohne Hilfe erfüllt, außer wo Hinweise genannt sind.",
        "limits": "Der Nachweis wurde auf dem eigenen Computer der lernenden Person erstellt. Prüfungsaufsicht und Identitätsprüfung gab es nicht.",
        "note": "Selbstständig gelernt, geprüft von einem KI-Tutor. Dies ist kein anerkanntes Zertifikat.",
    },
}

PROJECT = "github.com/nicoflbr/Become-An-Expert"

# The plugin's own logo, see docs/images/logo.svg
LOGO = (
    '<svg viewBox="0 0 128 128" aria-hidden="true"><rect width="128" height="128" rx="28" fill="#1f3d36"/><g fill="#5fae6e">'
    '<rect x="24" y="82" width="20" height="22" rx="4"/><rect x="54" y="62" width="20" height="42" rx="4"/></g>'
    '<rect x="84" y="42" width="20" height="62" rx="4" fill="#f0c25a"/><path d="M94 8l5.3 10.7 11.8 1.7-8.5 8.3 2 11.8L94 35l-10.6 5.5 '
    '2-11.8-8.5-8.3 11.8-1.7z" fill="#fff4d6"/></svg>'
)

STYLE = """
@page { size: A4 landscape; margin: 15mm 20mm }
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
section { break-inside: avoid; margin-bottom: 5mm }
h3 { font-size: 10.5pt; color: #1f3d36; line-height: 1.35 }
.last, .when { font-size: 8.5pt; color: #52605b }
ul { padding-left: 4.5mm }
li::marker { color: #b98a2e }
.hints { margin-top: 1mm; padding-left: 4.5mm; color: #7a4b00; font-size: 9pt }
footer { break-inside: avoid; margin-top: 5mm; padding-top: 3mm; border-top: .3mm solid #b98a2e; font-size: 9pt; color: #52605b }
footer a { color: #1f3d36 }
@media screen { .details { max-width: 297mm; padding: 15mm 20mm } }
"""


def text(markdown):
    """Markdown of one line as safe HTML text."""
    plain = re.sub(r"\*\*|__", "", c.plain(markdown))
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", html.escape(plain))


def active_folder():
    data = c.load_registry()
    found = [x["path"] for x in data["courses"] if x["id"] == data["active"]]
    if not found:
        raise SystemExit("No active course.")
    return Path(found[0])


def criteria(page):
    """The pass criteria of a module page, continued lines joined."""
    items = []
    for line in (c.section(c.read(page), "pass") or "").splitlines():
        if line.startswith("- "):
            items.append(line[2:])
        elif items and line.startswith("  ") and line.strip():
            items[-1] += " " + line.strip()
    return [text(i.rstrip(" ,;.")) for i in items]


def collect(folder):
    """What the record shows. Gaps and notes are never read into it, hints are."""
    info = c.read_course(folder)
    progress = c.read(folder / info.get("progress", "progress.md"))
    checked, ticks = {}, []
    for raw in progress.splitlines():
        found = c.MODULE.match(c.plain(raw))
        if found:
            ticks.append((found[1], f"{found[1]} {found[2]}", c.plain(raw)[3] in "xX"))
    for nr, day, _ in c.journal(progress):
        checked.setdefault(nr, []).append(day)
    pages = {p.stem.split(" ")[0]: p for p in (folder / info.get("modules", "modules")).glob("M*.md")}
    passed = [
        {"name": name, "last": max(checked.get(nr, []), default=None), "criteria": criteria(pages[nr]) if nr in pages else [],
         "helped": info.get("helped", {}).get(nr)}
        for nr, name, ticked in ticks if ticked
    ]
    days = [d for some in checked.values() for d in some]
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
    shown = "".join(f'<div class="{kind}"><dt>{k}</dt><dd>{v}</dd></div>' for kind, k, v in facts if v)
    return (
        f'<div class="cover"><div class="frame"><div class="brand">{LOGO}Become an Expert<span>{w["complete" if done else "partial"]}</span></div>'
        f'<div class="award"><h1>{w["name"]}</h1>{who}<p>{w["has_all" if done else "has"].format(len(passed), total)}</p>'
        f'<p class="title{" long" if len(info["title"]) > 34 else ""}">{title}</p>' + (f'<p class="goal">{goal}</p>' if goal else "") + "</div>"
        f"<dl>{shown}</dl>"
        f'<p class="note">{w["note"]}</p></div></div>')


def details(info, w, show, passed):
    """The pages after it: every passed module with its criteria, own work and how it was assessed."""
    def module(m):
        last = f'<p class="last">{w["last"]} {show(m["last"])}</p>' if m["last"] else ""
        shown = f'<p class="when">{w["when"]}</p><ul>{"".join(f"<li>{x}</li>" for x in m["criteria"])}</ul>' if m["criteria"] else ""
        hints = f'<p class="hints">{w["hints"]}: {text(m["helped"])}</p>' if m["helped"] else ""
        return f"<section><h3>{text(m['name'])}</h3>{last}{shown}{hints}</section>"

    works = "".join(f"<li>{text(x)}</li>" for x in info.get("works", []))
    own = f"<section><h3>{w['works']}</h3><ul>{works}</ul></section>" if works else ""
    who = " · ".join(x for x in (text(info.get("learner") or ""), text(info["title"])) if x)
    rule = w["some" if any(m["helped"] for m in passed) else "alone"]
    return (
        f'<div class="details"><header><h2>{w["details"]}</h2><p>{who}</p></header><div class="columns">{"".join(map(module, passed))}{own}</div>'
        f"<footer><h3>{w['how']}</h3><p>{w['method']} {rule} {w['limits']}</p>"
        f'<p>Become an Expert, <a href="https://{PROJECT}">{PROJECT}</a></p></footer></div>')


def build(folder, today):
    info, passed, total, period = collect(folder)
    if not passed:
        raise SystemExit("No module is passed yet, so there is nothing to show.")
    language = str(info.get("language", "en"))
    w = WORDS["de" if language.lower().startswith("de") else "en"]
    show = w["format"].format
    page = (
        f'<!doctype html><html lang="{html.escape(language)}"><meta charset="utf-8"><title>{w["name"]}: {text(info["title"])}</title><style>{STYLE}</style>'
        f"{cover(info, w, show, passed, total, period, today)}{details(info, w, show, passed)}</html>")
    return page, f"{w['name'].lower().replace(' ', '-')}-{today}"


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
    rest = [a for a in arguments if a != "--open"]
    if len(rest) > 1 or any(a.startswith("-") for a in rest):
        print(__doc__)
        return 2
    try:
        file = export(Path(rest[0]).expanduser().resolve() if rest else active_folder())
    except c.Unusable as error:
        raise SystemExit(str(error)) from None
    print(f"Written: {file}")
    if wants_open:
        show_file(file)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

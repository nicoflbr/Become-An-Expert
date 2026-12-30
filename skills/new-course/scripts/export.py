"""Writes a learning record: what the learner has shown so far.

    python export.py [--open] [course folder]      without a folder: the active course

It holds passed modules, their criteria and what was only done with hints
(`helped` in course.json). Gaps, failed attempts, points and notes stay out. The result is a PDF in the course folder under exports/, or a
web page if there is no Edge, Chrome or Chromium. Nothing is sent anywhere.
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
        "name": "Learning record", "passed": "{} of {} modules passed", "period": "Period", "to": "to", "as_of": "As of", "learner": "Learner",
        "goal": "Goal", "shown": "Shown without help", "last": "last checked", "works": "Own work", "format": "{:%Y-%m-%d}",
        "note": "Self-directed study, assessed by an AI tutor. This is not a recognised certificate. "
                "A module counts as passed only when every criterion was met without help.",
        "some": "Shown so far", "hints": "With hints, not yet shown alone",
        "some_note": "Self-directed study, assessed by an AI tutor. This is not a recognised certificate. "
                     "The criteria were met without help, except where hints are named.",
    },
    "de": {
        "name": "Lernnachweis", "passed": "{} von {} Modulen bestanden", "period": "Zeitraum", "to": "bis", "as_of": "Stand", "learner": "Name",
        "goal": "Ziel", "shown": "Ohne Hilfe gezeigt", "last": "zuletzt geprüft", "works": "Eigene Arbeiten", "format": "{:%d.%m.%Y}",
        "note": "Selbstständig gelernt, geprüft von einem KI-Tutor. Dies ist kein anerkanntes Zertifikat. "
                "Ein Modul gilt nur als bestanden, wenn alle Kriterien ohne Hilfe erfüllt waren.",
        "some": "Bisher gezeigt", "hints": "Mit Hinweisen, noch nicht allein gezeigt",
        "some_note": "Selbstständig gelernt, geprüft von einem KI-Tutor. Dies ist kein anerkanntes Zertifikat. "
                     "Die Kriterien waren ohne Hilfe erfüllt, außer wo Hinweise genannt sind.",
    },
}

STYLE = """
@page { size: A4; margin: 18mm 18mm 16mm }
* { box-sizing: border-box; margin: 0 }
body { font: 10.5pt/1.5 "Segoe UI", system-ui, "Helvetica Neue", Arial, sans-serif; color: #1f2933; max-width: 174mm; margin: auto }
header { border-bottom: 2px solid #26744f; padding-bottom: 5mm; margin-bottom: 6mm }
header p { color: #26744f; font-weight: 600 }
h1 { font-size: 23pt; line-height: 1.2; margin: 1mm 0 3mm }
dl { display: grid; grid-template-columns: max-content 1fr; gap: 1mm 6mm }
dt { color: #5b6672 }
dd { margin: 0 }
.bar { height: 2.5mm; border-radius: 2mm; background: #dfe3e0; margin-top: 4mm; overflow: hidden; print-color-adjust: exact }
.bar div { height: 100%; background: #3f8f50; print-color-adjust: exact }
h2 { font-size: 13pt; margin: 6mm 0 2mm }
section { break-inside: avoid; margin-bottom: 4.5mm }
h3 { font-size: 11pt; display: flex; justify-content: space-between; gap: 6mm }
h3 span { font-weight: 400; color: #5b6672; font-size: 9pt; white-space: nowrap }
ul { padding-left: 5mm }
section p { color: #7a4b00; font-size: 9.5pt }
footer { margin-top: 8mm; padding-top: 3mm; border-top: 1px solid #cfd5d1; color: #5b6672; font-size: 9pt; break-inside: avoid }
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


def build(folder, today):
    info, passed, total, period = collect(folder)
    if not passed:
        raise SystemExit("No module is passed yet, so there is nothing to show.")
    language = str(info.get("language", "en"))
    w = WORDS["de" if language.lower().startswith("de") else "en"]
    show = w["format"].format
    facts = [
        (w["learner"], text(info.get("learner") or "")),
        (w["goal"], text(info.get("goal") or "")),
        (w["period"], f"{show(period[0])} {w['to']} {show(period[1])}" if period else ""),
        (w["as_of"], f"{show(today)}, {w['passed'].format(len(passed), total)}"),
    ]
    modules = "".join(
        f"<section><h3>{text(m['name'])}<span>{w['last'] + ' ' + show(m['last']) if m['last'] else ''}</span></h3>"
        f"<ul>{''.join(f'<li>{x}</li>' for x in m['criteria'])}</ul>"
        + (f"<p>{w['hints']}: {text(m['helped'])}</p>" if m["helped"] else "") + "</section>" for m in passed)
    hints = any(m["helped"] for m in passed)
    works = "".join(f"<li>{text(x)}</li>" for x in info.get("works", []))
    own = f"<h2>{w['works']}</h2><ul>{works}</ul>" if works else ""
    page = (
        f'<!doctype html><html lang="{html.escape(language)}"><meta charset="utf-8"><title>{w["name"]}: {text(info["title"])}</title><style>{STYLE}</style>'
        f"<header><p>{w['name']}</p><h1>{text(info['title'])}</h1><dl>{''.join(f'<dt>{k}</dt><dd>{v}</dd>' for k, v in facts if v)}</dl>"
        f'<div class="bar"><div style="width:{100 * len(passed) / total:.0f}%"></div></div></header>'
        f"<h2>{w['some' if hints else 'shown']}</h2>{modules}{own}<footer>{w['some_note' if hints else 'note']}</footer></html>")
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
    with tempfile.TemporaryDirectory(prefix="course-export-") as temporary, media.Browser(800, 1100) as browser:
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

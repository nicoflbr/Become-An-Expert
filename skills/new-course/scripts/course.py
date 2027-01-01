"""Checks a course folder and makes it known to the panel and the tutor.

    python course.py check <course folder>      structure and evidence, offline
    python course.py sources <course folder> [M07]   opens every source and looks for the quoted wording
    python course.py labs <course folder> [M07]      runs the tests named in course.json in a copy of the lab
    python course.py show <url> <words>          what a page says around these words, to quote it
    python course.py skills <course folder>      which skills the learner has shown and kept
    python course.py register <course folder> [--without-second-check]
    python course.py use <id>
    python course.py list
    python course.py menu                       what can be learned now, in every registered course

`register` runs all three checks first and refuses a course that fails, or that
no fresh reader has read. `labs` runs commands from course.json, so use it and
`register` only on courses you trust. Standard library only. The only file it writes is ~/.become-an-expert/courses.json.
"""

import html
import http.client
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unicodedata
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from urllib.parse import quote as percent
from urllib.parse import unquote, urlsplit

REQUIRED = ("goal", "practice", "pass", "sources")
SYNCED = ("onedrive", "dropbox", "icloud", "google drive")
MODULE = re.compile(r"^- \[[ xX]\] (M\d+) (.+)$")
WIKI = re.compile(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]")
LINK = re.compile(r"\[([^\]]*)\]\((<[^>]*>|[^)\s]*)\)")
# With < > around it, or bare with balanced brackets, as in .../wiki/Null_(SQL)
URL = re.compile(r"\]\(<?(https?://(?:[^()<>\s]|\([^()<>\s]*\))+)>?\)")
CODE = re.compile(r"```.*?```|`[^`\n]*`", re.S)
MATH = re.compile(r"\$\$.*?\$\$|\$[^$\n]+\$", re.S)
# Scripts written without spaces: every character counts as a word.
UNSPACED = "\u0e00-\u0eff\u1000-\u109f\u1780-\u17ff\u3040-\u30ff\u3400-\u9fff"
WORD = re.compile(rf"(?:(?<!\w)[-\u2212])?\d+(?:[.,:]\d+)*|[{UNSPACED}]|[^\W\d_{UNSPACED}]+")
PAGE_SECONDS, PAGE_BYTES, RETRY_SECONDS = 45, 30_000_000, 4
VIDEO_SITES = {"youtube.com", "m.youtube.com", "youtu.be", "youtube-nocookie.com"}
KEPT_DAYS = 28  # the first reviews run over 2 days, 1 week and 1 month
LONG_DAYS = 45  # a longer wait is one of the late checks after 3 and 9 months
LATE_DAYS = 180  # shorter than this, and the check after 9 months is still to come
LEVEL = re.compile(r"\b(expert\w*|proficien\w*|professional\w*|profi|senior|years of experience|jahre erfahrung)\b", re.I)
FRESH_DAYS = 90  # older evidence is checked again before a module is taught
SECOND = re.compile(r"<!--\s*course:second-check\b(.*?)-->", re.S)
LAB_SECONDS = 120
# Never copied: large, or likely to hold secrets.
NOT_COPIED = (".git", ".venv", "node_modules", "__pycache__", ".terraform", ".env*", "*.tfstate*", "*.tfvars*", "*.pem", "*.key")


class Unusable(Exception):
    """A file that cannot be read at all, with a sentence for the author."""


def registry_file():
    return Path.home() / ".become-an-expert" / "courses.json"


def plain(line):
    line = WIKI.sub(lambda m: m.group(2) or m.group(1), line)
    return LINK.sub(r"\1", line).strip()


def page_name(line):
    """The page a list entry points to. The label may be shorter than the name."""
    if found := WIKI.search(line):
        return found[1].split("#")[0].strip().split("/")[-1].removesuffix(".md")
    if found := LINK.search(line):
        return unquote(found[2].strip("<>").split("#")[0]).split("/")[-1].removesuffix(".md")
    return ""


def iso_date(text):
    """Reads 2027-01-06 or 06.01.2027. None if it is not a real date."""
    found = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", text)
    parts = found.groups() if found else None
    if not parts:
        found = re.fullmatch(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", text)
        parts = found.groups()[::-1] if found else None
    try:
        return date(*map(int, parts)) if parts else None
    except ValueError:
        return None


def read(path):
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        raise Unusable(f"{path.name}: is not saved as UTF-8") from None
    except OSError as error:
        raise Unusable(f"{path.name}: {error.strerror or error}") from None


def read_course(folder):
    try:
        course = json.loads(read(folder / "course.json"))
    except ValueError as error:
        raise Unusable(f"course.json: {error}") from None
    if not isinstance(course, dict):
        raise Unusable("course.json: must be an object in { }")
    for key in ("id", "title", "language", "goal", "progress", "modules", "evidence", "lab"):
        if key in course and not isinstance(course[key], str):
            raise Unusable(f"course.json: {key} must be text")
    for key in ("levels", "built", "planned"):
        if key in course and not (isinstance(course[key], list) and all(isinstance(x, str) for x in course[key])):
            raise Unusable(f"course.json: {key} must be a list of texts")
    helped = course.get("helped", {})
    if not (isinstance(helped, dict) and all(isinstance(x, str) and x.strip() for x in helped.values())):
        raise Unusable('course.json: helped must be like {"M01": "what was done with hints"}')
    record = course.get("record", {})
    if not (isinstance(record, dict) and all(
        isinstance(x, dict) and all(isinstance(x.get(k, ""), str) for k in ("title", "topics", "setting", "confirmed"))
        and all(x[k].strip() for k in ("title", "setting") if k in x)
        and all(isinstance(x.get(k, []), list) and all(isinstance(a, str) and a.strip() for a in x.get(k, [])) for k in ("done", "explains"))
        for x in record.values())):
        raise Unusable('course.json: record must be like {"M01": {"topics": "Filters", "setting": "local database", "confirmed": "2027-01-06", "done": ["Repaired a query"], "explains": ["Why rows go missing"]}}')
    outside = course.get("export", {})
    if not (isinstance(outside, dict) and all(isinstance(x, str) and x.strip() for x in outside.values())):
        raise Unusable('course.json: export must be like {"language": "en", "title": "Baking bread", "goal": "Bake a loaf without a recipe"}')
    tests = course.get("tests", {})
    if not (isinstance(tests, dict) and all(
        isinstance(x, dict) and isinstance(x.get("run"), list) and x["run"] and all(isinstance(a, str) for a in x["run"])
        and all(isinstance(x.get(k, ""), str) and ".." not in Path(x.get(k, "")).parts and not Path(x.get(k, "")).is_absolute()
                for k in ("folder", "solution")) for x in tests.values())):
        raise Unusable('course.json: tests must be like {"M01": {"folder": "01-name", "run": ["python", "-m", "unittest"], "solution": "solution"}}')
    skills = course.get("skills", [])
    if not (isinstance(skills, list) and all(
        isinstance(s, dict) and isinstance(s.get("name"), str) and s["name"].strip()
        and isinstance(s.get("modules"), list) and s["modules"] and all(isinstance(m, str) for m in s["modules"])
        and isinstance(s.get("offered", False), bool) for s in skills)):
        raise Unusable('course.json: skills must be a list of {"name": "...", "modules": ["M01"]}')
    return course


def export_language(course):
    """The learning record is in English, whatever language the course has, unless the learner wants another one."""
    return course.get("export", {}).get("language", "en")


def section(text, marker):
    """The text between one course marker and the next."""
    parts = re.split(r"<!--\s*course:([a-z]+)\s*-->", text)
    return next((body for name, body in zip(parts[1::2], parts[2::2]) if name == marker), None)


def pass_criteria(text):
    """[(box, words)]: the box holds a blank or an x, and is None in courses made before criteria had one."""
    found = re.findall(r"^- *(?:\[([ xX])\](?: +|$))?(.*)$", section(text, "pass") or "", re.M)
    return [(box.lower() or None, words.strip()) for box, words in found]


def lab_path(folder, course):
    lab = course.get("lab") or ""
    return (folder / lab).resolve() if lab else None


def journal(text):
    """Readable journal rows as (module number, date, date of the next review or None)."""
    for raw in text.splitlines():
        cells = [plain(c) for c in re.split(r"(?<!\\)\|", raw)[1:-1]]
        number = re.match(r"M\d+", cells[1]) if len(cells) == 5 else None
        if number and (day := iso_date(cells[0])):
            yield number.group(), day, iso_date(cells[4])


def sessions(text):
    """Journal rows per module, oldest first as written: {number: [(date, date of the next review or None)]}."""
    rows = {}
    for nr, day, again in journal(text):
        rows.setdefault(nr, []).append((day, again))
    return rows


def known_for(rows):
    """Days between the first and the last session on a module."""
    days = [day for day, _ in rows]
    return (max(days) - min(days)).days if days else 0


def open_review(rows):
    """Date of the review that still has to show whether a module stayed, or None. The newest row counts.

    Once it was known for a month, the late checks only keep it fresh. After a forgotten one the
    intervals start again, so the short wait makes the module open once more.
    """
    day, again = rows[-1] if rows else (None, None)
    late = again and known_for(rows) >= KEPT_DAYS and (again - day).days >= LONG_DAYS
    return None if late else again


def skill_states(folder):
    """Returns (name, modules, what is missing, already offered) for every skill of the course.

    A skill is ready when each of its modules is passed, has no open review, and
    was still known at least KEPT_DAYS after the first session on it.
    """
    course = read_course(folder)
    text = read(folder / course.get("progress", "progress.md"))
    passed = {m[1] for line in text.splitlines() if (m := MODULE.match(plain(line))) and plain(line)[3] in "xX"}
    rows = sessions(text)
    states = []
    for skill in course.get("skills", []):
        missing = []
        for nr in skill["modules"]:
            if nr not in passed:
                missing.append(f"{nr} is not passed")
            elif nr in course.get("helped", {}):
                missing.append(f"{nr} was partly done with hints: {course['helped'][nr]}")
            elif again := open_review(rows.get(nr, [])):
                missing.append(f"{nr} has a review on {again}")
            elif known_for(rows.get(nr, [])) < KEPT_DAYS:
                missing.append(f"{nr} was not checked again after {KEPT_DAYS} days")
        states.append((skill["name"], skill["modules"], missing, skill.get("offered", False)))
    return states


def check_progress(text, problems, hints):
    """Returns (modules as {number: name of the page}, numbers of the passed ones)."""
    modules, following, learned, passed, last = {}, None, [], [], {}
    for raw in text.splitlines():
        line = plain(raw)
        found = MODULE.match(line)
        if found:
            nr, name = found.groups()
            if nr in modules:
                problems.append(f"progress: {nr} appears twice")
            modules[nr] = page_name(raw) or f"{nr} {name}"
            if line[3] in "xX":
                passed.append(nr)
        elif re.match(r"^\s*[-*+]\s*\[[^\]]{0,2}\]\s*\[{0,2}M\d+\b", raw):
            problems.append(f"progress: not readable as a module, write `- [ ] ` or `- [x] `: {raw.strip()[:60]}")
        lead = re.match(r"^\*\*[^*]+:\*\*\s*(.+)$", line)
        if lead and following is None:
            number = re.search(r"M\d+", lead.group(1))
            following = number.group() if number else None
        cells = [plain(c) for c in re.split(r"(?<!\\)\|", raw)[1:-1]]
        if len(cells) > 1 and re.match(r"M\d+", cells[1]):
            learned.append(re.match(r"M\d+", cells[1]).group())
            if len(cells) != 5:
                problems.append(f"progress: journal row needs 5 columns, has {len(cells)}: {raw[:60]}")
            elif not iso_date(cells[0]) or (cells[4] and not iso_date(cells[4])):
                problems.append(f"progress: journal row with an unreadable date: {raw[:60]}")
            else:
                last[learned[-1]] = cells
    if not modules:
        problems.append("progress: no modules found")
    for nr in dict.fromkeys(learned):
        if nr not in modules:
            problems.append(f"progress: the journal names {nr}, which does not exist")
    if following and following not in modules:
        problems.append(f"progress: next module {following} does not exist")
    if not following and re.search(r"^- \[ \] \[{1,2}M\d+ ", text, re.M):
        problems.append("progress: no line names the next module")
    if following in passed and len(passed) < len(modules):
        problems.append(f"progress: next module {following} is already passed")
    rows = sessions(text)
    for nr in passed:
        if nr not in rows:
            problems.append(f"progress: {nr} is ticked, but the journal has no row for it")
        elif nr in last and not last[nr][4]:
            if last[nr][3]:
                hints.append(f"{nr} is passed and has a gap in its newest journal row, but no review date")
            elif known_for(rows[nr]) < KEPT_DAYS:
                hints.append(f"{nr} is passed, but has no review date before {KEPT_DAYS} days are over")
            elif known_for(rows[nr]) < LATE_DAYS:
                hints.append(f"{nr} was kept for a month, but has no date for the late checks after 3 and 9 months")
    return modules, passed


def evidence_rows(text):
    """Rows of the evidence table: module, claim, evidence, wording or result, checked."""
    def split(line):
        return [c.strip() for c in re.split(r"(?<!\\)\|", line)[1:-1]]

    def rule(line):
        return bool(re.fullmatch(r"[\s|:-]*-[\s|:-]*", line)) and "|" in line

    lines = text.splitlines()
    for raw, after in zip(lines, [*lines[1:], ""]):
        if raw.lstrip().startswith("|") and not rule(raw) and not rule(after):
            yield raw, split(raw.strip())


def checked_on(cell):
    """Reads `2027-01-06` or `2027-01-06 by hand`. Returns (date, read by a person)."""
    day, _, rest = cell.partition(" ")
    return (iso_date(day), bool(rest)) if rest.strip() in ("", "by hand") else (None, False)


def site(url):
    return (urlsplit(url).hostname or "").removeprefix("www.")


def wordings(cell):
    return [w.strip(" \"'“”„«»") for w in re.split(r"<br\s*/?>", cell) if w.strip()]


def second_checks(text, problems):
    """Reads `<!-- course:second-check 2026-12-30 M01-M04 M07 open=0 -->` as {module: open findings}."""
    done = {}
    for found in SECOND.finditer(text):
        parts = re.fullmatch(r"\s*(\S+)((?:\s+M\d+(?:-M\d+)?)+)\s+open=(\d+)\s*", found[1])
        day = iso_date(parts[1]) if parts else None
        if not day or day > date.today():
            problems.append(f"evidence: unreadable second check, write `<!-- course:second-check 2026-12-30 M01-M04 open=0 -->`: {found[0][:80]}")
            continue
        for first, end in re.findall(r"M(\d+)(?:-M(\d+))?", parts[2]):
            for number in range(int(first), int(end or first) + 1):
                done[f"M{number:0{len(first)}}"] = int(parts[3])
    return done


def unread(folder):
    """What stands against handing the course over: modules no fresh reader has read, and open findings."""
    course = read_course(folder)
    file = folder / course.get("evidence", "evidence.md")
    modules, _ = check_progress(read(folder / course.get("progress", "progress.md")), [], [])
    done = second_checks(read(file) if file.is_file() else "", [])
    missing = [nr for nr in modules if nr not in done and nr not in course.get("planned", [])]
    still = [nr for nr, count in done.items() if count and nr in modules]
    return ([f"no second check by a fresh reader: {', '.join(missing)}"] if missing else []) + (
        [f"the second check left findings open: {', '.join(still)}"] if still else [])


def oldest(folder, course):
    """The oldest day on which evidence or a source of a module was checked, as {module: date}."""
    file, days = folder / course.get("evidence", "evidence.md"), {}
    for _, cells in evidence_rows(read(file)) if file.is_file() else ():
        found = re.match(r"M\d+", plain(cells[0])) if len(cells) == 5 else None
        when = checked_on(cells[4])[0] if found else None
        if when:
            days[found[0]] = min(when, days.get(found[0], when))
    for page in (folder / course.get("modules", "modules")).glob("M*.md"):
        nr = re.match(r"M\d*", page.stem)[0]
        for day in re.findall(r"\d{4}-\d{2}-\d{2}", URL.sub("", section(read(page), "sources") or "")):
            if when := iso_date(day):
                days[nr] = min(when, days.get(nr, when))
    return days


def check_evidence(folder, course, modules, planned, problems, hints):
    file = folder / course.get("evidence", "evidence.md")
    if not file.is_file():
        problems.append(f"{file.name} is missing: no claim is taught without evidence")
        return
    count, seen, risky = dict.fromkeys(modules, 0), set(), 0
    second_checks(read(file), problems)
    for raw, cells in evidence_rows(read(file)):
        where = f"evidence: {raw[:70]}"
        if len(cells) != 5:
            problems.append(f"{where}: needs 5 columns, has {len(cells)}")
            continue
        module, claim, evidence, wording, checked = cells
        found = re.match(r"M\d+", plain(module))
        nr = found.group() if found else None
        if not nr and module != "-":
            problems.append(f"{where}: starts with no module number, or - for the whole course")
        elif nr and nr not in modules:
            problems.append(f"{where}: module does not exist")
        elif nr and (same := (nr, *words(claim))) in seen:
            problems.append(f"{where}: the same claim stands there twice")
        elif nr:
            seen.add(same)
            count[nr] += 1
        links, ran = URL.findall(evidence), bool(re.search(r"`[^`]+`", evidence))
        quotes = wordings(wording)
        when, _ = checked_on(checked)
        if not claim.strip("! "):
            problems.append(f"{where}: no claim")
        if not links and not ran:
            problems.append(f"{where}: needs a link or the `command` that proves it")
        if not when or when > date.today():
            problems.append(f"{where}: no valid date checked")
        if len(quotes) < max(len(links), 1):
            problems.append(f"{where}: needs the wording at each source, or the result of the command")
        for quote in quotes[: len(links)]:
            if len(words(quote)) < 3 or len(quote.split()) > 15:
                problems.append(f"{where}: quote a phrase of 3 to 15 words: {quote[:40]}")
        risky += claim.startswith("!")
        if claim.startswith("!") and len({site(u) for u in links}) + ran < 2:
            problems.append(f"{where}: a risky claim needs two independent proofs")
        elif claim.startswith("!") and not ran and len({tuple(words(q)) for q in quotes[: len(links)]}) < 2:
            problems.append(f"{where}: the same text on two sites is one proof, add one by another author")
    if len(seen) >= 10 and not risky:
        hints.append("no claim is marked with ! as risky. Is there really none about health, law, money, safety or data loss?")
    for nr, rows in count.items():
        if rows < 3 and nr not in planned:
            problems.append(f"evidence: {nr} has {rows} proven claims, needs at least 3")


def words(text):
    """The words and numbers of a text. Spelling counts, punctuation and line breaks do not."""
    text = unicodedata.normalize("NFC", text).replace("\u00ad", "")
    text = re.sub(r"\[\s*(?:\d{1,3}|[a-z])\s*\]", " ", text)  # footnote markers
    return WORD.findall(text.casefold())


def page_text(source):
    source = re.sub(r"<!--.*?-->", " ", source, flags=re.S)
    source = re.sub(r"<(script|style)\b.*?</\1>", " ", source, flags=re.S | re.I)
    source = re.sub(r"</?(?:b|i|u|em|strong|mark|font|wbr)\b[^>]*>", "", source, flags=re.I)  # may stand inside a word
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", source))).strip()


def fetch(url):
    """Returns (text, trouble). Trouble 'gone' or 'no such site' means the source does not exist."""
    until, data = time.monotonic() + PAGE_SECONDS, bytearray()
    try:
        if site(url) in VIDEO_SITES:
            return "", "is a video"  # YouTube forbids automated access, and its page does not hold what is said
        # Letters such as ö are allowed in a page, but not in a request.
        request = urllib.request.Request(percent(url, safe="%/:=&?~#+!$,;'@()*[]"), headers={"User-Agent": "Mozilla/5.0 (compatible; course-check)"})
        with urllib.request.urlopen(request, timeout=20) as answer:
            kind = answer.headers.get_content_type()
            if not kind.startswith("text/") and "html" not in kind:
                return "", f"is {kind}"
            while part := answer.read1(65536):
                data += part
                if time.monotonic() > until:
                    return "", "took too long"
                if len(data) > PAGE_BYTES:
                    return "", "is too large"
            charset = answer.headers.get_content_charset()
        named = re.search(rb"<meta[^>]+charset=[\"']?([\w-]+)", data[:4096], re.I)
        text = data.decode(charset or (named.group(1).decode() if named else "utf-8"), "replace")
    except urllib.error.HTTPError as error:
        return "", "gone" if error.code in (404, 410) else f"answered {error.code}"
    except (OSError, ValueError, LookupError, http.client.HTTPException) as error:
        missing = isinstance(getattr(error, "reason", None), socket.gaierror)
        return "", "no such site" if missing else f"could not be opened: {error}"
    text = page_text(text)
    return (text, "") if len(text) > 300 else ("", "shows no text without a browser")


def fetch_all(urls):
    """Opens all pages at once, then asks busy sites again, one after the other."""
    with ThreadPoolExecutor(8) as pool:
        results = dict(zip(urls, pool.map(fetch, urls)))
    until = time.monotonic() + PAGE_SECONDS
    for url, (_, trouble) in results.items():
        if trouble in ("answered 429", "answered 503") and time.monotonic() < until:
            time.sleep(RETRY_SECONDS)
            results[url] = fetch(url)
    return results


def check_sources(folder, only=None):
    """Returns (problems, hints). A quoted wording that is not on the page is a problem. `only`: one module."""
    problems, hints, quotes, by_hand = [], [], {}, set()
    course = read_course(folder)
    for page in folder.rglob("*.md"):
        if only and not re.match(rf"{only}\b", page.stem):
            continue
        for url in URL.findall(CODE.sub("", read(page))):
            quotes.setdefault(url, [])
    evidence, commands = folder / course.get("evidence", "evidence.md"), 0
    for _, cells in evidence_rows(read(evidence)) if evidence.is_file() else ():
        if len(cells) != 5 or only and not re.match(rf"{only}\b", plain(cells[0])):
            continue
        links = URL.findall(cells[2])
        commands += len(wordings(cells[3])) > len(links) or not links
        for url, quote in zip(links, wordings(cells[3])):
            quotes.setdefault(url, []).append(quote)
            if checked_on(cells[4])[1]:
                by_hand.add(url)
    results = fetch_all(quotes)
    online = any(not trouble or trouble == "gone" or trouble.startswith("answered") for _, trouble in results.values())
    if any(quotes.values()) and all(t == "no such site" or t.startswith("could not be opened") for _, t in results.values()):
        return ["no source could be opened. Is the internet connection working? Try again later"], []
    for url, wanted in quotes.items():
        text, trouble = results[url]
        if trouble == "gone" or trouble == "no such site" and online:
            problems.append(f"source does not exist: {url}")
        elif trouble in ("answered 429", "answered 503") and wanted and url not in by_hand:
            problems.append(f"this site is busy ({trouble}), try again in a few minutes. If it stays so, open it, compare the wording and write 'by hand' after the date: {url}")
        elif trouble and wanted and url not in by_hand:
            problems.append(f"the script cannot read this source ({trouble}). Open it, compare the wording, then write 'by hand' after the date: {url}")
        elif trouble:
            hints.append(f"not read by the script, {trouble}{', so only a person can confirm the wording' if wanted else ''}: {url}")
        else:
            page = f" {' '.join(words(text))} "
            problems += [f"wording not found at {url}: {q}" for q in wanted if f" {' '.join(words(q))} " not in page]
    if commands:
        hints.append(f"{commands} proofs are commands, which this script does not run")
    return problems, hints


def check_labs(folder, only=None):
    """Runs the declared tests in a copy: the starter must fail, the solution must pass."""
    course = read_course(folder)
    lab = lab_path(folder, course)
    learned = {nr for nr, _, _ in journal(read(folder / course.get("progress", "progress.md")))}
    wanted = {nr: x for nr, x in course.get("tests", {}).items() if only in (None, nr)}
    if not wanted or not lab:
        return [], ["no lab tests are named in course.json, so none were run"]

    def run(nr, entry):
        with tempfile.TemporaryDirectory(prefix="course-lab-", ignore_cleanup_errors=True) as temporary:
            copy = Path(temporary) / "lab"
            shutil.copytree(lab / entry.get("folder", ""), copy, ignore=shutil.ignore_patterns(*NOT_COPIED))
            command = [sys.executable if a in ("python", "python3") else a for a in entry["run"]]

            def passes():
                return not subprocess.run(command, cwd=copy, stdin=subprocess.DEVNULL, capture_output=True, timeout=LAB_SECONDS).returncode

            # Once the learner has worked on it, the exercise may well be solved.
            if nr not in learned and passes():
                return f"{nr}: the tests pass before anything was solved"
            shutil.copytree(copy / entry.get("solution", "solution"), copy, dirs_exist_ok=True)
            return "" if passes() else f"{nr}: the solution does not pass its tests: {' '.join(entry['run'])}"

    def attempt(item):
        try:
            return run(*item)
        except subprocess.TimeoutExpired:
            return f"{item[0]}: the tests took longer than {LAB_SECONDS} seconds"
        except (OSError, shutil.Error) as error:
            return f"{item[0]}: the tests could not be run: {error}"

    with ThreadPoolExecutor(4) as pool:
        problems = [p for p in pool.map(attempt, wanted.items()) if p]
    return problems, [] if problems else [f"lab tests run in a copy: {', '.join(wanted)}"]


def show(url, wanted):
    """Prints the original text around some words, so a quote can be copied and not remembered."""
    text, trouble = fetch(url)
    if trouble:
        raise SystemExit(f"{url}: {trouble}")
    places = [m.start() for m in re.finditer(re.escape(wanted), text, re.I)][:8]
    for at in places:
        print(f"... {text[max(0, at - 200):at + len(wanted) + 200]} ...\n")
    if not places:
        print("These words are not on the page.")
    return 0 if places else 1


def check_module(name, text, problems):
    for marker in REQUIRED:
        if section(text, marker) is None:
            problems.append(f"{name}: marker course:{marker} is missing")
        elif marker in ("goal", "practice") and not words(re.sub(r"^#.*$|<!--.*?-->", "", section(text, marker), flags=re.M)):
            problems.append(f"{name}: section course:{marker} is empty")
    criteria = pass_criteria(text)
    if not all(words for _, words in criteria):
        problems.append(f"{name}: a pass criterion is empty")
    if len({box is None for box, _ in criteria}) > 1:
        problems.append(f"{name}: give every pass criterion a box `- [ ]`, or none")
    if section(text, "pass") is not None and not 2 <= len(criteria) <= 4:
        problems.append(f"{name}: needs 2 to 4 pass criteria, has {len(criteria)}")
    sources = section(text, "sources")
    if sources is not None:
        lines = [s for s in sources.splitlines() if re.search(r"\]\(<?https?://", s)]
        if not lines:
            problems.append(f"{name}: no source with a link")
        for line in lines:
            days = re.findall(r"\d{4}-\d{2}-\d{2}", URL.sub("", line))
            if not days:
                problems.append(f"{name}: source without the date it was checked: {line.strip()[:60]}")
            elif not iso_date(days[-1]) or iso_date(days[-1]) > date.today():
                problems.append(f"{name}: source with an impossible date {days[-1]}: {line.strip()[:60]}")


def check_links(page, folder, text, problems, planned=()):
    text = CODE.sub("", text)
    known = {p.name.lower() for p in folder.rglob("*") if p.is_file()}
    known |= {Path(n).stem for n in known if n.endswith(".md")}
    known |= {name.lower() for name in planned}
    for target, _ in WIKI.findall(text):
        name = target.split("#")[0].strip().split("/")[-1].lower()
        if name and name not in known:
            problems.append(f"{page.name}: link leads nowhere: [[{target}]]")
    for _, target in LINK.findall(text):
        target = unquote(target.strip("<>").split("#")[0])
        if Path(target).stem in planned:
            continue
        if target and not re.match(r"[a-z]+:", target, re.I) and not (page.parent / target).exists():
            problems.append(f"{page.name}: link leads nowhere: {target}")


def check(folder):
    """Returns (problems, hints)."""
    try:
        return check_folder(folder)
    except Unusable as error:
        return [str(error)], []


def check_folder(folder):
    problems, hints = [], []
    course = read_course(folder)
    for key in ("id", "title", "language"):
        if not course.get(key):
            problems.append(f"course.json: {key} is missing")
    made_for = course.get("format")
    if isinstance(made_for, int) and made_for > 1:
        problems.append(f"course.json: format {made_for} needs a newer version of this plugin, update it")
    elif made_for != 1:
        problems.append("course.json: format must be 1")
    if course.get("id") and not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", course["id"]):
        problems.append("course.json: id must be lower case with hyphens")

    progress = folder / course.get("progress", "progress.md")
    modules, passed = check_progress(read(progress), problems, hints) if progress.is_file() else ({}, [])
    if not progress.is_file():
        problems.append(f"{progress.name} is missing")

    pages = {p.stem: p for p in (folder / course.get("modules", "modules")).glob("M*.md")}
    # Outlined and approved, but not written yet: no page and no evidence needed.
    planned = course.get("planned", [])
    for nr in planned:
        if nr not in modules:
            problems.append(f"course.json: planned names {nr}, which does not exist")
        elif modules[nr] in pages:
            problems.append(f"{modules[nr]}: has a page, so take it out of planned")
    if modules and len(planned) >= len(modules):
        problems.append("course.json: every module is only planned")
    check_evidence(folder, course, modules, planned, problems, hints)

    for nr, name in modules.items():
        if name not in pages and nr not in planned:
            problems.append(f"{name}: page is missing")
    for name, page in pages.items():
        if name not in modules.values():
            problems.append(f"{name}: page is not listed in the progress file")
        check_module(name, read(page), problems)
    for nr, name in modules.items():
        boxes = [box for box, _ in pass_criteria(read(pages[name])) if box] if name in pages else []
        if nr in passed and " " in boxes and nr not in course.get("helped", {}):
            problems.append(f"{name}: passed, but a pass criterion is not ticked. Tick what was met without help, or name what is owed under helped in course.json")
        if boxes and nr not in passed and " " not in boxes:
            hints.append(f"{name}: every pass criterion is ticked, but the module is not")

    for page in folder.rglob("*.md"):
        text = read(page)
        if "{{" in MATH.sub("", CODE.sub("", text)):
            problems.append(f"{page.name}: placeholder {{{{...}}}} left over")
        check_links(page, folder, text, problems, [modules[nr] for nr in planned if nr in modules])

    lab = lab_path(folder, course)
    if lab and not lab.is_dir():
        problems.append(f"lab folder does not exist: {lab}")
    if lab and any(s in str(lab).lower() for s in SYNCED):
        hints.append(f"lab lies in a synced folder, better move it: {lab}")
    for nr in course.get("built", []):
        if nr not in modules:
            problems.append(f"course.json: built names {nr}, which does not exist")
    for key in ("helped", "record", "tests"):
        for nr in course.get(key, {}):
            if nr not in modules:
                problems.append(f"course.json: {key} names {nr}, which does not exist")
    for nr, entry in course.get("tests", {}).items():
        solution = (lab or folder) / entry.get("folder", "") / entry.get("solution", "solution")
        if not lab or not solution.is_dir() or not any(solution.iterdir()):
            problems.append(f"{nr}: no solution found at {solution}")
    untested = [nr for nr in course.get("built", []) if nr in modules and nr not in course.get("tests", {})]
    if lab and untested:
        hints.append(f"no lab test named in course.json, so only a person can check these exercises: {', '.join(untested)}")
    for skill in course.get("skills", []):
        for nr in skill["modules"]:
            if nr not in modules:
                problems.append(f"course.json: skill {skill['name']} names {nr}, which does not exist")
    record = course.get("record", {})
    unworded = [nr for nr in passed if not (record.get(nr, {}).get("setting") and (record[nr].get("done") or record[nr].get("explains")))]
    if unworded:
        hints.append(f"passed, but record in course.json does not say yet where it was practised and what was shown: {', '.join(unworded)}")
    if course.get("language", "en")[:2].lower() != export_language(course)[:2].lower():
        missing = [key for key in ("title", "goal") if key not in course.get("export", {})]
        missing += [nr for nr in modules if not (record.get(nr, {}).get("title") and record[nr].get("topics"))]
        if missing:
            hints.append(f"the learning record is in another language than the course, still to translate in course.json (export, record): {', '.join(missing)}")
    held = {}
    for nr, day, _ in journal(read(progress)) if progress.is_file() else ():
        held.setdefault(nr, []).append(day)
    for nr, entry in record.items():
        if nr in modules and nr not in passed and (entry.get("done") or entry.get("explains")):
            problems.append(f"course.json: record says what was done in {nr}, but {nr} is not passed")
        if nr in passed and nr not in unworded:
            day = iso_date(entry.get("confirmed", ""))
            if day not in held.get(nr, []):
                problems.append(f"course.json: record of {nr} needs confirmed, the date of a journal row on which all of it was shown")
            elif day < max(held[nr]) and nr not in course.get("helped", {}):  # with a debt the older date is right
                hints.append(f"{nr} has a newer journal row than confirmed in record: set the new date, or take out what was forgotten")
        lines = [*entry.get("done", []), *entry.get("explains", [])]
        if max(len(entry.get("done", [])), len(entry.get("explains", []))) > 3:
            hints.append(f"record of {nr} is long, three lines each are enough")
        if found := LEVEL.search(" ".join(lines)):
            hints.append(f"record of {nr} claims a level: {found[0]}")
    if planned:
        hints.append(f"modules not written yet: {', '.join(planned)}")
    waiting = [nr for nr in modules if nr not in [*course.get("built", []), *planned]]
    if waiting:
        hints.append(f"exercises not built yet: {', '.join(waiting)}")
    old = [nr for nr, day in oldest(folder, course).items() if nr in modules and nr not in passed and (date.today() - day).days > FRESH_DAYS]
    if old:
        hints.append(f"evidence older than {FRESH_DAYS} days, check it again before teaching: {', '.join(old)}")
    if progress.is_file():
        hints += unread(folder)
    return problems, hints


def load_registry():
    file = registry_file()
    if not file.is_file():
        return {"active": "", "courses": []}
    try:
        data = json.loads(read(file))
        [(c["id"], c["path"]) for c in data["courses"]]
        return {"active": "", **data}
    except (Unusable, ValueError, KeyError, TypeError):
        raise SystemExit(f"{file} is damaged. Rename it, then register your courses again.") from None


def save_registry(data):
    file = registry_file()
    file.parent.mkdir(exist_ok=True)
    # Written beside the target and swapped in, so a crash never leaves half a file.
    temporary = file.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(temporary, file)


def due_reviews(text, modules, passed, helped, today):
    """Modules to review in the order to ask them: shaky ones first, then the longest overdue, last those not passed yet."""
    due = [(nr, rows[-1][1]) for nr, rows in sessions(text).items() if rows[-1][1] and rows[-1][1] <= today]
    due.sort(key=lambda d: (d[0] not in passed, d[0] not in helped, d[1]))
    for nr, again in due:
        notes = [] if nr in passed else ["not passed yet"]
        if nr in passed and nr in helped:
            notes.append("partly with hints so far")
        if again < today:
            notes.append(f"since {again}")
        yield modules.get(nr, nr) + (f" ({', '.join(notes)})" if notes else "")


def menu(today=None):
    """Lines for every registered course: what is due, what comes next, all modules."""
    today = today or date.today()
    data = load_registry()
    for entry in sorted(data["courses"], key=lambda c: c["id"] != data["active"]):
        folder = Path(entry["path"])
        try:
            course = read_course(folder)
            text = read(folder / course.get("progress", "progress.md"))
        except Unusable as error:
            yield f"{entry['id']}: cannot be read, {error}"
            continue
        modules, passed, shown = {}, set(), []
        for raw in text.splitlines():
            if found := MODULE.match(plain(raw)):
                modules[found[1]] = f"{found[1]} {found[2]}"
                if plain(raw)[3] in "xX":
                    passed.add(found[1])
                shown.append(f"    [{'x' if found[1] in passed else ' '}] {modules[found[1]]}")
            elif stage := re.fullmatch(r"\*\*([^*]+)\*\*", raw.strip()):
                shown.append(f"    {stage[1]}")
        lead = re.search(r"^\*\*[^*]+:\*\*.*?(M\d+)", text, re.M)
        due = list(due_reviews(text, modules, passed, course.get("helped", {}), today))
        yield f"{'*' if entry['id'] == data['active'] else ' '} {entry['id']}: {course.get('title', entry['id'])}, {len(passed)} of {len(modules)} passed"
        yield f"    due today: {'; '.join(due) or 'nothing'}"
        yield f"    next: {modules.get(lead[1], lead[1]) if lead else 'nothing'}"
        try:
            days = oldest(folder, course)
        except Unusable:
            days = {}
        if old := [nr for nr, day in days.items() if nr in modules and nr not in passed and (today - day).days > FRESH_DAYS]:
            yield f"    check evidence again before teaching: {', '.join(old)}"
        yield from shown


def register(folder):
    course = read_course(folder)
    data = load_registry()
    others = [c for c in data["courses"] if c["id"] != course["id"]]
    for old in data["courses"]:
        if old["id"] == course["id"] and Path(old["path"]) != folder and Path(old["path"]).is_dir():
            raise SystemExit(f"Another course already uses the id {course['id']}: {old['path']}")
    data["courses"] = [*others, {"id": course["id"], "path": folder.as_posix()}]
    data["active"] = course["id"]
    save_registry(data)
    print(f"Registered and active: {course['title']}")


def use(course_id):
    data = load_registry()
    if course_id not in [c["id"] for c in data["courses"]]:
        raise SystemExit(f"Unknown course: {course_id}")
    data["active"] = course_id
    save_registry(data)
    print(f"Active: {course_id}")


def report(folder, command, only=None):
    """Prints what the checks found. Returns 1 if something has to be repaired."""
    problems, hints = check(folder)
    if not problems and only and only not in check_progress(read(folder / read_course(folder).get("progress", "progress.md")), [], [])[0]:
        problems = [f"{only} does not exist"]
    for name, run in (("sources", check_sources), ("labs", check_labs)):
        if command in (name, "register") and not problems:
            problems, more = run(folder, only)
            hints += more
    for line in problems:
        print(f"ERROR  {line}")
    for line in hints:
        print(f"NOTE   {line}")
    if problems:
        return 1
    print("Structure and evidence rows are complete.")
    if command in ("sources", "register"):
        print("Sources: every quoted wording was found, or was compared by hand.")
    return 0


def main(arguments):
    sys.stdout.reconfigure(encoding="utf-8")
    match arguments:
        case ["check" | "sources" | "labs" as command, path, *only] if len(only) < 2 and all(re.fullmatch(r"M\d+", x) for x in only):
            return report(Path(path).expanduser().resolve(), command, *only)
        case ["register", path, *flag] if flag in ([], ["--without-second-check"]):
            folder = Path(path).expanduser().resolve()
            if report(folder, "register"):
                return 1
            if not flag and (missing := unread(folder)):
                for line in missing:
                    print(f"ERROR  {line}")
                print("Do it as references/second-check.md says. Not possible now? Add --without-second-check and tell the learner.")
                return 1
            register(folder)
        case ["show", url, *wanted] if wanted:
            return show(url, " ".join(wanted))
        case ["skills", path]:
            try:
                states = skill_states(Path(path).expanduser().resolve())
            except Unusable as error:
                raise SystemExit(str(error)) from None
            for name, modules, missing, offered in states:
                state = "OFFERED" if offered else "WAITS  " if missing else "READY  "
                print(f"{state}  {name} ({', '.join(modules)}){': ' + '; '.join(missing) if missing and not offered else ''}")
            if not states:
                print("This course names no skills.")
        case ["use", course_id]:
            use(course_id)
        case ["list"]:
            data = load_registry()
            for course in data["courses"]:
                print(f"{'*' if course['id'] == data['active'] else ' '} {course['id']}  {course['path']}")
        case ["menu"]:
            print("\n".join(menu()) or "No course is registered yet.")
        case _:
            print(__doc__)
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

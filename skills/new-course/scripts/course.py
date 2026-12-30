"""Checks a course folder and makes it known to the panel and the tutor.

    python course.py check <course folder>      structure and evidence, offline
    python course.py sources <course folder>    opens every source and looks for the quoted wording
    python course.py show <url> <words>          what a page says around these words, to quote it
    python course.py skills <course folder>      which skills the learner has shown and kept
    python course.py register <course folder>
    python course.py use <id>
    python course.py list
    python course.py menu                       what can be learned now, in every registered course

`register` runs both checks first and refuses a course that fails.
Standard library only. The only file it writes is ~/.become-an-expert/courses.json.
"""

import html
import http.client
import json
import os
import re
import socket
import sys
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
PAGE_SECONDS, PAGE_BYTES = 45, 30_000_000
VIDEO_SITES = {"youtube.com", "m.youtube.com", "youtu.be", "youtube-nocookie.com"}
KEPT_DAYS = 28  # reviews run over 2 days, 1 week and 1 month


class Unusable(Exception):
    """A file that cannot be read at all, with a sentence for the author."""


def registry_file():
    return Path.home() / ".become-an-expert" / "courses.json"


def plain(line):
    line = WIKI.sub(lambda m: m.group(2) or m.group(1), line)
    return LINK.sub(r"\1", line).strip()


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
    skills = course.get("skills", [])
    if not (isinstance(skills, list) and all(
        isinstance(s, dict) and isinstance(s.get("name"), str) and s["name"].strip()
        and isinstance(s.get("modules"), list) and s["modules"] and all(isinstance(m, str) for m in s["modules"])
        and isinstance(s.get("offered", False), bool) for s in skills)):
        raise Unusable('course.json: skills must be a list of {"name": "...", "modules": ["M01"]}')
    return course


def section(text, marker):
    """The text between one course marker and the next."""
    parts = re.split(r"<!--\s*course:([a-z]+)\s*-->", text)
    return next((body for name, body in zip(parts[1::2], parts[2::2]) if name == marker), None)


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


def skill_states(folder):
    """Returns (name, modules, what is missing, already offered) for every skill of the course.

    A skill is ready when each of its modules is passed, has no review left, and
    was still known at least KEPT_DAYS after the first session on it.
    """
    course = read_course(folder)
    text = read(folder / course.get("progress", "progress.md"))
    passed = {m[1] for line in text.splitlines() if (m := MODULE.match(plain(line))) and plain(line)[3] in "xX"}
    days, review = {}, {}
    for nr, day, again in journal(text):
        days.setdefault(nr, []).append(day)
        review[nr] = again  # the newest row counts
    states = []
    for skill in course.get("skills", []):
        missing = []
        for nr in skill["modules"]:
            if nr not in passed:
                missing.append(f"{nr} is not passed")
            elif review.get(nr):
                missing.append(f"{nr} has a review on {review[nr]}")
            elif nr not in days or (max(days[nr]) - min(days[nr])).days < KEPT_DAYS:
                missing.append(f"{nr} was not checked again after {KEPT_DAYS} days")
        states.append((skill["name"], skill["modules"], missing, skill.get("offered", False)))
    return states


def check_progress(text, problems):
    """Returns the modules as {number: full name}."""
    modules, following, learned = {}, None, []
    for raw in text.splitlines():
        line = plain(raw)
        found = MODULE.match(line)
        if found:
            nr, name = found.groups()
            if nr in modules:
                problems.append(f"progress: {nr} appears twice")
            modules[nr] = f"{nr} {name}"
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
    if not modules:
        problems.append("progress: no modules found")
    for nr in dict.fromkeys(learned):
        if nr not in modules:
            problems.append(f"progress: the journal names {nr}, which does not exist")
    if following and following not in modules:
        problems.append(f"progress: next module {following} does not exist")
    if not following and re.search(r"^- \[ \] \[{1,2}M\d+ ", text, re.M):
        problems.append("progress: no line names the next module")
    return modules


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


def check_evidence(folder, course, modules, planned, problems):
    file = folder / course.get("evidence", "evidence.md")
    if not file.is_file():
        problems.append(f"{file.name} is missing: no claim is taught without evidence")
        return
    count = dict.fromkeys(modules, 0)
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
        elif nr:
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
        if claim.startswith("!") and len({site(u) for u in links}) + ran < 2:
            problems.append(f"{where}: a risky claim needs two independent proofs")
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


def check_sources(folder):
    """Returns (problems, hints). A quoted wording that is not on the page is a problem."""
    problems, hints, quotes, by_hand = [], [], {}, set()
    course = read_course(folder)
    for page in folder.rglob("*.md"):
        for url in URL.findall(CODE.sub("", read(page))):
            quotes.setdefault(url, [])
    evidence, commands = folder / course.get("evidence", "evidence.md"), 0
    for _, cells in evidence_rows(read(evidence)) if evidence.is_file() else ():
        if len(cells) != 5:
            continue
        links = URL.findall(cells[2])
        commands += len(wordings(cells[3])) > len(links) or not links
        for url, quote in zip(links, wordings(cells[3])):
            quotes.setdefault(url, []).append(quote)
            if checked_on(cells[4])[1]:
                by_hand.add(url)
    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(fetch, quotes))
    online = any(not trouble or trouble == "gone" or trouble.startswith("answered") for _, trouble in results)
    for (url, wanted), (text, trouble) in zip(quotes.items(), results):
        if trouble == "gone" or trouble == "no such site" and online:
            problems.append(f"source does not exist: {url}")
        elif trouble and wanted and url not in by_hand:
            problems.append(f"the script cannot read this source ({trouble}). Open it, compare the wording, then write 'by hand' after the date: {url}")
        elif trouble:
            hints.append(f"not read by the script, {trouble}: {url}")
        else:
            page = f" {' '.join(words(text))} "
            problems += [f"wording not found at {url}: {q}" for q in wanted if f" {' '.join(words(q))} " not in page]
    if commands:
        hints.append(f"{commands} proofs are commands, which this script does not run")
    return problems, hints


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
    criteria = re.findall(r"^- *(.*)$", section(text, "pass") or "", re.M)
    if not all(c.strip() for c in criteria):
        problems.append(f"{name}: a pass criterion is empty")
    if section(text, "pass") is not None and not 2 <= len(criteria) <= 4:
        problems.append(f"{name}: needs 2 to 4 pass criteria, has {len(criteria)}")
    sources = section(text, "sources")
    if sources is not None:
        lines = [s for s in sources.splitlines() if re.search(r"\]\(<?https?://", s)]
        if not lines:
            problems.append(f"{name}: no source with a link")
        for line in lines:
            if not re.search(r"\d{4}-\d{2}-\d{2}", line):
                problems.append(f"{name}: source without the date it was checked: {line.strip()[:60]}")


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
    if course.get("format") != 1:
        problems.append("course.json: format must be 1")
    if course.get("id") and not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", course["id"]):
        problems.append("course.json: id must be lower case with hyphens")

    progress = folder / course.get("progress", "progress.md")
    modules = check_progress(read(progress), problems) if progress.is_file() else {}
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
    check_evidence(folder, course, modules, planned, problems)

    for nr, name in modules.items():
        if name not in pages and nr not in planned:
            problems.append(f"{name}: page is missing")
    for name, page in pages.items():
        if name not in modules.values():
            problems.append(f"{name}: page is not listed in the progress file")
        check_module(name, read(page), problems)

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
    for skill in course.get("skills", []):
        for nr in skill["modules"]:
            if nr not in modules:
                problems.append(f"course.json: skill {skill['name']} names {nr}, which does not exist")
    if planned:
        hints.append(f"modules not written yet: {', '.join(planned)}")
    waiting = [nr for nr in modules if nr not in [*course.get("built", []), *planned]]
    if waiting:
        hints.append(f"exercises not built yet: {', '.join(waiting)}")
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
        review = {nr: again for nr, _, again in journal(text)}  # the newest row counts
        lead = re.search(r"^\*\*[^*]+:\*\*.*?(M\d+)", text, re.M)
        due = [modules.get(nr, nr) for nr, again in review.items() if again and again <= today]
        yield f"{'*' if entry['id'] == data['active'] else ' '} {entry['id']}: {course.get('title', entry['id'])}, {len(passed)} of {len(modules)} passed"
        yield f"    due today: {'; '.join(due) or 'nothing'}"
        yield f"    next: {modules.get(lead[1], lead[1]) if lead else 'nothing'}"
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


def main(arguments):
    sys.stdout.reconfigure(encoding="utf-8")
    match arguments:
        case ["check" | "sources" | "register" as command, path]:
            folder = Path(path).expanduser().resolve()
            problems, hints = check(folder)
            if command != "check" and not problems:
                problems, more = check_sources(folder)
                hints += more
            for line in problems:
                print(f"ERROR  {line}")
            for line in hints:
                print(f"NOTE   {line}")
            if problems:
                return 1
            print("Structure and evidence rows are complete.")
            if command != "check":
                print("Sources: every quoted wording was found, or was compared by hand.")
            if command == "register":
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

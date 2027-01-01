"""python -m unittest discover tests"""

import importlib.util
import functools
import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).parent.parent
EXAMPLE = ROOT / "examples" / "sql-basics"
spec = importlib.util.spec_from_file_location("course", ROOT / "skills/new-course/scripts/course.py")
course = importlib.util.module_from_spec(spec)
spec.loader.exec_module(course)


class Case(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.folder = self.root / "sql-basics"
        shutil.copytree(EXAMPLE, self.folder, ignore=shutil.ignore_patterns("__pycache__"))

    def change(self, name, old, new):
        file = self.folder / name
        text = file.read_text(encoding="utf-8")
        self.assertIn(old, text)
        file.write_text(text.replace(old, new), encoding="utf-8")

    def assertProblem(self, words):
        problems, _ = course.check(self.folder)
        self.assertTrue(any(words in p for p in problems), problems)


class Check(Case):
    def test_example_is_fine(self):
        self.assertEqual(course.check(EXAMPLE)[0], [])

    def test_criteria_are_ticked_one_by_one(self):
        first, second = (f"modules/{name}.md" for name in ("M01 Missing values", "M02 Joins that lie"))
        self.change(first, "- [x] you explain", "- [ ] you explain")
        self.assertProblem("M01 Missing values: passed, but a pass criterion is not ticked")
        self.change("course.json", '"lab": "lab"', '"lab": "lab", "helped": {"M01": "NOT IN"}')
        self.assertEqual(course.check(self.folder)[0], [])
        self.change(second, "- [ ] you", "- [x] you")
        self.assertTrue(any("every pass criterion is ticked" in h for h in course.check(self.folder)[1]))
        self.change(second, "- [x] you defend", "- you defend")
        self.assertProblem("give every pass criterion a box")
        self.change(second, "- [x] you", "- you")
        self.assertEqual(course.check(self.folder)[0], [], "older courses have plain bullets")

    def test_notes_what_the_record_still_needs_in_english(self):
        self.change("course.json", '"language": "en"', '"language": "de"')
        self.assertTrue(any("still to translate in course.json (export, record): title, goal, M01, M02" in h for h in course.check(self.folder)[1]))

    def test_finds_structural_faults(self):
        page = "modules/M02 Joins that lie.md"
        for name, old, new, words in (
            ("progress.md", "- [ ] [M02 Joins that lie](<modules/M02 Joins that lie.md>)", "- [ ] [[M02 Joins]]", "page is missing"),
            ("progress.md", "- [ ] [M02", "- [] [M02", "not readable as a module"),
            ("progress.md", "- [ ] [M02", "- [x] [M02", "journal has no row"),
            ("progress.md", "**Next:** [M02 Joins that lie](<modules/M02 Joins that lie.md>)", "**Next:** [[M01 Missing values]]", "already passed"),
            (page, "(checked 2026-12-30)", "(checked 2999-01-01)", "impossible date"),
            (page, "(checked 2026-12-30)", "(checked 2026-99-99)", "impossible date"),
            ("evidence.md", "| M01 | `count(*)` counts all rows", "| M01 | `count(x)` counts only existing values", "stands there twice"),
            ("evidence.md", ", `SELECT 3 NOT IN (1, 2, NULL)` | the result of the NOT IN construct will be null, not true<br>NULL", ", [copy](https://x.org/a) | null, not true<br>NULL, not true!", "one proof"),
            ("evidence.md", "M01-M02 open=0", "all fine", "unreadable second check"),
            ("course.json", '"solution": "solution" },', '"solution": "gone" },', "no solution found"),
            ("course.json", '"solution": "solution" },', '"solution": "../x" },', "tests must be like"),
            ("course.json", '"M01": { "run"', '"M07": { "run"', "tests names M07"),
            ("course.json", '"lab": "lab"', '"lab": "lab", "helped": {"M09": "x"}', "helped names M09"),
            ("course.json", '"lab": "lab"', '"lab": "lab", "export": {"title": " "}', "export must be like"),
            ("course.json", '"lab": "lab"', '"lab": "lab", "helped": ["M01"]', "helped must be like"),
            ("course.json", '"M02": {\n      "topics"', '"M09": {\n      "topics"', "record names M09"),
            ("course.json", '"explains": ["Why', '"explains": ["", "Why', "record must be like"),
            ("course.json", '"setting": "Local', '"setting": " ", "x": "Local', "record must be like"),
            ("course.json", '"confirmed": "2026-12-30"', '"confirmed": "2026-12-29"', "needs confirmed"),
            ("course.json", 'across several tables"', 'across several tables", "done": ["x"]', "M02 is not passed"),
            ("progress.md", "**Next:** [M02", "**Next:** [M09", "next module M09"),
            ("progress.md", "| | 2027-01-06 |", "| 2027-01-06 |", "5 columns"),
            ("progress.md", "| | 2027-01-06 |", "| | 2027-13-06 |", "unreadable date"),
            (page, "<!-- course:pass -->", "", "course:pass is missing"),
            (page, " (checked 2026-12-30)", "", "without the date"),
            (page, "**Why:**", "{{why}}", "placeholder"),
            (page, "<M01 Missing values.md>", "<M07 Gone.md>", "leads nowhere"),
            ("course.json", '"sql-basics"', '"SQL Basics"', "id must be"),
            ("evidence.md", "| M02 | `LEFT JOIN` keeps", "| M09 | `LEFT JOIN` keeps", "module does not exist"),
            ("evidence.md", "combining each unique combination of a row from the left-hand |", "|", "wording at each source"),
            ("evidence.md", "| returns the total number", "| one two three four five six seven eight nine ten returns the total number", "3 to 15 words"),
            ("evidence.md", ", `SELECT 3 NOT IN (1, 2, NULL)`", "", "two independent proofs"),
            ("evidence.md", "[SQLite, aggregates](https://www.sqlite.org/lang_aggfunc.html) | returns", "everybody knows | returns", "needs a link"),
            ("evidence.md", "| OK | 2026-12-30 |", "| OK | 2999-01-01 |", "no valid date"),
            ("evidence.md", "| M02 |", "| X |", "M02 has 0 proven claims"),
            (page, "**Why:**", "![x](../media/gone.png)", "leads nowhere"),
            ("course.json", '"M02"', '"M05"', "built names M05"),
            ("course.json", '["M01", "M02"]', "null", "built must be a list"),
            ("course.json", '"sql-basics"', "7", "id must be text"),
            ("evidence.md", "| M01 | `count(x)`", "| Modul 1 | `count(x)`", "no module number"),
            ("evidence.md", "returns the total number of rows in the group", "returns", "3 to 15 words"),
            ("evidence.md", "https://www.postgresql.org/docs/current/functions-comparisons.html), `SELECT 3 NOT IN (1, 2, NULL)`", "https://www.x.org/a), [y](https://x.org/b)", "two independent proofs"),
            ("progress.md", "| | 2027-01-06 |", "| | 2027-01-06 |\n| 2026-12-30 | M08 | a | b | |", "journal names M08"),
            (page, "<!-- course:pass -->", "<!-- course:pass -->\n- \n", "criterion is empty"),
        ):
            with self.subTest(words):
                self.change(name, old, new)
                self.assertProblem(words)
                shutil.copy(EXAMPLE / name, self.folder / name)

    def test_an_empty_exercise(self):
        file = self.folder / "modules" / "M02 Joins that lie.md"
        text = file.read_text(encoding="utf-8")
        start, end = text.index("## Build"), text.index("<!-- course:reveal")
        file.write_text(text[:start] + "## Build\n\n" + text[end:], encoding="utf-8")
        self.assertProblem("course:practice is empty")

    def test_a_short_label_in_the_list_is_fine(self):
        self.change("progress.md", "- [ ] [M02 Joins that lie](<modules/M02 Joins that lie.md>)", "- [ ] [[M02 Joins that lie|M02 Joins]]")
        self.assertEqual(course.check(self.folder)[0], [])

    def test_hints(self):
        for name, old, new, words in (
            ("evidence.md", "M01-M02 open=0", "M01 open=0", "no second check by a fresh reader: M02"),
            ("evidence.md", "M01-M02 open=0", "M01-M02 open=3", "left findings open: M01, M02"),
            ("evidence.md", "| ! `NOT IN`", "| `NOT IN`", "marked with ! as risky"),
            ("evidence.md", "| 2026-12-30 |", "| 2020-01-01 |", "check it again before teaching: M02"),
            ("progress.md", "| | 2027-01-06 |", "| | |", "no review date before"),
            ("progress.md", "| | 2027-01-06 |", "| `NOT IN` open | |", "has a gap"),
            ("course.json", '    "M01": { "run": ["python", "-m", "unittest", "test_m01"], "solution": "solution" },\n', "", "only a person can check these exercises: M01"),
        ):
            with self.subTest(words):
                self.change(name, old, new)
                problems, hints = course.check(self.folder)
                self.assertEqual(problems, [])
                self.assertTrue(any(words in h for h in hints), hints)
                shutil.copy(EXAMPLE / name, self.folder / name)

    def test_course_without_evidence_is_refused(self):
        (self.folder / "evidence.md").unlink()
        self.assertProblem("evidence.md is missing")

    def test_open_credentials_do_not_need_a_next_module(self):
        self.change("progress.md", "- [ ] [M02", "- [x] [M02")
        self.change("modules/M02 Joins that lie.md", "- [ ] you", "- [x] you")
        self.change("progress.md", "**Next:**", "Done")
        self.change("progress.md", "Reviews after", "| 2026-12-30 | M02 Joins | b | | 2027-01-01 |\n\nReviews after")
        self.change("progress.md", "## Journal", "- [ ] Some certificate, provider\n\n## Journal")
        self.assertEqual(course.check(self.folder)[0], [])

    def test_planned_modules(self):
        (self.folder / "modules" / "M02 Joins that lie.md").unlink()
        file = self.folder / "evidence.md"
        file.write_text("".join(x for x in file.read_text(encoding="utf-8").splitlines(True) if "| M02 |" not in x), encoding="utf-8")
        self.assertProblem("page is missing")
        self.assertProblem("leads nowhere")
        self.change("course.json", '"built": ["M01", "M02"]', '"built": ["M01"], "planned": ["M02"]')
        self.change("evidence.md", "M01-M02 open", "M01 open")
        problems, hints = course.check(self.folder)
        self.assertEqual(problems, [])
        self.assertIn("modules not written yet: M02", hints)
        # The way the templates write it.
        self.change("progress.md", "[M02 Joins that lie](<modules/M02 Joins that lie.md>)", "[[M02 Joins that lie]]")
        self.assertEqual(course.check(self.folder)[0], [])
        self.change("course.json", '["M02"]', '["M01", "M02"]')
        self.assertProblem("take it out of planned")

    def test_unusable_files_are_reported_not_thrown(self):
        (self.folder / "start.md").write_bytes("Übung".encode("latin-1"))
        self.assertProblem("start.md: is not saved as UTF-8")
        for text in ("[]", "", "{"):
            (self.folder / "course.json").write_text(text, encoding="utf-8")
            self.assertProblem("course.json")

    def test_whole_course_evidence_encoded_links_and_formulas(self):
        self.change("evidence.md", "| M01 | `count(*)`", "| - | A certificate costs nothing | `price` | 0 | 2026-12-30 |\n| M01 | `count(*)`")
        (self.folder / "Übung.md").write_text("$\\frac{{a}}{b}$", encoding="utf-8")
        self.change("start.md", "This is a small", "[x](%C3%9Cbung.md) This is a small")
        self.assertEqual(course.check(self.folder)[0], [])

    def test_wiki_links(self):
        self.change("start.md", "This is a small", "See [[curriculum#Stage 1|the plan]] and [[Nowhere]]. This is a small")
        problems, _ = course.check(self.folder)
        self.assertEqual(problems, ["start.md: link leads nowhere: [[Nowhere]]"])

    def test_templates_are_recognised_as_unfinished(self):
        shutil.copy(ROOT / "skills/new-course/templates/module.md", self.folder / "modules" / "M03 X.md")
        self.assertProblem("placeholder")


class Format(unittest.TestCase):
    """Courses of format 1 stay usable, see "What stays the same" in course-format.md. Never change the course to make this pass."""
    FIRST = ROOT / "tests/courses/format-1-first"

    def test_the_first_course_is_still_valid(self):
        self.assertEqual(course.check(self.FIRST)[0], [])
        self.assertEqual(course.skill_states(self.FIRST), [])

    def test_unknown_keys_and_a_newer_format(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary) / "course"
            shutil.copytree(self.FIRST, folder)
            file = folder / "course.json"
            old = json.loads(file.read_text(encoding="utf-8"))
            file.write_text(json.dumps(old | {"works": ["x"], "from_the_future": {"a": 1}}), encoding="utf-8")
            self.assertEqual(course.check(folder)[0], [])
            file.write_text(json.dumps(old | {"format": 2}), encoding="utf-8")
            self.assertTrue(any("needs a newer version" in p for p in course.check(folder)[0]))


class Skills(Case):
    LAST = "| 2026-12-30 | [M01 Missing values](<modules/M01 Missing values.md>) | Passed: explained `NOT IN` on a new case | | 2027-01-06 |"

    def set_skills(self, *skills):
        file = self.folder / "course.json"
        file.write_text(json.dumps(json.loads(file.read_text(encoding="utf-8")) | {"skills": list(skills)}), encoding="utf-8")

    def missing(self):
        return [m for _, _, m, _ in course.skill_states(self.folder)]

    def review(self, day, again=""):
        self.change("progress.md", self.LAST, f"{self.LAST}\n| {day} | M01 Missing values | kept | | {again} |")

    def test_waits_for_every_module_and_review(self):
        self.assertEqual(self.missing(), [["M01 has a review on 2027-01-06", "M02 is not passed"]])

    def test_ready_after_a_month(self):
        self.set_skills({"name": "SQL", "modules": ["M01"]})
        self.review("25.01.2027")  # 28 days after 2026-12-28
        self.assertEqual(self.missing(), [[]])

    def test_too_early_or_still_shaky(self):
        self.set_skills({"name": "SQL", "modules": ["M01"]})
        for day, again, words in (("2027-01-24", "", "not checked again"), ("2027-02-10", "2027-02-12", "review on 2027-02-12")):
            with self.subTest(day):
                self.review(day, again)
                self.assertIn(words, self.missing()[0][0])
                shutil.copy(EXAMPLE / "progress.md", self.folder / "progress.md")

    def test_late_checks_do_not_hold_a_skill_back(self):
        self.set_skills({"name": "SQL", "modules": ["M01"]})
        self.review("2027-01-30", "2027-03-30")
        self.assertEqual(self.missing(), [[]])
        self.change("progress.md", "| 2027-03-30 |", "| 2027-03-30 |\n| 2027-03-30 | M01 Missing values | | forgotten | 2027-04-01 |")
        self.assertEqual(self.missing(), [["M01 has a review on 2027-04-01"]])

    def test_a_long_wait_too_early_is_no_late_check(self):
        self.set_skills({"name": "SQL", "modules": ["M01"]})
        self.review("2027-01-06", "2027-03-30")
        self.assertEqual(self.missing(), [["M01 has a review on 2027-03-30"]])

    def test_notes_a_missing_late_check(self):
        self.review("2027-01-30")
        self.assertTrue(any("late checks" in h for h in course.check(self.folder)[1]))
        self.change("progress.md", "| 2027-01-30 |", "| 2027-09-30 |")
        self.assertFalse(any("late checks" in h for h in course.check(self.folder)[1]))

    def test_an_older_confirmation_is_right_while_a_part_is_open(self):
        def noted():
            return any("newer journal row" in h for h in course.check(self.folder)[1])
        self.review("2027-01-06", "2027-01-08")
        self.assertTrue(noted())
        self.change("course.json", '"record"', '"helped": {"M01": "the last query"}, "record"')
        self.assertFalse(noted())

    def test_hints_have_to_be_made_up_for(self):
        self.set_skills({"name": "SQL", "modules": ["M01"]})
        self.review("2027-01-30")
        self.change("course.json", '"skills"', '"helped": {"M01": "the last query"}, "skills"')
        self.assertIn("partly done with hints: the last query", self.missing()[0][0])

    def test_a_tick_without_journal_is_not_enough(self):
        self.set_skills({"name": "SQL", "modules": ["M02"]})
        self.change("progress.md", "- [ ] [M02", "- [x] [M02")
        self.change("modules/M02 Joins that lie.md", "- [ ] you", "- [x] you")
        self.assertIn("not checked again", self.missing()[0][0])

    def test_command(self):
        def run():
            done = subprocess.run([sys.executable, course.__file__, "skills", str(self.folder)], capture_output=True, encoding="utf-8")
            self.assertEqual(done.returncode, 0, done.stderr)
            return done.stdout
        self.assertTrue(run().startswith("WAITS"))
        self.review("2027-01-30")
        self.set_skills({"name": "SQL für alle", "modules": ["M01"]}, {"name": "Old", "modules": ["M02"], "offered": True})
        self.assertEqual(run().splitlines(), ["READY    SQL für alle (M01)", "OFFERED  Old (M02)"])
        self.set_skills()
        self.assertIn("names no skills", run())

    def test_faulty_lists(self):
        self.set_skills({"name": "SQL", "modules": ["M09"]})
        self.assertProblem("names M09")
        for skill in ("SQL", {"name": "SQL"}, {"name": " ", "modules": ["M01"]}, {"name": "SQL", "modules": []}, {"name": "SQL", "modules": "M01"}, {"name": "SQL", "modules": ["M01"], "offered": "yes"}):
            with self.subTest(skill):
                self.set_skills(skill)
                self.assertProblem("skills must be a list")


class Sources(Case):
    """Against a small local web server, so the tests need no internet."""

    def setUp(self):
        super().setUp()
        site = self.root / "site"
        site.mkdir()
        (site / "good.html").write_text("<p>The <code>count(*)</code>\nfunction &amp; friends</p>" + "<p>more text here</p>" * 40, encoding="utf-8")
        (site / "Köln_(Rhein).html").write_text("<p>eine Stadt am Rhein</p>" * 40, encoding="utf-8")
        (site / "traps.html").write_text("<p>It is unsafe to eat raw flour. In<b>effective</b> against mould. Bake at 2,5 Grad, at -18 degrees."
                                         " Yeast<sup>[<a>1</a>]</sup> and bacteria.</p><!-- a hidden remark here -->" + "<p>more text</p>" * 40, encoding="utf-8")
        (site / "old.html").write_bytes(("<meta charset='iso-8859-1'><p>Brötchen müssen gären</p>" * 20).encode("latin-1"))
        (site / "empty.html").write_text("<script>draw()</script>", encoding="utf-8")
        (site / "paper.pdf").write_bytes(b"%PDF")
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=site)
        self.enterContext(mock.patch.object(http.server.SimpleHTTPRequestHandler, "log_message"))
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.address = f"http://127.0.0.1:{server.server_port}"
        for page in self.folder.rglob("*.md"):
            page.unlink()

    def sources(self, name, wording, checked="2026-12-30"):
        row = f"| M01 | claim | [x]({self.address}/{name}) | {wording} | {checked} |"
        (self.folder / "evidence.md").write_text(row, encoding="utf-8")
        return course.check_sources(self.folder)

    def test_wording(self):
        self.assertEqual(self.sources("good.html", "the count(*) function & friends"), ([], []))
        self.assertIn("wording not found", self.sources("good.html", "an invented quotation")[0][0])

    def test_links_with_brackets_and_umlauts(self):
        self.assertEqual(self.sources("Köln_(Rhein).html", "eine Stadt am Rhein"), ([], []))
        self.assertEqual(course.URL.findall("[a](<https://x.org/a_(b)>), [c](https://x.org/d)"), ["https://x.org/a_(b)", "https://x.org/d"])

    def test_dead_and_unreadable(self):
        self.assertIn("does not exist", self.sources("gone.html", "some wording here")[0][0])
        for name in ("empty.html", "paper.pdf"):
            self.assertIn("cannot read this source", self.sources(name, "some wording here")[0][0])
            problems, hints = self.sources(name, "some wording here", "2026-12-30 by hand")
            self.assertEqual(problems, [])
            self.assertIn("not read by the script", hints[0])

    def test_videos_are_never_opened_and_need_a_person(self):
        with mock.patch.object(course.urllib.request, "urlopen", side_effect=AssertionError("opened")):
            for url in ("https://www.youtube.com/watch?v=x", "https://youtu.be/x?t=95"):
                for checked, problem in (("2026-12-30", True), ("2026-12-30 by hand", False)):
                    row = f"| M01 | claim | [x]({url}) | what is said there | {checked} |"
                    (self.folder / "evidence.md").write_text(row, encoding="utf-8")
                    self.assertEqual(bool(course.check_sources(self.folder)[0]), problem)

    def test_wording_means_the_same_words(self):
        for wrong in ("safe to eat raw flour", "effective against mould", "Bake at 25 Grad", "at 18 degrees", "a hidden remark here"):
            with self.subTest(wrong):
                self.assertIn("wording not found", self.sources("traps.html", wrong)[0][0])
        for right in ("unsafe to eat raw flour", "Ineffective against mould", "Bake at 2,5 Grad", "at -18 degrees", "Yeast and bacteria"):
            with self.subTest(right):
                self.assertEqual(self.sources("traps.html", right), ([], []))
        self.assertEqual(self.sources("old.html", "Bro\u0308tchen müssen gären"), ([], []))
        self.assertEqual(course.words("発酵する"), list("発酵する"))

    def test_a_site_that_does_not_exist(self):
        real = course.fetch
        with mock.patch.object(course, "fetch", lambda url: ("", "no such site") if "invented" in url else real(url)):
            self.sources("good.html", "function & friends more")
            row = "\n| M01 | claim | [y](https://invented.example/x) | some wording here | 2026-12-30 by hand |"
            with open(self.folder / "evidence.md", "a", encoding="utf-8") as file:
                file.write(row)
            self.assertIn("source does not exist: https://invented.example/x", course.check_sources(self.folder)[0])
        lookup = course.urllib.error.URLError(course.socket.gaierror())
        with mock.patch.object(course.urllib.request, "urlopen", side_effect=lookup):
            self.assertEqual(course.fetch("https://invented.example/x"), ("", "no such site"))
        self.assertIn("could not be opened", course.fetch("http://[bad/")[1])

    def test_a_busy_site_is_asked_again(self):
        self.enterContext(mock.patch.object(course, "RETRY_SECONDS", 0))
        for answers, problem in (([("", "answered 429"), ("some wording here", "")], None), ([("", "answered 429")] * 2, "busy")):
            with self.subTest(problem), mock.patch.object(course, "fetch", side_effect=answers):
                problems = self.sources("good.html", "some wording here")[0]
                self.assertEqual(bool(problems), bool(problem))
                self.assertIn(problem or "", "".join(problems))

    def test_offline_says_so(self):
        with mock.patch.object(course, "fetch", return_value=("", "could not be opened: x")):
            self.assertIn("internet connection", self.sources("good.html", "some wording here")[0][0])

    def test_only_one_module(self):
        rows = [f"| {nr} | claim | [x]({self.address}/{page}) | {quote} | 2026-12-30 |" for nr, page, quote in
                (("M01", "good.html", "function & friends"), ("M02", "gone.html", "some wording here"))]
        (self.folder / "evidence.md").write_text("\n".join(rows), encoding="utf-8")
        self.assertEqual(course.check_sources(self.folder, "M01")[0], [])
        self.assertIn("does not exist", course.check_sources(self.folder, "M02")[0][0])

    def test_a_page_that_never_ends(self):
        with mock.patch.object(course, "PAGE_SECONDS", -1):
            self.assertEqual(course.fetch(f"{self.address}/good.html")[1], "took too long")


class Registry(Case):
    def setUp(self):
        super().setUp()
        patch = mock.patch.object(Path, "home", return_value=self.root)
        patch.start()
        self.addCleanup(patch.stop)
        self.enterContext(mock.patch("builtins.print"))

    def data(self):
        return json.loads(course.registry_file().read_text(encoding="utf-8"))

    def test_command_refuses_a_failing_course(self):
        self.enterContext(mock.patch.object(sys.stdout, "reconfigure", create=True))
        with mock.patch.object(course, "check_sources", return_value=(["wording not found"], [])):
            self.assertEqual(course.main(["register", str(self.folder)]), 1)
        self.assertFalse(course.registry_file().exists())
        with mock.patch.object(course, "check_sources", return_value=([], [])):
            self.assertEqual(course.main(["register", str(self.folder)]), 0)
        self.assertEqual(self.data()["active"], "sql-basics")

    def test_command_refuses_a_course_nobody_else_has_read(self):
        self.enterContext(mock.patch.object(sys.stdout, "reconfigure", create=True))
        self.enterContext(mock.patch.object(course, "check_sources", return_value=([], [])))
        self.enterContext(mock.patch.object(course, "check_labs", return_value=([], [])))
        self.change("evidence.md", "<!-- course:second-check", "<!-- ")
        self.assertEqual(course.main(["register", str(self.folder)]), 1)
        self.assertFalse(course.registry_file().exists())
        self.assertEqual(course.main(["register", str(self.folder), "--without-second-check"]), 0)

    def test_damaged_list_of_courses(self):
        course.registry_file().parent.mkdir()
        for text in ("", "[]", '{"courses": [1]}'):
            course.registry_file().write_text(text, encoding="utf-8")
            with self.assertRaisesRegex(SystemExit, "damaged"):
                course.load_registry()

    def test_register_twice_and_switch(self):
        course.register(self.folder)
        second = self.root / "second"
        shutil.copytree(self.folder, second)
        with self.assertRaises(SystemExit):
            course.register(second)
        file = second / "course.json"
        file.write_text(file.read_text(encoding="utf-8").replace('"sql-basics"', '"second"'), encoding="utf-8")
        course.register(second)
        course.register(second)
        self.assertEqual([c["id"] for c in self.data()["courses"]], ["sql-basics", "second"])
        self.assertEqual(self.data()["active"], "second")
        course.use("sql-basics")
        self.assertEqual(self.data()["active"], "sql-basics")
        with self.assertRaises(SystemExit):
            course.use("nothing")


class Menu(Case):
    def setUp(self):
        super().setUp()
        file = mock.patch.object(course, "registry_file", lambda: self.root / "home" / "courses.json")
        file.start()
        self.addCleanup(file.stop)

    def lines(self, day="2027-01-06"):
        return list(course.menu(course.iso_date(day)))

    def test_shows_what_is_due_and_next(self):
        course.save_registry({"active": "sql-basics", "courses": [{"id": "sql-basics", "path": self.folder.as_posix()}]})
        lines = self.lines()
        self.assertEqual(lines[0], "* sql-basics: SQL without surprises, 1 of 2 passed")
        self.assertIn("M01 Missing values", lines[1])
        self.assertIn("next: M02 Joins that lie", lines[2])
        self.assertEqual(lines[4:], ["    [x] M01 Missing values", "    [ ] M02 Joins that lie"])
        self.assertTrue(lines[3].strip().startswith("Stage 1"), lines[3])
        self.assertIn("nothing", self.lines("2027-01-05")[1])
        self.assertIn("check evidence again before teaching: M02", self.lines("2027-04-01")[3])

    def test_due_in_the_order_to_ask(self):
        text = "\n".join(f"| 2026-12-28 | {nr} | x | | {again} |" for nr, again in (
            ("M01", "2027-01-05"), ("M02", "2027-01-04"), ("M03", "2027-01-06"), ("M04", "2027-01-07"), ("M05", "2027-01-02")))
        due = course.due_reviews(text, {"M01": "M01 One"}, {"M01", "M02", "M03", "M04"}, {"M03": "a part"}, course.iso_date("2027-01-06"))
        self.assertEqual(list(due), ["M03 (partly with hints so far)", "M02 (since 2027-01-04)", "M01 One (since 2027-01-05)", "M05 (not passed yet, since 2027-01-02)"])

    def test_active_course_first_and_a_broken_one_does_not_hide_the_rest(self):
        course.save_registry({"active": "sql-basics", "courses": [
            {"id": "gone", "path": (self.root / "gone").as_posix()}, {"id": "sql-basics", "path": self.folder.as_posix()}]})
        lines = self.lines()
        self.assertTrue(lines[0].startswith("* sql-basics"))
        self.assertIn("gone: cannot be read", lines[-1])

    def test_no_course(self):
        self.assertEqual(self.lines(), [])


class Labs(Case):
    def labs(self, only=None):
        return course.check_labs(self.folder, only)[0]

    def test_example(self):
        self.assertEqual(self.labs(), [])
        self.assertEqual(sorted(p.name for p in (self.folder / "lab").iterdir()), sorted(p.name for p in (EXAMPLE / "lab").iterdir() if p.name != "__pycache__"))

    def test_faults(self):
        solved = (self.folder / "lab/solution/m02.sql").read_text(encoding="utf-8")
        for name, text, words in (
            ("solution/m02.sql", "-- name: revenue\nSELECT 1;", "M02: the solution does not pass"),
            ("m02.sql", solved, "M02: the tests pass before"),
            ("test_m02.py", "", "M02: the solution does not pass"),
        ):
            with self.subTest(name):
                file = self.folder / "lab" / name
                before = file.read_text(encoding="utf-8")
                file.write_text(text, encoding="utf-8")
                self.assertIn(words, "".join(self.labs("M02")))
                self.assertEqual(self.labs("M01"), [])
                file.write_text(before, encoding="utf-8")

    def test_a_solved_exercise_is_fine_once_learning_has_begun(self):
        shutil.copy(self.folder / "lab/solution/m01.sql", self.folder / "lab/m01.sql")
        self.assertEqual(self.labs("M01"), [])

    def test_a_command_that_does_not_exist(self):
        self.change("course.json", '["python", "-m", "unittest", "test_m02"]', '["no-such-program-here"]')
        self.assertIn("could not be run", self.labs("M02")[0])


class Lab(unittest.TestCase):
    def run_lab(self, **extra):
        return subprocess.run(
            [sys.executable, "-B", "-m", "unittest"], cwd=EXAMPLE / "lab",
            env={**os.environ, **extra}, capture_output=True, text=True,
        ).stderr

    def test_starter_fails_and_solution_passes(self):
        self.assertIn("FAILED (failures=5)", self.run_lab())
        self.assertIn("OK", self.run_lab(LAB_SOLUTION="1"))


if __name__ == "__main__":
    unittest.main()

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

    def test_finds_structural_faults(self):
        page = "modules/M02 Joins that lie.md"
        for name, old, new, words in (
            ("progress.md", "- [ ] [M02 Joins that lie]", "- [ ] [M02 Joins]", "page is missing"),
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
            ("evidence.md", "| returns the total number", "| one two three four five six seven eight nine ten returns the total number", "at most 15 words"),
            ("evidence.md", ", `SELECT 3 NOT IN (1, 2, NULL)`", "", "two independent proofs"),
            ("evidence.md", "[SQLite, aggregates](https://www.sqlite.org/lang_aggfunc.html) | returns", "everybody knows | returns", "needs a link"),
            ("evidence.md", "| OK | 2026-12-30 |", "| OK | 2999-01-01 |", "no valid date"),
            ("evidence.md", "| M02 |", "| X |", "M02 has 0 proven claims"),
            (page, "**Why:**", "![x](../media/gone.png)", "leads nowhere"),
            ("course.json", '"M02"', '"M05"', "built names M05"),
        ):
            with self.subTest(words):
                self.change(name, old, new)
                self.assertProblem(words)
                shutil.copy(EXAMPLE / name, self.folder / name)

    def test_course_without_evidence_is_refused(self):
        (self.folder / "evidence.md").unlink()
        self.assertProblem("evidence.md is missing")

    def test_open_credentials_do_not_need_a_next_module(self):
        self.change("progress.md", "- [ ] [M02", "- [x] [M02")
        self.change("progress.md", "**Next:**", "Done")
        self.change("progress.md", "## Journal", "- [ ] Some certificate, provider\n\n## Journal")
        self.assertEqual(course.check(self.folder)[0], [])

    def test_planned_modules(self):
        (self.folder / "modules" / "M02 Joins that lie.md").unlink()
        file = self.folder / "evidence.md"
        file.write_text("".join(x for x in file.read_text(encoding="utf-8").splitlines(True) if "| M02 |" not in x), encoding="utf-8")
        self.change("progress.md", "(<modules/M02 Joins that lie.md>)", "(<curriculum.md>)")
        self.change("curriculum.md", "(<modules/M02 Joins that lie.md>)", "(<progress.md>)")
        self.assertProblem("page is missing")
        self.change("course.json", '"built": ["M01", "M02"]', '"built": ["M01"], "planned": ["M02"]')
        problems, hints = course.check(self.folder)
        self.assertEqual(problems, [])
        self.assertIn("modules not written yet: M02", hints)
        self.change("course.json", '["M02"]', '["M01", "M02"]')
        self.assertProblem("take it out of planned")

    def test_wiki_links(self):
        self.change("start.md", "This is a small", "See [[curriculum#Stage 1|the plan]] and [[Nowhere]]. This is a small")
        problems, _ = course.check(self.folder)
        self.assertEqual(problems, ["start.md: link leads nowhere: [[Nowhere]]"])

    def test_templates_are_recognised_as_unfinished(self):
        shutil.copy(ROOT / "skills/new-course/templates/module.md", self.folder / "modules" / "M03 X.md")
        self.assertProblem("placeholder")


class Sources(Case):
    """Against a small local web server, so the tests need no internet."""

    def setUp(self):
        super().setUp()
        site = self.root / "site"
        site.mkdir()
        (site / "good.html").write_text("<p>The <code>count(*)</code>\nfunction &amp; friends</p>" + "<p>more text here</p>" * 40, encoding="utf-8")
        (site / "Köln_(Rhein).html").write_text("<p>eine Stadt am Rhein</p>" * 40, encoding="utf-8")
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

    def sources(self, name, wording):
        row = f"| M01 | claim | [x]({self.address}/{name}) | {wording} | 2026-12-30 |"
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
            problems, hints = self.sources(name, "some wording here")
            self.assertEqual(problems, [])
            self.assertIn("open by hand", hints[0])


class Registry(Case):
    def setUp(self):
        super().setUp()
        patch = mock.patch.object(Path, "home", return_value=self.root)
        patch.start()
        self.addCleanup(patch.stop)
        self.enterContext(mock.patch("builtins.print"))

    def data(self):
        return json.loads(course.registry_file().read_text(encoding="utf-8"))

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

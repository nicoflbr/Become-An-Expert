"""python -m unittest discover tests"""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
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
            ("course.json", '"M02"', '"M05"', "built names M05"),
        ):
            with self.subTest(words):
                self.change(name, old, new)
                self.assertProblem(words)
                shutil.copy(EXAMPLE / name, self.folder / name)

    def test_wiki_links(self):
        self.change("start.md", "This is a small", "See [[curriculum#Stage 1|the plan]] and [[Nowhere]]. This is a small")
        problems, _ = course.check(self.folder)
        self.assertEqual(problems, ["start.md: link leads nowhere: [[Nowhere]]"])

    def test_templates_are_recognised_as_unfinished(self):
        shutil.copy(ROOT / "skills/new-course/templates/module.md", self.folder / "modules" / "M03 X.md")
        self.assertProblem("placeholder")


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

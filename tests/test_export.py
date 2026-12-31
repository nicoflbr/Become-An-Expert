import json
import shutil
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "skills/new-course/scripts"))
import export  # noqa: E402

DAY = date(2026, 12, 31)


class Export(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name) / "Küche & Kurs"
        shutil.copytree(ROOT / "examples/sql-basics", self.folder, ignore=shutil.ignore_patterns("lab", "media", "exports"))

    def course(self, **values):
        file = self.folder / "course.json"
        file.write_text(json.dumps(json.loads(file.read_text(encoding="utf-8")) | values), encoding="utf-8")

    def test_only_passed_modules_and_no_gaps(self):
        page, name = export.build(self.folder, DAY)
        self.assertEqual(name, "learning-record-2026-12-31")
        for words in ("has passed 1 of 2 modules", "Interim record", "M01 Missing values", "last checked 2026-12-30", "2026-12-28 to 2026-12-30", "<code>NOT IN</code>", "not a recognised certificate", "met without help", 'class="blank"'):
            self.assertIn(words, page)
        for words in ("M02", "in the list | 2026", "Excel", "Newcomer", "Course completed", "partly with hints"):
            self.assertNotIn(words, page)

    def test_optional_details_are_escaped(self):
        self.course(learner="A <b>& B", works=["Report `x`"], goal="Know **it**", language="de-DE")
        page, name = export.build(self.folder, DAY)
        self.assertEqual(name, "lernnachweis-2026-12-31")
        for words in ("A &lt;b&gt;&amp; B", "<li>Report <code>x</code></li>", "Know it", "hat 1 von 2 Modulen", "Zwischenstand", "30.12.2026"):
            self.assertIn(words, page)
        self.assertNotIn('class="blank"', page)

    def test_hints_are_named(self):
        self.course(helped={"M01": "the `NOT IN` query", "M02": "not passed, so not shown"})
        page, _ = export.build(self.folder, DAY)
        self.assertIn("With hints, not yet shown alone: the <code>NOT IN</code> query", page)
        self.assertIn("except where hints are named", page)
        self.assertIn("1 partly with hints", page.split('class="details"')[0])
        for words in ("All criteria listed here were met without help", "not passed, so not shown"):
            self.assertNotIn(words, page)

    def test_whole_course(self):
        file = self.folder / "progress.md"
        file.write_text(file.read_text(encoding="utf-8").replace("- [ ]", "- [x]"), encoding="utf-8")
        page, _ = export.build(self.folder, DAY)
        for words in ("Course completed", "has passed all 2 modules", "M02 Joins that lie"):
            self.assertIn(words, page)
        self.assertNotIn("Interim record", page)

    def test_nothing_passed_yet(self):
        file = self.folder / "progress.md"
        file.write_text(file.read_text(encoding="utf-8").replace("- [x]", "- [ ]"), encoding="utf-8")
        with self.assertRaises(SystemExit):
            export.export(self.folder, DAY)
        self.assertFalse((self.folder / "exports").exists())

    def test_without_browser_it_is_a_page(self):
        with mock.patch.object(export.media, "find_browser", return_value=None):
            self.assertEqual(export.export(self.folder, DAY).suffix, ".html")

    @unittest.skipUnless(export.media.find_browser(), "no browser")
    def test_pdf(self):
        self.assertTrue(export.export(self.folder, DAY).read_bytes().startswith(b"%PDF"))


if __name__ == "__main__":
    unittest.main()

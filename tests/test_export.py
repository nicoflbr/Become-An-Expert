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
        for words in ("has passed 1 of 2 modules", "Interim record", "M01 Missing values", "Topics: NULL", "Practised in: Local SQLite", "Can explain", "not job experience", "last confirmed 2026-12-30", "Passed so far: M01 Missing values", "still open for 1 of 1", "2026-12-28 to 2026-12-30", "<code>NOT IN</code>", "not a recognised certificate", "met without help", 'class="blank"'):
            self.assertIn(words, page)
        for words in ("M02", "you predict", "Passed when", "in the list | 2026", "Excel", "Done in practice", "Write queries whose", "Newcomer", "Course completed", "partly with hints"):
            self.assertNotIn(words, page)

    def test_optional_details_are_escaped(self):
        self.course(learner="A <b>& B", works=["Report `x`", "Site: https://example.org/a?b=1&c=2.", "[My `tool`](https://example.org/my__file_(x))", "(see https://example.org/b)"], goal="Know **it**", language="de-DE", export={"language": "de"})
        page, name = export.build(self.folder, DAY)
        self.assertEqual(name, "lernnachweis-2026-12-31")
        for words in ("A &lt;b&gt;&amp; B", "<li>Report <code>x</code></li>", '<a href="https://example.org/a?b=1&amp;c=2">example.org/a?b=1&amp;c=2</a>.',
                      '<a href="https://example.org/my__file_(x)">My <code>tool</code></a>', '(see <a href="https://example.org/b">example.org/b</a>)', "hat 1 von 2 Modulen", "Zwischenstand", "30.12.2026"):
            self.assertIn(words, page)
        self.assertNotIn('class="blank"', page)

    def test_english_whatever_language_the_course_has(self):
        self.course(language="de", title="SQL ohne Überraschungen", export={"title": "SQL without surprises"})
        page, name = export.build(self.folder, DAY)
        self.assertEqual(name, "learning-record-2026-12-31")
        for words in ('<html lang="en">', "has passed 1 of 2 modules", "SQL without surprises"):
            self.assertIn(words, page)
        self.assertNotIn("Überraschungen", page)

    def test_hints_are_named(self):
        self.course(helped={"M01": "the `NOT IN` query", "M02": "not passed, so not shown"})
        page, _ = export.build(self.folder, DAY)
        self.assertIn("Part of the assessment was only passed with hints so far.", page)
        self.assertIn("except where the module says otherwise", page)
        self.assertIn("assessment partly with hints: 1", page.split('class="details"')[0])
        for words in ("All criteria were met without help", "query<", "not passed, so not shown"):
            self.assertNotIn(words, page)

    def test_whole_course(self):
        file = self.folder / "progress.md"
        file.write_text(file.read_text(encoding="utf-8").replace("- [ ]", "- [x]"), encoding="utf-8")
        page, _ = export.build(self.folder, DAY)
        for words in ("Course completed", "Course goal: Write queries whose", "has passed all 2 modules", "M02 Joins that lie"):
            self.assertIn(words, page)
        self.assertNotIn("Interim record", page)

    def test_words_of_the_record(self):
        self.course(record={"M01": {"title": "Missing <values>", "topics": "NULL", "explains": ["Everything"]}})
        page, _ = export.build(self.folder, DAY)
        for words in ("<h3>Missing &lt;values&gt;</h3>", "Topics: NULL"):
            self.assertIn(words, page)
        for words in ("Everything", "Can explain"):  # no claim without where it comes from
            self.assertNotIn(words, page)
        self.course(record={})
        page, _ = export.build(self.folder, DAY)
        self.assertIn("M01 Missing values", page)
        self.assertNotIn("Can explain", page)

    def test_neither_failed_reviews_nor_open_modules_count(self):
        file = self.folder / "progress.md"
        row = "| 2027-01-06 | [M01 Missing values](<modules/M01 Missing values.md>) | | forgotten | 2027-01-08 |\n"
        row += "| 2027-01-07 | [M02 Joins that lie](<modules/M02 Joins that lie.md>) | started | | 2027-01-09 |\n"
        file.write_text(file.read_text(encoding="utf-8").replace("\nReviews after", row + "\nReviews after"), encoding="utf-8")
        page, _ = export.build(self.folder, date(2027, 1, 8))
        self.assertIn("last confirmed 2026-12-30", page)
        self.assertIn("2026-12-28 to 2027-01-06", page)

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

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
        self.course(learner="A <b>& B", goal="Know **it**", language="de-DE", export={"language": "de"})
        page, name = export.build(self.folder, DAY)
        self.assertEqual(name, "lernnachweis-2026-12-31")
        for words in ("A &lt;b&gt;&amp; B", "hat 1 von 2 Modulen", "Zwischenstand", "30.12.2026"):
            self.assertIn(words, page)
        self.assertNotIn('class="blank"', page)

    def test_own_work_stays_out(self):
        self.course(works=["My tool: https://example.org/tool"])
        page, _ = export.build(self.folder, DAY)
        for words in ("Own work", "example.org/tool"):
            self.assertNotIn(words, page)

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

    def test_award_only_for_a_whole_course(self):
        self.assertEqual(export.award(self.folder, DAY), [])
        file = self.folder / "progress.md"
        file.write_text(file.read_text(encoding="utf-8").replace("- [ ]", "- [x]"), encoding="utf-8")
        self.course(title="SQL & `NULL`")
        files = export.award(self.folder, DAY)
        post = files[-1].read_text(encoding="utf-8")
        for words in ('"SQL & NULL": all 2 modules', "- Missing values\n- Joins that lie", "not a recognised certificate"):
            self.assertIn(words, post)
        if export.media.find_browser():
            self.assertTrue(files[0].read_bytes().startswith(b"\x89PNG"))

    def test_share_opens_folder_and_linkedin_only_after_the_last_module(self):
        with mock.patch.object(export, "show_file") as shown, mock.patch.object(export.webbrowser, "open") as opened, \
                mock.patch.object(export.media, "find_browser", return_value=None), mock.patch.object(export.sys, "stdout"):
            with self.assertRaises(SystemExit):
                export.main(["--share", str(self.folder)])
            opened.assert_not_called()
            file = self.folder / "progress.md"
            file.write_text(file.read_text(encoding="utf-8").replace("- [ ]", "- [x]"), encoding="utf-8")
            self.assertEqual(export.main(["--share", str(self.folder)]), 0)
        shown.assert_called_once_with(self.folder.resolve() / "exports")
        opened.assert_called_once_with(export.LINKEDIN)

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

    def test_a_late_check_is_not_open(self):
        file = self.folder / "progress.md"
        row = "| 2027-01-30 | [M01 Missing values](<modules/M01 Missing values.md>) | kept | | 2027-03-30 |\n"
        file.write_text(file.read_text(encoding="utf-8").replace("\nReviews after", row + "\nReviews after"), encoding="utf-8")
        self.assertNotIn("still open", export.build(self.folder, date(2027, 1, 30))[0])

    def test_nothing_passed_yet(self):
        file = self.folder / "progress.md"
        file.write_text(file.read_text(encoding="utf-8").replace("- [x]", "- [ ]"), encoding="utf-8")
        with self.assertRaises(SystemExit):
            export.export(self.folder, DAY)
        self.assertFalse((self.folder / "exports").exists())

    def test_without_browser_it_is_a_page(self):
        with mock.patch.object(export.media, "find_browser", return_value=None):
            self.assertEqual(export.export(self.folder, DAY).suffix, ".html")

    def test_a_browser_that_does_not_start(self):
        file = self.folder / "progress.md"
        file.write_text(file.read_text(encoding="utf-8").replace("- [ ]", "- [x]"), encoding="utf-8")
        with mock.patch.object(export.media, "find_browser", return_value="browser"), \
                mock.patch.object(export.media, "Browser", side_effect=export.media.NoStart("no")):
            self.assertEqual(export.export(self.folder, DAY).suffix, ".html")
            self.assertEqual([f.name for f in export.award(self.folder, DAY)], ["linkedin-post.txt"])

    def test_a_course_of_the_first_format(self):
        page, _ = export.build(ROOT / "tests/courses/format-1-first", DAY)
        self.assertIn("has passed 1 of 2 modules", page)

    @unittest.skipUnless(export.media.find_browser(), "no browser")
    def test_pdf(self):
        self.assertTrue(export.export(self.folder, DAY).read_bytes().startswith(b"%PDF"))


if __name__ == "__main__":
    unittest.main()

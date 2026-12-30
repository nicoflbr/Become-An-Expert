"""Needs Edge, Chrome or Chromium, otherwise the browser tests are skipped."""

import contextlib
import importlib.util
import io
import tempfile
import unittest
import wave
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).parent.parent
spec = importlib.util.spec_from_file_location("media", ROOT / "skills/new-course/scripts/media.py")
media = importlib.util.module_from_spec(spec)
spec.loader.exec_module(media)

STORY = """<!doctype html><html lang="en"><meta charset="utf-8"><style>.m { animation: m .3s both } @keyframes m { from { opacity: 0 } }</style>
<section data-say="One &amp; two."><p class="m">first</p></section>
<section data-say="Three."><p class="m">second</p></section></html>"""


class Media(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)

    def run_quiet(self, action, *arguments):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = action(*arguments)
        return code, out.getvalue()

    def write(self, name, text):
        file = self.folder / name
        file.write_text(text, encoding="utf-8")
        return file

    def test_sentences(self):
        self.assertEqual(media.sentences(" One &amp; two.\n Really? Yes! "), ["One & two.", "Really?", "Yes!"])

    def test_no_voice_means_no_file(self):
        text = self.write("a.txt", "Hello.")
        with mock.patch.object(media, "speak", return_value=False):
            code, said = self.run_quiet(media.speech, text, self.folder / "a.wav", "xx")
        self.assertEqual(code, 1)
        self.assertIn("no system voice", said)
        self.assertFalse((self.folder / "a.wav").exists())

    def test_story_needs_scenes_and_language(self):
        for page in ("<html lang='en'></html>", STORY.replace(' lang="en"', ""), STORY.replace("Three.", " ")):
            with self.assertRaises(SystemExit):
                media.video(self.write("s.html", page), self.folder / "s.mp4")

    @unittest.skipUnless(media.find_browser(), "no browser")
    def test_picture_and_its_faults(self):
        with self.assertRaisesRegex(SystemExit, "File not found"):
            media.picture(self.folder / "gone.html", self.folder / "new" / "gone.png")
        self.assertFalse((self.folder / "new" / "gone.png").exists())
        good = self.write("good.html", "<p>fine</p>")
        code, _ = self.run_quiet(media.picture, good, self.folder / "good.png")
        self.assertEqual(code, 0)
        self.assertTrue((self.folder / "good.png").read_bytes().startswith(b"\x89PNG"))
        bad = self.write("bad.html", "<p style='position:absolute;left:1590px;white-space:nowrap'>too far right</p>"
                         "<div data-box style='width:60px;height:20px;white-space:nowrap'>too long for the box</div><img src='gone.png'>")
        code, said = self.run_quiet(media.picture, bad, self.folder / "bad.png")
        self.assertEqual(code, 1)
        for words in ("leaves the picture", "leaves its box", "did not load"):
            self.assertIn(words, said)

    @unittest.skipUnless(media.find_browser(), "no browser")
    def test_video_without_voice_and_ffmpeg_becomes_a_page(self):
        with mock.patch.object(media, "speak", return_value=False), mock.patch.object(media, "find_ffmpeg", return_value=None):
            code, said = self.run_quiet(media.video, self.write("s.html", STORY), self.folder / "v.mp4")
        self.assertEqual(code, 0, said)
        self.assertTrue((self.folder / "v.check.png").exists())
        with media.Browser(1280, 720) as browser:
            browser.open(self.folder / "v.html")
            read = "[document.querySelector('.on p').textContent, getComputedStyle(document.querySelector('.on p')).opacity, document.querySelector('.course-caption').textContent]"
            # Forwards, and back again: finished animations must replay.
            for time, expected in ((1.9, ["first", "1", "One & two."]), (4.4, ["second", "1", "Three."]), (0, ["first", "0", "One & two."])):
                self.assertEqual(browser.run(f"courseSeek({time}), {read}"), expected)

    @unittest.skipUnless(media.find_browser() and media.find_ffmpeg(), "no browser or ffmpeg")
    def test_video_with_ffmpeg(self):
        with mock.patch.object(media, "speak", return_value=False):
            code, said = self.run_quiet(media.video, self.write("s.html", STORY), self.folder / "v.mp4")
        self.assertEqual(code, 0, said)
        self.assertIn(b"ftyp", (self.folder / "v.mp4").read_bytes()[:16])

    def test_wav_is_readable(self):
        with wave.open(io.BytesIO(media.wav(media.silence(1)))) as sound:
            self.assertEqual(sound.getnframes(), media.RATE)


if __name__ == "__main__":
    unittest.main()

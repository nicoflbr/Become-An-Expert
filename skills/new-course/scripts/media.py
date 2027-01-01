"""Makes pictures, narrated videos and speech for a course.

    python media.py tools [language]                what this computer can do
    python media.py picture <page.html> <out.png>   HTML or SVG to a picture
    python media.py video <story.html> <out.mp4>    animated story with voice and captions
    python media.py speech <text.txt> <out.wav> <language>

Standard library only. It drives an installed Edge, Chrome or Chromium without a
window, the voice of the operating system, and ffmpeg if there is one. Without
ffmpeg, `video` writes a page that plays in any browser instead of an .mp4.
It uploads nothing. The browser it starts cannot look up other addresses.
"""

import base64
import html
import io
import json
import os
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
import urllib.request
import wave
from pathlib import Path

WIDTH, HEIGHT, FPS = 1280, 720, 20
RATE = 22050
PAUSE = 0.35  # seconds between sentences
SCENE_END = 0.6  # seconds a scene stays after its last word

# ---------------------------------------------------------------- finding tools


def find_browser():
    names = ("msedge", "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome")
    places = [
        *(Path(os.environ.get(v, "/nowhere")) / p
          for v in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA")
          for p in ("Microsoft/Edge/Application/msedge.exe", "Google/Chrome/Application/chrome.exe")),
        Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
        Path("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"),
    ]
    return next((str(p) for p in places if p.is_file()), None) or next(filter(None, map(shutil.which, names)), None)


def find_ffmpeg():
    found = shutil.which("ffmpeg")
    if not found:
        try:
            import imageio_ffmpeg  # optional, brings its own ffmpeg

            found = imageio_ffmpeg.get_ffmpeg_exe()
        except (ImportError, RuntimeError):
            pass
    return found


# ---------------------------------------------------------------- voice

SAPI = r"""
param([string]$Job)
Add-Type -AssemblyName System.Speech
$data = Get-Content -LiteralPath $Job -Raw -Encoding UTF8 | ConvertFrom-Json
$speaker = New-Object System.Speech.Synthesis.SpeechSynthesizer
$voice = $speaker.GetInstalledVoices() | Where-Object { $_.Enabled -and $_.VoiceInfo.Culture.TwoLetterISOLanguageName -eq $data.language } | Select-Object -First 1
if (-not $voice) { exit 3 }
$speaker.SelectVoice($voice.VoiceInfo.Name)
if ($data.check) { exit 0 }
$format = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(22050, [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen, [System.Speech.AudioFormat.AudioChannel]::Mono)
for ($i = 0; $i -lt $data.texts.Count; $i++) {
  $speaker.SetOutputToWaveFile((Join-Path $data.folder "$i.wav"), $format)
  $speaker.Speak($data.texts[$i])
}
$speaker.Dispose()
"""


def speak(texts, language, folder, check=False):
    """One WAV per text. False if there is no voice for this language: a wrong voice teaches wrong sounds."""
    short = language.lower().split("-")[0]
    if sys.platform == "win32":
        script, job = folder / "speak.ps1", folder / "job.json"
        script.write_text(SAPI, encoding="utf-8")
        job.write_text(json.dumps({"language": short, "texts": texts, "folder": str(folder), "check": check}), encoding="utf-8")
        run = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script), str(job)], capture_output=True)
        return run.returncode == 0
    if sys.platform == "darwin":
        voices = subprocess.run(["say", "-v", "?"], capture_output=True, text=True).stdout
        voice = re.search(rf"^(.+?)\s+{re.escape(short)}[_-]", voices, re.M)
        command = voice and (lambda t, f: ["say", "-v", voice.group(1), "-o", f, "--data-format=LEI16@22050", "--", t])
    else:
        tool = shutil.which("espeak-ng") or shutil.which("espeak")
        listed = tool and subprocess.run([tool, f"--voices={short}"], capture_output=True, text=True).stdout
        command = listed and len(listed.splitlines()) > 1 and (lambda t, f: [tool, "-v", short, "-w", f, "--", t])
    if not command:
        return False
    if not check:
        for i, text in enumerate(texts):
            subprocess.run(command(text, str(folder / f"{i}.wav")), check=True, capture_output=True)
    return True


def read_wav(path):
    with wave.open(str(path), "rb") as sound:
        if (sound.getnchannels(), sound.getsampwidth(), sound.getframerate()) != (1, 2, RATE):
            raise SystemExit(f"Unexpected sound format from the system voice: {sound.getparams()}")
        return sound.readframes(sound.getnframes())


def wav(samples):
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as sound:
        sound.setnchannels(1)
        sound.setsampwidth(2)
        sound.setframerate(RATE)
        sound.writeframes(samples)
    return buffer.getvalue()


def silence(seconds):
    return b"\0\0" * round(seconds * RATE)


# ---------------------------------------------------------------- browser


class NoStart(SystemExit):
    """There is a browser, but it cannot be used here, for example under rules of a company."""


class Browser:
    """A headless browser, spoken to over its DevTools socket."""

    def __init__(self, width, height, scale=1):
        program = find_browser()
        if not program:
            raise SystemExit("No Edge, Chrome or Chromium found. Use a Mermaid diagram in the page instead.")
        self.profile = tempfile.mkdtemp(prefix="course-media-")
        # Containers and CI often lack the kernel feature the sandbox needs.
        extra = ["--no-sandbox"] if os.environ.get("CI") and sys.platform == "linux" else []
        self.process = subprocess.Popen(
            [program, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--mute-audio",
             # Only the page on this computer: no updates, no sync, no other address.
             "--disable-background-networking", "--disable-component-update", "--disable-sync", "--disable-default-apps",
             "--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE 127.0.0.1",
             "--remote-debugging-port=0", f"--user-data-dir={self.profile}", *extra, "about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        try:
            self.connect()
            self.call("Page.enable")
            self.call("Emulation.setDeviceMetricsOverride", width=width, height=height, deviceScaleFactor=scale, mobile=False)
        except BaseException:
            self.close()
            raise

    def connect(self):
        port_file = Path(self.profile) / "DevToolsActivePort"
        end = time.monotonic() + 30
        while True:
            try:
                port = int(port_file.read_text().splitlines()[0])
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=5) as answer:
                    page = next(t for t in json.load(answer) if t["type"] == "page")
                break
            except (OSError, ValueError, IndexError, StopIteration):
                if time.monotonic() > end:
                    raise NoStart("The browser did not start.") from None
                time.sleep(0.1)
        self.socket = socket.create_connection(("127.0.0.1", port), timeout=60)
        key = base64.b64encode(os.urandom(16)).decode()
        path = page["webSocketDebuggerUrl"].split(str(port), 1)[1]
        self.socket.sendall((f"GET {path} HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                             f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
        self.stream = self.socket.makefile("rb")
        if b"101" not in self.stream.readline():
            raise SystemExit("The browser refused the connection.")
        while self.stream.readline() not in (b"\r\n", b""):
            pass
        self.count = 0

    def send(self, text):
        data, mask = text.encode(), os.urandom(4)
        size = len(data)
        head = bytes([0x81, 0x80 | size]) if size < 126 else struct.pack("!BBH", 0x81, 0xFE, size) if size < 65536 else struct.pack("!BBQ", 0x81, 0xFF, size)
        repeated = (mask * (size // 4 + 1))[:size]
        masked = (int.from_bytes(data, "big") ^ int.from_bytes(repeated, "big")).to_bytes(size, "big")
        self.socket.sendall(head + mask + masked)

    def receive(self):
        parts = []
        while True:
            first, second = self.stream.read(2)
            size = second & 0x7F
            if size == 126:
                size = struct.unpack("!H", self.stream.read(2))[0]
            elif size == 127:
                size = struct.unpack("!Q", self.stream.read(8))[0]
            data = self.stream.read(size)
            if first & 0x0F in (0, 1):
                parts.append(data)
                if first & 0x80:
                    return json.loads(b"".join(parts))
            elif first & 0x0F == 8:
                raise SystemExit("The browser closed the connection.")

    def call(self, method, **params):
        self.count += 1
        self.send(json.dumps({"id": self.count, "method": method, "params": params}))
        while True:
            answer = self.receive()
            if answer.get("id") == self.count:
                if "error" in answer:
                    raise SystemExit(f"{method}: {answer['error']['message']}")
                return answer["result"]

    def run(self, script):
        result = self.call("Runtime.evaluate", expression=script, returnByValue=True, awaitPromise=True)
        if "exceptionDetails" in result:
            raise SystemExit(f"Error in the page: {result['exceptionDetails'].get('exception', {}).get('description', result['exceptionDetails']['text'])}")
        return result["result"].get("value")

    def open(self, file):
        if not Path(file).is_file():
            raise SystemExit(f"File not found: {file}")
        trouble = self.call("Page.navigate", url=Path(file).resolve().as_uri()).get("errorText")
        if trouble:
            raise SystemExit(f"{file} could not be opened: {trouble}")
        self.run("new Promise(done => { const wait = () => document.readyState === 'complete' && location.href !== 'about:blank' ? document.fonts.ready.then(() => done(true)) : setTimeout(wait, 20); wait() })")

    def picture(self, kind="png"):
        options = {"quality": 90} if kind == "jpeg" else {}
        return base64.b64decode(self.call("Page.captureScreenshot", format=kind, **options)["data"])

    def close(self):
        for link in (getattr(self, "stream", None), getattr(self, "socket", None)):
            if link:
                link.close()
        self.process.terminate()
        try:
            self.process.wait(10)
        except subprocess.TimeoutExpired:
            self.process.kill()
        shutil.rmtree(self.profile, ignore_errors=True)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


# Text that leaves the picture or its box, and pictures that did not load.
FAULTS = """(() => {
  const faults = [], w = innerWidth, h = innerHeight
  for (const img of document.images) if (!img.naturalWidth) faults.push('image did not load: ' + img.getAttribute('src'))
  const walk = document.createTreeWalker(document.body || document.documentElement, NodeFilter.SHOW_TEXT)
  while (walk.nextNode()) {
    const node = walk.currentNode, parent = node.parentElement
    if (!node.data.trim() || !parent.checkVisibility({ opacityProperty: true, visibilityProperty: true }) || parent.closest('script,style,title')) continue
    const range = document.createRange(); range.selectNodeContents(node)
    const box = range.getBoundingClientRect(), words = node.data.trim().slice(0, 40)
    if (!box.width) continue
    if (box.left < -1 || box.top < -1 || box.right > w + 1 || box.bottom > h + 1) faults.push('text leaves the picture: ' + words)
    const holder = parent.closest('[data-box]')
    if (holder) { const b = holder.getBoundingClientRect()
      if (box.left < b.left - 1 || box.right > b.right + 1 || box.top < b.top - 1 || box.bottom > b.bottom + 1) faults.push('text leaves its box: ' + words) }
  }
  return faults
})()"""

# ---------------------------------------------------------------- commands


def folder_for(target):
    Path(target).resolve().parent.mkdir(parents=True, exist_ok=True)


def picture(source, target):
    folder_for(target)
    with Browser(1600, 900) as browser:
        browser.open(source)
        faults = browser.run(FAULTS)
        Path(target).write_bytes(browser.picture())
    for fault in faults:
        print(f"ERROR  {fault}")
    print(f"Written: {target}. Look at it before you use it.")
    return 1 if faults else 0


STAGE = """
(() => {
  const scenes = [...document.querySelectorAll('section[data-say]')], plan = __PLAN__
  const caption = document.createElement('div')
  caption.className = 'course-caption'
  document.body.append(caption)
  const style = document.createElement('style')
  style.textContent = `section[data-say]{position:absolute;inset:0;visibility:hidden}section[data-say].on{visibility:visible}
    .course-caption{position:absolute;left:50%;bottom:26px;transform:translateX(-50%);max-width:86%;padding:10px 22px;border-radius:12px;
    background:#0b1218e6;color:#fff;font:600 25px/1.35 system-ui,sans-serif;text-align:center;z-index:99}.course-caption:empty{display:none}`
  document.head.append(style)
  // Kept from the start: the browser forgets finished animations, but every scene replays its own.
  const moves = document.getAnimations().map(a => ({ a, end: a.effect.getComputedTiming().endTime, scene: scenes.indexOf(a.effect.target.closest('section[data-say]')) }))
  // Returns a name for the picture while nothing moves, so equal frames are drawn once.
  window.courseSeek = t => {
    let now = plan.findLastIndex(s => t >= s.start)
    if (now < 0) now = 0
    scenes.forEach((s, i) => s.classList.toggle('on', i === now))
    const inside = (t - plan[now].start) * 1000
    for (const { a } of moves) { a.pause(); a.currentTime = inside }
    const said = plan[now].lines.findLast(l => t >= l.start && t < l.end + 0.3)
    if (caption.textContent !== (said ? said.text : '')) caption.textContent = said ? said.text : ''
    return moves.some(m => (m.scene === now || m.scene < 0) && inside < m.end) ? '' : now + caption.textContent
  }
  courseSeek(0)
})()
"""

PLAYER = """
(() => {
  const sound = new Audio('data:audio/wav;base64,__SOUND__')
  const button = document.createElement('button')
  button.textContent = '\\u25B6'
  button.style.cssText = 'position:fixed;left:16px;bottom:16px;z-index:100;font-size:22px;width:52px;height:52px;border-radius:50%;border:0;cursor:pointer'
  const toggle = () => sound.paused ? sound.play() : sound.pause()
  button.onclick = toggle
  addEventListener('keydown', e => {
    if (e.key === ' ') { e.preventDefault(); toggle() }
    if (e.key === 'ArrowLeft') sound.currentTime = Math.max(0, sound.currentTime - 5)
    if (e.key === 'ArrowRight') sound.currentTime += 5
  })
  document.body.append(button)
  const fit = () => { document.body.style.transformOrigin = '0 0'; document.body.style.transform = `scale(${Math.min(innerWidth / __WIDTH__, innerHeight / __HEIGHT__)})` }
  addEventListener('resize', fit); fit()
  const draw = () => { courseSeek(sound.currentTime); button.style.opacity = sound.paused ? 1 : 0.25; button.textContent = sound.paused ? '\\u25B6' : '\\u275A\\u275A'; requestAnimationFrame(draw) }
  draw()
})()
"""


def sentences(text):
    text = re.sub(r"\s+", " ", html.unescape(text)).strip()
    return [s for s in re.split(r"(?<=[.!?。！？])\s+", text) if s]


def video(source, target):
    source, target = Path(source), Path(target)
    folder_for(target)
    page = source.read_text(encoding="utf-8")
    said = [sentences(m[1]) for m in re.findall(r"<section\b[^>]*?\bdata-say=([\"'])(.*?)\1", page, re.S)]
    if not said:
        raise SystemExit('The story needs scenes: <section data-say="What is said.">')
    if not all(said):
        raise SystemExit('A scene has nothing to say: fill its data-say.')
    found = re.search(r"<html[^>]*\blang=[\"']([\w-]+)", page)
    if not found:
        raise SystemExit('The story needs its language: <html lang="en">')
    lines = [line for scene in said for line in scene]
    with tempfile.TemporaryDirectory(prefix="course-voice-") as temporary:
        folder = Path(temporary)
        voice = speak(lines, found[1], folder)
        # Without a voice the captions stay long enough to read.
        clips = [read_wav(folder / f"{i}.wav") if voice else silence(max(2, len(line) / 14)) for i, line in enumerate(lines)]
    if not voice:
        print(f"NOTE   no system voice for '{found[1]}': the video has captions but no speech")

    samples, plan, clips = b"", [], iter(clips)
    clock = lambda: len(samples) / 2 / RATE  # noqa: E731
    for scene in said:
        entry = {"start": clock(), "lines": []}
        for line in scene:
            start, clip = clock(), next(clips)
            samples += clip
            entry["lines"].append({"text": line, "start": start, "end": clock()})
            samples += silence(PAUSE)
        samples += silence(SCENE_END)
        plan.append(entry)
    length = clock()
    stage = STAGE.replace("__PLAN__", json.dumps(plan).replace("</", "<\\/"))
    ffmpeg = find_ffmpeg()

    if not ffmpeg:
        target = target.with_suffix(".html")
        player = PLAYER.replace("__SOUND__", base64.b64encode(wav(samples)).decode()).replace("__WIDTH__", str(WIDTH)).replace("__HEIGHT__", str(HEIGHT))
        target.write_text(f"{page}\n<script>{stage}{player}</script>\n", encoding="utf-8")
        print("NOTE   no ffmpeg: wrote a page that plays in the browser instead of an .mp4")

    faults = []
    with Browser(WIDTH, HEIGHT) as browser, tempfile.TemporaryDirectory(prefix="course-sound-") as temporary:
        browser.open(source)
        browser.run(stage)
        for scene in plan:
            # Checked while the last sentence is spoken: everything has arrived by then.
            browser.run(f"courseSeek({scene['lines'][-1]['end'] - 0.05})")
            faults += [f for f in browser.run(FAULTS) if f not in faults]
        frames = sheet(browser, plan, target)
        if ffmpeg:
            sound = Path(temporary) / "sound.wav"
            sound.write_bytes(wav(samples))
            encoder = subprocess.Popen(
                [ffmpeg, "-v", "error", "-y", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "mjpeg", "-i", "-", "-i", str(sound),
                 "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "21", "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", str(target)],
                stdin=subprocess.PIPE,
            )
            shown, frame = "", b""
            for n in range(round(length * FPS)):
                still = browser.run(f"courseSeek({n / FPS})")
                if not still or still != shown:
                    frame = browser.picture("jpeg")
                shown = still
                encoder.stdin.write(frame)
            encoder.stdin.close()
            if encoder.wait():
                raise SystemExit("ffmpeg failed.")
    for fault in faults:
        print(f"ERROR  {fault}")
    print(f"Written: {target} ({length:.0f} s). Look at {frames} before you use it.")
    return 1 if faults else 0


def sheet(browser, plan, target):
    """One picture per scene on a contact sheet, so the video can be reviewed by eye."""
    pictures = []
    for scene in plan:
        middle = scene["lines"][len(scene["lines"]) // 2]
        for moment in (middle["start"] + 0.2, scene["lines"][-1]["end"] - 0.05):
            browser.run(f"courseSeek({moment})")
            pictures.append(base64.b64encode(browser.picture("jpeg")).decode())
    rows = -(-len(pictures) // 4)
    with tempfile.TemporaryDirectory(prefix="course-sheet-") as temporary, Browser(1600, rows * 225) as other:
        file = Path(temporary) / "sheet.html"
        file.write_text("<body style='margin:0;display:grid;grid-template-columns:repeat(4,400px)'>" + "".join(
            f"<img width=400 height=225 src='data:image/jpeg;base64,{p}'>" for p in pictures), encoding="utf-8")
        other.open(file)
        out = target.with_name(target.stem + ".check.png")
        out.write_bytes(other.picture())
    return out


def speech(source, target, language):
    folder_for(target)
    lines = sentences(Path(source).read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory(prefix="course-voice-") as temporary:
        folder = Path(temporary)
        if not speak(lines, language, folder):
            print(f"ERROR  no system voice for '{language}' on this computer")
            return 1
        Path(target).write_bytes(wav(silence(PAUSE).join(read_wav(folder / f"{i}.wav") for i in range(len(lines)))))
    print(f"Written: {target}")
    return 0


def tools(language="en"):
    with tempfile.TemporaryDirectory() as temporary:
        voice = speak([], language, Path(temporary), check=True)
    print(f"pictures: {'yes' if find_browser() else 'no, needs Edge, Chrome or Chromium'}")
    print(f"voice for {language}: {'yes' if voice else 'no, videos get captions only'}")
    print(f"video as mp4: {'yes' if find_ffmpeg() else 'no ffmpeg, videos become pages that play in the browser'}")
    return 0


def main(arguments):
    sys.stdout.reconfigure(encoding="utf-8")
    match arguments:
        case ["tools", *rest] if len(rest) < 2:
            return tools(*rest)
        case ["picture", source, target]:
            return picture(source, target)
        case ["video", source, target]:
            return video(source, target)
        case ["speech", source, target, language]:
            return speech(source, target, language)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

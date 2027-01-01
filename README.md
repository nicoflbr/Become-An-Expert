<div align="center">

<img src="docs/images/banner.png" alt="Become an Expert. Pick a topic. Get a real course. Become good at it." width="100%">

**A plugin for Claude Code that builds a hands-on course on any topic, proves what it teaches,<br>and tutors you until you can do it without help.**

[![Tests](https://github.com/nicoflbr/Become-An-Expert/actions/workflows/tests.yml/badge.svg)](https://github.com/nicoflbr/Become-An-Expert/actions/workflows/tests.yml)
[![Latest release](https://img.shields.io/github/v/release/nicoflbr/Become-An-Expert?color=3f8f50&label=release)](https://github.com/nicoflbr/Become-An-Expert/releases/latest)
[![Claude Code plugin](https://img.shields.io/badge/Claude%20Code-plugin-d97757)](https://code.claude.com/docs/en/overview)
[![MIT license](https://img.shields.io/badge/license-MIT-3f8f50)](LICENSE)

[**Quick start**](#quick-start) · [Example course](examples/sql-basics/start.md) · [How it works](#how-it-works) · [Is it true?](#is-it-true) · [Learning record](#learning-record) · [FAQ](#faq)

</div>

Asking an AI to explain something feels like learning. A week later little is left, and nobody checked whether the explanation was true. This plugin turns the same AI into a course with proof, practice and a tutor who does not let you off easily.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/session-dark.png">
  <img src="docs/images/session-light.png" alt="A learning session: the tutor asks a review question, the learner answers with a reason, the panel shows level, reviews and stages">
</picture>

## Features

<table>
<tr>
<td width="50%" valign="top"><b>🔎 Proof you can check</b><br>Claims are listed with their source and the exact wording. A script looks for the wording, a fresh reader checks whether it proves the claim.</td>
<td width="50%" valign="top"><b>🛠️ You do it yourself</b><br>Every topic gets a lab with planted faults: build, predict, break, repair. The tutor gives hints, not solutions.</td>
</tr>
<tr>
<td valign="top"><b>✅ Passed means passed</b><br>Two to four criteria per module, fixed before the exercises are built and ticked one by one, without help. What needed a hint is tested again on another day.</td>
<td valign="top"><b>🔁 Made to stick</b><br>Reviews after 2 days, 1 week and 1 month, late checks after 3 and 9 months. Always a new case, and never a pile: at most three short ones per session.</td>
</tr>
<tr>
<td valign="top"><b>🎓 Something to show</b><br>A learning record as PDF: what you did, where you practised it and what you can explain.</td>
<td valign="top"><b>📁 It is yours</b><br>A course is a folder of Markdown on your computer, readable anywhere, for example in Obsidian.</td>
</tr>
</table>

**Not only for code.** A lab is whatever lets you do the real thing safely: role play for a language, invented case files for law or history, a measured log for a craft.

## Quick start

You need [Claude Code](https://code.claude.com/docs/en/overview) 2.1.275 or later. Python 3.11 or newer is recommended, it runs the checks.

**1. Install** in a terminal session of Claude Code:

```
/plugin install become-an-expert --marketplace nicoflbr/Become-An-Expert
```

**2. Build a course.** Say what you want to be able to do:

```
/become-an-expert:new-course I want to run a small company network safely on my own
```

**3. Learn.** Just send it and pick what is due or comes next:

```
/become-an-expert:learn
```

A small topic, such as regular expressions, gets a short course: three questions, one or two modules, the same proof.

> [!NOTE]
> **This is an early version.** Two full courses with 35 modules have been built with it, but nobody has learned one through to the end yet. Building is thorough on purpose and uses a noticeable part of your Claude usage, learning sessions need far less. Please [report](https://github.com/nicoflbr/Become-An-Expert/issues) what does not work.

<details>
<summary><b>Using the desktop app</b></summary><br>

The desktop app on the same computer uses the plugin too, in new local sessions. To manage it there, click **+** next to the prompt box and open the plugin browser.

</details>

## How it works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/flow-dark.png">
  <img src="docs/images/flow-light.png" alt="From goal to course: goal, research, outline, build, check. Nothing is built before you approve the outline. Then you learn, with reviews after 2 days, 1 week and 1 month, and late checks after 3 and 9 months">
</picture>

Each module follows the same path:

| Step | What happens |
|---|---|
| **Look** | one picture, only what the first task needs |
| **Recall** | short questions about earlier modules |
| **Build** | do it yourself and predict every result first |
| **Break** | find planted faults, because experts are recognised by how they search |
| **Explain** | tell it from memory and defend a decision |
| **Pass** | two to four fixed criteria, written before the exercises and ticked one by one |

### See a real one

The [example course on SQL](examples/sql-basics/start.md) has two modules you can read right here:
[a module](examples/sql-basics/modules/M01%20Missing%20values.md) · [its lab](examples/sql-basics/lab) · [the evidence](examples/sql-basics/evidence.md) · [the progress file](examples/sql-basics/progress.md)

<table>
<tr>
<td width="50%" valign="top"><img src="docs/images/story.gif" alt="Animated story: a guard with a list of names cannot decide about a guest, because one line on the list is unknown"><br><b>Stories</b>, animated and narrated. This one runs faster and without sound, here is the <a href="examples/sql-basics/media/m01-story.mp4">original</a>.</td>
<td width="50%" valign="top"><img src="examples/sql-basics/media/m01-filter.png" alt="A picture from the example course: a filter has three answers, and only one of them keeps the row"><br><b>Pictures</b>, one idea each, drawn where a picture shows more than words.</td>
</tr>
</table>

<details>
<summary><b>What pictures, videos and sound need</b></summary><br>

Everything is made on your computer from a page Claude writes. The scripts upload nothing, and the browser they start in the background cannot look up other addresses.

| You have | You get |
|---|---|
| Python and Edge, Chrome or Chromium | pictures and animated stories with captions |
| a system voice for the course language | the stories are spoken, on Windows, macOS and Linux (espeak-ng) |
| [ffmpeg](https://ffmpeg.org/) | the stories are `.mp4` files, otherwise pages that play in the browser |
| none of these | diagrams in the text |

The voice has been tried on Windows so far, macOS and Linux still need a test.

</details>

## Is it true?

A learner cannot tell a wrong fact from a right one, so truth comes before everything else here.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/proof-dark.png">
  <img src="docs/images/proof-light.png" alt="The course says that a row whose condition is NULL is dropped by WHERE. The evidence file quotes the SQLite documentation. A script checks whether the wording is on the page, then a fresh reader checks whether it really proves the claim. If one of them says no, the claim is corrected or removed">
</picture>

- **Two proofs for risky claims** about health, law, money or safety.
- **A second check** by a fresh agent that did not write the course. In two courses with 35 modules the script found nothing left to fix, the fresh readers still reported 99 points, from imprecise wording to missing proof. Reading the corrections once more brought up 28 more.
- **Registering is a gate.** A course with a dead source, or a lab whose solution fails its own tests, is refused.

<details>
<summary><b>More safeguards</b></summary><br>

- **The second check is part of the gate.** It is the only point you can overrule, and the tutor tells you what that means.
- **Built in advance, checked again in time.** If the evidence of your next module is older than 90 days, the tutor opens its sources again before teaching it.
- **What the script cannot read**, Claude has to open itself and mark as read by hand.
- **Videos and podcasts** give ideas. What they claim is proven elsewhere, and nothing is downloaded from YouTube.
- **While you learn**, the tutor looks things up before stating them, says "I don't know for certain", and corrects the course openly.

</details>

This lowers the risk, it does not remove it: a course [can still contain mistakes](#faq).

## Learning record

<p align="center"><img src="docs/images/record.png" alt="Learning record of the example course, laid out like a certificate: name, course, one of two modules passed, period, date and who assessed it" width="720"></p>

<p align="center"><img src="docs/images/completed.png" alt="Picture for a post after the last module: course completed, name of the course, name of the learner, all modules passed, beside the learning record" width="720"></p>

One click in the panel writes a PDF with this first page. The pages after it say for each passed module what you did, where you practised it and what you can explain. It is in English, whatever language your course has. German is possible too.

- **A finish worth sharing.** After the last module the tutor congratulates you, opens the record and hands you a picture and a text for LinkedIn. You post it yourself, or not at all.
- **Honest by design.** Simulated stays simulated, parts done with hints are named, and it claims no job experience.
- **Private by default.** Test questions, gaps, notes and points stay out. Your name appears only if you want it.
- **What it is for:** a talk with your manager, an application or your own overview. It is not a recognised certificate.

## The panel

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/panel-dark.png">
  <img align="right" src="docs/images/panel-light.png" alt="The panel, compact and with all modules: session time, level, next module with its pass criteria, reviews, what is due in another course, and stages" width="400">
</picture>

A learning session opens it by itself, `/course` does too.

- Time of this session
- Your level, named after your field
- The next module and due reviews, also those of your other courses
- All stages, with every module if you like
- **Export what I can do** writes the learning record

Labels are in English or German. The course itself can be in any language.

No streaks and no pressure.

<sub>Drawn from the panel's own code with example data. Fonts and colours follow your app. The chat text further up is an example.</sub>

<br clear="both">

## FAQ

<details>
<summary><b>Can I have several courses?</b></summary><br>

Yes. The last one you built is active. Name another one when you start a session, and the tutor switches.

</details>

<details>
<summary><b>Can a course contain mistakes?</b></summary><br>

Yes. Claude can be wrong even with sources. The evidence file, the script and the review lower the risk but do not remove it: a script finds an invented quote, but not a misunderstood one, and not a sentence that is missing from the evidence file. The second check looks for exactly these, but it is an AI too and can miss some. For health, law, money and electricity, ask a professional.

</details>

<details>
<summary><b>Does it adapt to how I learn?</b></summary><br>

Yes. You say whether you like to try, see an example or read first, which material you prefer and how long a session should be. After two modules the tutor asks what helped and adapts. It does not sort you into a "learning type": [a review of the research](https://digitalcommons.usf.edu/psy_facpub/1765/) found no adequate evidence that this helps. Practice and recall stay for everyone.

</details>

<details>
<summary><b>Will I really become an expert?</b></summary><br>

A course gives you a tested foundation and the habits of one. Real experience with real consequences still has to come on top.

</details>

<details>
<summary><b>Can I show what I learned?</b></summary><br>

The outline names certificates and free courses that fit, where they exist, and what they really prove. The tutor can also suggest a skill for your LinkedIn profile or CV, in English, once you have passed all its modules and still knew them after a month of reviews. You add it yourself, the plugin never touches your profile.

</details>

<details>
<summary><b>How do I update?</b></summary><br>

`claude plugin update become-an-expert@become-an-expert`. Automatic updates are off unless you turn them on for this marketplace under `/plugin`, **Marketplaces**.

</details>

<details>
<summary><b>How do I remove it?</b></summary><br>

`claude plugin uninstall become-an-expert`. Your courses stay. The list of courses is in `~/.become-an-expert` and can be deleted.

</details>

## Privacy

No account and no telemetry. The plugin has no server, and nothing it reads is sent to one.

- **Web:** the source check opens the pages your course cites, and research uses the web.
- **Pictures and videos** are made by your own Edge, Chrome or Chromium, started with updates, sync and address lookups switched off. In our test Edge still opened one connection of its own.
- **The panel** reads your list of courses, and the description and progress file of each, only while it is open. When a session starts, it also looks through that session's messages for the tutor's opening sentence, to reopen after a restart.
- **Claude:** what you type and what Claude reads goes to Claude as in any other session. Keep passwords and confidential work data out of your courses.

## Development

```
python -m unittest discover tests
claude plugin test .
claude plugin validate .
```

The file format is described in [course-format.md](skills/new-course/references/course-format.md), changes are in the [changelog](CHANGELOG.md). Ideas and faults are welcome as [issues](https://github.com/nicoflbr/Become-An-Expert/issues).

## License

[MIT](LICENSE). Not affiliated with Anthropic.

<div align="center">

<img src="docs/images/logo.svg" alt="" width="88" height="88">

# Become an Expert

**Pick a topic. Get a real course. Become good at it.**<br>
A plugin for Claude Code that builds a hands-on course on any topic, proves what it teaches, and tutors you until you can do it without help.

[![Tests](https://github.com/nicoflbr/Become-An-Expert/actions/workflows/tests.yml/badge.svg)](https://github.com/nicoflbr/Become-An-Expert/actions/workflows/tests.yml)
[![Latest release](https://img.shields.io/github/v/release/nicoflbr/Become-An-Expert?color=3f8f50&label=release)](https://github.com/nicoflbr/Become-An-Expert/releases/latest)
[![Claude Code plugin](https://img.shields.io/badge/Claude%20Code-plugin-d97757)](https://code.claude.com/docs/en/overview)
[![MIT license](https://img.shields.io/badge/license-MIT-3f8f50)](LICENSE)

[**Quick start**](#quick-start) · [Example course](examples/sql-basics/start.md) · [How it works](#how-it-works) · [FAQ](#faq) · [Changelog](CHANGELOG.md)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/session-dark.png">
  <img src="docs/images/session-light.png" alt="A learning session: the tutor asks a review question, the learner answers with a reason, the panel shows level, reviews and stages">
</picture>

</div>

## Why

Asking an AI to explain something feels like learning. A week later little is left, and nobody checked whether the explanation was true.

- **Proof you can check.** Claims are listed with their source and the exact wording. A script looks for the wording, a fresh reader checks whether it really proves the claim.
- **You do it yourself.** Every topic gets a lab with planted faults: build, predict, break, repair.
- **Passed means passed.** Two to four fixed criteria per module, met without help. What needed a hint is tested again on another day, with a new case, and the learning record says where parts were only done with hints.
- **Made to stick.** Reviews after 2 days, 1 week and 1 month, always with a new case.
- **It is yours.** A course is a folder of Markdown, readable anywhere, for example in Obsidian.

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

A small topic, such as regular expressions, gets a short course: three questions, one or two modules, the same proof.

**3. Learn.** Just send it and pick what is due or comes next:

```
/become-an-expert:learn
```

> [!IMPORTANT]
> This is an early version (0.6). A first full course with twelve modules has been built with it, but nobody has learned one through to the end yet. Building is thorough on purpose and uses a noticeable part of your Claude usage, learning sessions need far less. Please report what does not work.

<details>
<summary><b>Using the desktop app</b></summary><br>

The desktop app on the same computer uses the plugin too, in new local sessions. To manage it there, click **+** next to the prompt box and open the plugin browser.

</details>

## What a course looks like

From the [example course on SQL](examples/sql-basics/start.md), two modules you can read right here:

<table>
<tr>
<td width="50%" valign="top"><img src="docs/images/story.gif" alt="Animated story: a guard with a list of names cannot decide about a guest, because one line on the list is unknown"><br><b>Stories</b><br>Animated and narrated. This one runs faster and without sound, here is the <a href="examples/sql-basics/media/m01-story.mp4">original</a>.</td>
<td width="50%" valign="top"><img src="examples/sql-basics/media/m01-filter.png" alt="A picture from the example course: a filter has three answers, and only one of them keeps the row"><br><b>Pictures</b><br>One idea each, drawn where a picture shows more than words.</td>
</tr>
<tr>
<td width="50%" valign="top"><img src="docs/images/record.png" alt="Learning record of the example course, laid out like a certificate: name, course, goal, one of two modules passed, period, date and who assessed it"><br><b>Learning record</b><br>A PDF laid out like a certificate, followed by what you did, where you practised it and what you can explain. It says where parts were only done with hints, and claims no job experience. Useful for your manager or an application, but not a recognised certificate.</td>
<td width="50%" valign="top"><br><b>And in the folder</b>
<ul>
<li><a href="examples/sql-basics/modules/M01%20Missing%20values.md">A module</a>: goal, exercises, cheat sheet, pass criteria</li>
<li><a href="examples/sql-basics/lab">The lab</a>: tests that fail until you repair the queries</li>
<li><a href="examples/sql-basics/evidence.md">The evidence</a>: every claim with its proof</li>
<li><a href="examples/sql-basics/progress.md">Your progress</a>: journal, gaps, next review</li>
</ul></td>
</tr>
</table>

Not only for code. A lab is whatever lets you do the real thing safely: role play for a language, invented case files for law or history, a measured log for a craft.

## How it works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/flow-dark.png">
  <img src="docs/images/flow-light.png" alt="From goal to course: goal, research, outline, build, check. Nothing is built before you approve the outline. Then you learn, with reviews after 2 days, 1 week and 1 month">
</picture>

Each module follows the same path:

| Step | What happens |
|---|---|
| **Look** | one picture, only what the first task needs |
| **Recall** | short questions about earlier modules |
| **Build** | do it yourself and predict every result first |
| **Break** | find planted faults, because experts are recognised by how they search |
| **Explain** | tell it from memory and defend a decision |
| **Pass** | two to four fixed criteria, visible from the start |

## Is it true?

A learner cannot tell a wrong fact from a right one, so truth comes before everything else here.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/proof-dark.png">
  <img src="docs/images/proof-light.png" alt="The course says that a row whose condition is NULL is dropped by WHERE. The evidence file quotes the SQLite documentation. A script checks whether the wording is on the page, then a fresh reader checks whether it really proves the claim. If one of them says no, the claim is corrected or removed">
</picture>

- **Risky claims** about health, law, money or safety need two independent proofs.
- **A second check** by a fresh agent that did not write the course: does the source really say this, and which sentence has no proof? In two real courses with 35 modules the script found nothing left to fix, the fresh readers still reported 99 points, from imprecise wording to missing proof. The corrections were read once more, which brought up 28 more.
- **Registering is a gate.** Without the second check, with a dead source, or with a lab whose solution fails its own tests, a course is refused. You can overrule only the second check, and the tutor tells you what that means.
- **Built in advance, checked again in time.** If the evidence of your next module is older than 90 days, the tutor opens its sources again before teaching it.
- **What the script cannot read**, Claude has to open itself and mark as read by hand.
- **Videos and podcasts** give ideas. What they claim is proven elsewhere, and nothing is downloaded from YouTube.
- **While you learn**, the tutor looks things up before stating them, says "I don't know for certain", and corrects the course openly.

This lowers the risk, it does not remove it: see [Can a course contain mistakes?](#faq)

## The panel

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/panel-dark.png">
  <img align="right" src="docs/images/panel-light.png" alt="The panel, compact and with all modules: session time, level, next module, reviews and stages" width="400">
</picture>

A learning session opens it by itself, `/course` does too.

- Time of this session
- Your level, named after your field
- The next module and due reviews
- All stages, with every module if you like
- **Export what I can do** writes the learning record. Test questions, gaps, notes and points stay out. Your name appears only if you want it, otherwise there is a line to write it on

Labels are in English or German. The course itself can be in any language.

No streaks and no pressure.

<sub>Pictures are drawn from the panel's own code with example data. Fonts and colours follow your app, and the chat text is an example.</sub>

<br clear="both">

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

## FAQ

**Can I have several courses?** Yes. The last one you built is active. Name another one when you start a session, and the tutor switches.

**Can a course contain mistakes?** Yes. Claude can be wrong even with sources. The evidence file, the script and the review lower the risk but do not remove it: a script finds an invented quote, but not a misunderstood one, and not a sentence that is missing from the evidence file. The second check looks for exactly these, but it is an AI too and can miss some. For health, law, money and electricity, ask a professional.

**Does it adapt to how I learn?** Yes. You say whether you like to try, see an example or read first, which material you prefer and how long a session should be. After two modules the tutor asks what helped and adapts. It does not sort you into a "learning type": [a review of the research](https://digitalcommons.usf.edu/psy_facpub/1765/) found no adequate evidence that this helps. Practice and recall stay for everyone.

**Will I really become an expert?** A course gives you a tested foundation and the habits of one. Real experience with real consequences still has to come on top.

**Can I show what I learned?** The outline names certificates and free courses that fit, where they exist, and what they really prove. The tutor can also suggest a skill for your LinkedIn profile or CV, once you have passed all its modules and still knew them after a month of reviews. You add it yourself, the plugin never touches your profile.

**How do I update?** `claude plugin update become-an-expert@become-an-expert`. Automatic updates are off unless you turn them on for this marketplace under `/plugin`, **Marketplaces**.

**How do I remove it?** `claude plugin uninstall become-an-expert`. Your courses stay. The list of courses is in `~/.become-an-expert` and can be deleted.

## Privacy

The plugin has no account and no telemetry. The source check opens the web pages your course cites. Pictures and videos are made by your own Edge, Chrome or Chromium, started with updates, sync and address lookups switched off. In our test Edge still opened one connection of its own. The panel reads your list of courses, the course description and the progress file, only while it is open. When a session starts, it also looks through that session's messages for the tutor's opening sentence, to reopen after a restart. The plugin sends none of this anywhere. What you type and what Claude reads goes to Claude as in any other session, and research uses the web. Keep passwords and confidential work data out of your courses.

## Development

```
python -m unittest discover tests
claude plugin test .
claude plugin validate .
```

The file format is described in [course-format.md](skills/new-course/references/course-format.md). Ideas and faults are welcome as issues.

## License

[MIT](LICENSE). Not affiliated with Anthropic.

<h1 align="center"><img src="docs/images/logo.svg" alt="" width="96"><br>Become an Expert</h1>

<p align="center"><b>Pick a topic. Get a real course. Become good at it.</b><br>
A plugin for Claude Code that researches and builds a hands-on course on any topic, tutors you through it, and shows your progress beside the chat.</p>

<p align="center">
  <a href="https://github.com/nicoflbr/Become-An-Expert/actions/workflows/tests.yml"><img src="https://github.com/nicoflbr/Become-An-Expert/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <img src="https://img.shields.io/badge/Claude%20Code-plugin-d97757" alt="Claude Code plugin">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-3f8f50" alt="MIT license"></a>
</p>

<p align="center">
  <a href="#why">Why</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#is-it-true">Is it true?</a> ·
  <a href="#pictures-videos-and-sound">Media</a> ·
  <a href="#the-panel">The panel</a> ·
  <a href="#the-learning-record">Learning record</a> ·
  <a href="#faq">FAQ</a> ·
  <a href="#privacy">Privacy</a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/session-dark.png">
  <img src="docs/images/session-light.png" alt="A learning session: the tutor asks a review question, the learner answers with a reason, the panel shows level, reviews and stages">
</picture>

## Why

Asking an AI to explain something feels like learning. A week later little is left, and nobody checked whether the explanation was true.

Become an Expert is built around what is missing:

- **Proof for every claim.** Nothing is taught from memory. Each claim is listed with its source, the wording found there and the date, or with the command that proves it. A script opens the sources and looks for that wording. Without proof, no course.
- **A lab for any topic, with faults built in.** You build, predict, break and repair. Finding the planted fault is part of the course, in SQL as well as in a language or a craft.
- **Fixed pass criteria.** You see from the start what counts. A module is passed when you meet its criteria without help, and half right is half right.
- **Pictures, videos and sound.** Drawn, animated and spoken on your own computer, where they show more than words.
- **Progress beside the chat.** Level, next module and due reviews stay in view while you learn.

And what a good tutor does anyway: small hints instead of solutions, reviews after 2 days, 1 week and 1 month with new cases, no streaks and no pressure. A course is a folder of Markdown that belongs to you, readable anywhere, for example in Obsidian.

## Quick start

You need [Claude Code](https://code.claude.com/docs/en/overview). Python 3.11 or newer is recommended for the structure check.

**1. Install.** In a terminal session of Claude Code (2.1.275 or later):

```
/plugin install become-an-expert --marketplace nicoflbr/Become-An-Expert
```

The desktop app on the same computer uses it too, in new local sessions. To manage it there, click **+** next to the prompt box and open the plugin browser.

**2. Build a course.** Say what you want to be able to do:

```
/become-an-expert:new-course I want to run a small company network safely on my own
```

Claude asks about your goal, the language and how you like to learn, finds out what you already know with a few short questions, researches, and shows you the outline. Nothing is built before you approve it.

**3. Learn.**

```
/become-an-expert:learn
```

Just send it. You get a choice of what is due, what comes next and your other courses. If you already know what you want, add it: `/become-an-expert:learn M03`.

> [!NOTE]
> Building a course is thorough on purpose and uses a noticeable part of your Claude usage. Learning sessions need far less.

> [!IMPORTANT]
> This is an early version (0.4). The parts are tested, but building a full course from start to finish has not been tried out yet. Please report what does not work.

## How it works

```mermaid
flowchart LR
  A[Goal and level check] --> B[Research] --> C[Outline] --> D{You approve}
  D --> E[Modules and lab] --> F[Checks] --> G[Learn]
  G --> H[Review] --> G
```

Each module follows the same path:

| Step | What happens |
|---|---|
| **Look** | one picture, only what the first task needs |
| **Recall** | short questions about earlier modules |
| **Build** | do it yourself and predict every result first |
| **Break** | find planted faults, because experts are recognised by how they search |
| **Explain** | tell it from memory and defend a decision |
| **Pass** | two to four fixed criteria, visible from the start |

It is not only for code. A lab is whatever lets you do the real thing safely: test files for software, role play for a language, invented case files for law or history, a measured log for a craft.

Look at the [example course](examples/sql-basics/start.md): two modules on SQL with a lab whose tests fail until you repair the queries.

Want something to show for it? Where they exist, the outline names certificates and free courses that fit the topic, what they really prove, and how to add them to LinkedIn. They are always optional.

The tutor can also suggest skills for your LinkedIn profile or CV, with a short text to copy. A skill comes up only once you have passed all of its modules and still knew them after a month of reviews. You add it yourself, the plugin never touches your profile.

## Is it true?

A learner cannot tell a wrong fact from a right one, so truth comes before everything else here.

| When | What protects you |
|---|---|
| Writing | first the proof, then the sentence: official documentation, standards, laws and studies before blogs |
| Risky claims | health, law, money, safety and disputed points need two independent proofs |
| Checking | a script opens the sources and looks for the quoted wording. A dead link or a wording that is not there stops the course. What it cannot read, Claude has to open itself and mark as read by hand |
| Videos and podcasts | a source of ideas and demonstrations. What they claim is proven elsewhere, and the plugin downloads nothing from YouTube |
| Reviewing | a sceptical pass through every page, picture, video and solution |
| Learning | the tutor looks things up before stating them, says "I don't know for certain", and corrects the course openly |

You can check it yourself: here is the [evidence file of the example](examples/sql-basics/evidence.md).

## Pictures, videos and sound

<img src="examples/sql-basics/media/m01-filter.png" alt="A picture from the example course: a filter has three answers, and only one of them keeps the row" width="620">

The example course also has a [narrated video](examples/sql-basics/media/m01-story.mp4) of 56 seconds. Everything is made on your computer from a page Claude writes. The scripts upload nothing, and the browser they start in the background cannot look up other addresses.

| You have | You get |
|---|---|
| Python and Edge, Chrome or Chromium | pictures and animated stories with captions |
| a system voice for the course language | the stories are spoken, on Windows, macOS and Linux (espeak-ng) |
| [ffmpeg](https://ffmpeg.org/) | the stories are `.mp4` files, otherwise pages that play in the browser |
| none of these | diagrams in the text |

The voice has been tried on Windows so far, macOS and Linux still need a test.

## The panel

`/course` opens it, and a learning session opens it by itself.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/panel-dark.png">
  <img src="docs/images/panel-light.png" alt="The panel, compact and with all modules: session time, level, next module, reviews and stages" width="620">
</picture>

It shows the time of this session, your level, the next module, due reviews and all stages. Levels are named after your field and grow with sessions and passed modules. Labels are in English or German, the course itself can be in any language.

<sub>Pictures are drawn from the panel's own code with example data. Fonts and colours follow your app, and the chat text is an example.</sub>

## The learning record

**Export what I can do** in the panel writes a PDF of what you have shown so far, at any point of the course: each passed module with the criteria you met without help. Gaps, notes and points stay out, your name appears only if you want it.

It is useful for a conversation with your manager, an application or your own overview. It is not a recognised certificate, and it says so.

## FAQ

**Can I have several courses?** Yes. The last one you built is active. Name another one when you start a session, and the tutor switches.

**Can a course contain mistakes?** Yes. Claude can be wrong even with sources. The evidence file, the script and the review lower the risk but do not remove it: a script finds an invented quote, but not a misunderstood one, and not a sentence that is missing from the evidence file. For health, law, money and electricity, ask a professional.

**Does it adapt to how I learn?** Yes. You say whether you like to try, see an example or read first, which material you prefer and how long a session should be. After two modules the tutor asks what helped and adapts. It does not sort you into a "learning type": [a review of the research](https://digitalcommons.usf.edu/psy_facpub/1765/) found no adequate evidence that this helps. Practice and recall stay for everyone.

**Will I really become an expert?** A course gives you a tested foundation and the habits of one. Real experience with real consequences still has to come on top.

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

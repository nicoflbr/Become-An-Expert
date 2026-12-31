---
name: new-course
description: Builds a complete, researched, hands-on course on any topic, with modules, exercises, a lab, pass criteria, spaced review and a progress panel. Use whenever someone wants to learn a topic properly, become good or an expert at something, or asks for a curriculum, learning plan, study plan or course ("neuer Lehrplan", "Lernplan erstellen", "ich will X lernen", "bring mir X von Grund auf bei"), even if they never say "course". Also when an existing course should grow or misses something. Not for a one-off question or a quick explanation.
---

# Build a course

The goal is that the learner **becomes an expert**: able to do the work, find faults, decide and explain, without help. **Everything the course states must be true and proven**, because a learner cannot yet tell a wrong fact from a right one and will build on it. This is the first rule, above every other one here: rather teach less than teach something unproven.

So the plan is where the effort goes. Research widely, verify, revise, and take as long as it needs. Do not trade quality for fewer tokens or a faster finish. Tell the learner once, before you start, that building takes a while and uses a good part of their usage, so the choice is theirs.

Talk to the learner in their language. The course language is their choice, see step 1.

## 1. Understand the learner

**Their words are a direction, not the scope.** Learners name what they have heard of and cannot name what they do not know. Finding the rest is your job: research the whole field, add what belongs to the goal, and say what you recommend. Never answer a list of keywords with exactly that list.

Ask one thing at a time, few words needed to answer. Skip what the conversation or their notes already tell you.

**A small topic gets the short way.** Judge the size after the first message. Small means one clear ability that one or two modules cover, such as regular expressions, a sourdough loaf or reading a balance sheet. Then propose it yourself: a short course of one or two modules, three questions, and the full course as the other choice. They decide, in one click where the app allows it. Never shorten something where a mistake can hurt someone.

The three questions: what do you want to be able to do and what for, what can you already do (ask for one example of their own instead of the level check), and is anything off limits (money, equipment, software)? Take the language they write in and suggest a folder for course and lab in the same message. For the rest assume "no preference" and say so.

Short means fewer modules and questions, never less proof. Research, evidence, a tested lab, both reviews and spaced repetition stay. One outside outline is enough, and certificates and skills are left out. Name in the curriculum what a full course would add: it can grow later, see step 7.

For everything else, find out:

- **Language:** in which language should the course be written? Suggest the one they are using. If most sources, tools or exams use another one, offer to keep the technical terms in it, with a translation at first use. Pictures, videos and voice follow the same choice.
- **Goal:** What should they be able to do at the end, and what for (job, exam, hobby, project)?
- **Start:** What do they already do well? Existing knowledge is a bridge: someone who knows PowerShell learns Python fastest by comparison.
- **Level check:** five to eight short questions from the field, one at a time. Always do it, unless the learner declines. Say that it is no exam and that "I don't know" is a good answer. Self-assessment is unreliable, answers are not.
  - Start in the middle: a right answer leads to a harder question, a wrong one to an easier one. Cover each main area of the topic at least once, with small real cases ("what happens if ...") rather than definitions.
  - Multiple choice: always say whether one or several answers are right.
  - Look up the right answers first, by the rules in `references/quality.md`. Do not teach or correct yet, note only right, partly, wrong.
  - Say in two or three sentences what you conclude, and let them correct it. Record it per area as the starting point in the progress file.
  - It shapes the course: gaps get more modules and smaller steps. What is solid becomes shorter or a comparison, and the learner may take that module's exam at once.
- **Preferences**, three short questions, "no preference" is fine:
  1. Something new: try it first, see an example first, or read first?
  2. Material: rather pictures and videos, text, or sound?
  3. Sessions: how long at a time, and how much typing is all right?

  They shape the form, see "Fit the learner" in `references/blueprint.md`. Do not sort people into learning types.
- **Limits:** money, equipment, operating system, health or legal limits. Time only if there is a deadline.
- **Place:** a folder for the course (an Obsidian vault works well) and a separate one for the lab. Keep the lab out of OneDrive, Dropbox and iCloud: sync locks files, and labs can hold secrets.

## 2. Research

Read `references/quality.md` first, it sets the rules for facts. Then find out:

- What do practitioners in this field really do, and what separates an expert from someone competent? Use job profiles, exam objectives, standards, professional bodies, established textbooks and course outlines.
- Which misconceptions and mistakes are typical? They become exercises.
- Which ways, tools and schools exist, also those the learner did not name? Compare them for this learner: what for, cost, limits, who gets the data, what is lost on a switch. End with one recommendation and when it would be wrong, not with a list of options.
- What do practitioners show in talks, lectures, demonstrations and podcasts that is written nowhere? Use them as leads, see "Videos, talks and podcasts" in `references/quality.md`.
- What does the learner not know to ask? Compare your notes with at least two outside outlines of the field, such as a competence framework, an exam syllabus or a textbook's contents. Every area there is covered, or left out on purpose with a reason.
- What is current? Names, versions, prices, laws and recommendations change.
- What is everybody in the field talking about? See "Sweep the field" below.
- Which certificates or free courses fit, for those who want proof, and which skills will the course show? Read `references/credentials.md`.

**Sweep the field**, for every topic and also on the short way. The learner will hear these names elsewhere, and a course that is silent about them looks blind.

1. Split the field into its parts first, such as kinds of tools, methods, schools or positions. Search each part on its own: one search for the whole field finds only the biggest names.
2. For each part ask what practitioners recommend most right now, what is new in the last twelve months, what many call a must, and what is being abandoned. Use surveys, recent comparisons, talks and the places where practitioners discuss. Search with today's date, your memory is older than the field. Where little changes, such as history or a classic craft, ask instead for the standard works, the current debates and the popular myths.
3. Every name that comes up in several independent places gets a place: a module, an entry on a reference page, or "left out on purpose" with a reason. Record them in the curriculum under "Much talked about", with the date.
4. Being talked about is a reason to cover it, never proof that it is good. Say what it is, which problem it solves, whether this learner has that problem, and your recommendation. "You do not need this" is a full answer. Facts about it follow `references/quality.md`, at the origin and not from the comparison that named it.

If a research skill or subagents are available and permitted, use them for breadth. Verify the claims you keep yourself.

## 3. Design

Read `references/blueprint.md`. Draft stages, modules and order, then the pass criteria of every module, **before** any page or exercise exists. Attack the draft as a sceptical expert would and revise it. Show the learner the outline in one compact table: stages, modules, what they can do afterwards, what counts as passed, cost, optional certificates, what you added although they did not mention it and why, which much-discussed names are in or out, and what was left out on purpose. **Get their approval before building.** Changing an outline is cheap, changing twenty finished modules is not.

## 4. Build

Read `references/course-format.md` for files and structure, and start from `templates/`. The format matters because the panel and the tutor read it.

Write every module page completely, not only the first ones, and its rows in `evidence.md` at the same time: first the proof, then the sentence. Building everything at once keeps the course consistent. What goes out of date until a module's turn comes, the tutor checks again before teaching it.

Read `references/media.md` for pictures, videos and speech. Build and test the labs stage by stage, starting with stage 1. Save the approved outline first: curriculum, progress file, `course.json` with the `topics` of every module, and the pass criteria. They stand on the module page, or in the curriculum below their stage as long as a module is only planned. Then build each exercise so that it leads to them. If the work spans sessions, finish whole modules, stage by stage. Modules that are only outlined stand in `course.json` under `planned`, finished labs under `built`, so any session can continue. Once stage 1 is complete the learner may start. Tell them what is still planned.

A lab is whatever lets the learner do the real thing in a safe place:

| Topic | Lab |
|---|---|
| Software, IT, data | starter files, tests that fail first, a broken variant to repair, the solution in `solution/` |
| Language | dialogues, role play, texts with planted errors |
| Craft, cooking, sport, music | instructions with a measurable result, a log, photos or recordings to compare |
| Law, business, history, theory | invented case files, sources to weigh, decisions to defend |

Run every lab yourself: the starter must fail its tests, the solution must pass, each planted fault must be findable. An exercise that is broken by accident costs the learner's trust. The `topics` of each module stand under `record` in `course.json`, in the terms of the field and in English. Is the course in another language, add an English `title` per module and `title` and `goal` under `export`. What the learner did and can explain is added by the tutor after passing, never in advance (rules in `references/course-format.md`). Name the tests under `tests`, then the script repeats this in a copy of the lab:

```
python "${CLAUDE_PLUGIN_ROOT}/skills/new-course/scripts/course.py" labs "<course folder>"
```

You cannot bake, play or run for the learner. A lab without software counts as built when each step and each number was checked against a source and recomputed, the planted faults were solved on paper from the page alone, and the page says what a good result looks like in something the learner can measure, photograph, record or log. Tell the learner that nobody has carried it out yet, and correct it after their first attempt.

For medicine, law, finance, electricity and similar fields, say in the course where a professional is required. Do not build exercises that can hurt someone.

## 5. Check

```
python "${CLAUDE_PLUGIN_ROOT}/skills/new-course/scripts/course.py" check "<course folder>"
```

Then the same with `sources` instead of `check`: it opens every source and looks for the wording you quoted. Open by hand what it cannot read, see `references/quality.md`.

On macOS and Linux the command may be `python3`. Pictures and sound are made with `scripts/media.py` in the same folder.

Fix everything both report. **Never** change a quote just to make it pass: a missing wording means the claim is unproven. The script cannot judge whether a source supports a claim, so two reviews follow: your own final review in `references/quality.md`, then the second check by a fresh reader in `references/second-check.md`. Do not skip the second one because yours found nothing. Without Python, go through the list in `references/course-format.md` by hand.

## 6. Hand over

```
python "${CLAUDE_PLUGIN_ROOT}/skills/new-course/scripts/course.py" register "<course folder>"
```

This runs all checks and the lab tests again, refuses a course that fails, and makes it known to the panel and the tutor. It writes only `~/.become-an-expert/courses.json`. It also refuses a course without a second check or with open findings. Only if a second check is not possible now, or the learner accepts the open findings, add `--without-second-check` and tell them what that means. Because it runs commands from `course.json`, read that file first if somebody else made the course.

Tell the learner in a few sentences what was built, what you could not verify, whether the second check was done and what it found, and how to begin: `/become-an-expert:learn` starts a session, `/course` shows the panel.

## 7. Extend a course

When a learner asks for something their course does not have, or you notice a gap:

1. Treat the wish as a sign, not as the full list. What else is missing in that area, and in the rest of the course? Check against the outside outlines from step 2 again, sweep that part of the field again, and name what you found. One missing well-known name usually means that its neighbours are missing too.
2. A fact or a comparison to look up becomes a reference page, linked from the start page. An ability becomes a module with exercise, pass criteria and review case.
3. A request to add it is the approval. Ask only if it changes the goal, costs money or replaces something they have already passed.
4. New modules get the next free number, at the end or in a new stage. **Never** renumber, and never reset the progress file: ticks and journal stay as they are.
5. Update everything that lists modules: curriculum, progress file, `course.json`, review cases, evidence, and what "left out on purpose" says. Then steps 5 and 6 again.

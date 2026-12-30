---
name: new-course
description: Builds a complete, researched, hands-on course on any topic, with modules, exercises, a lab, pass criteria, spaced review and a progress panel. Use whenever someone wants to learn a topic properly, become good or an expert at something, or asks for a curriculum, learning plan, study plan or course ("neuer Lehrplan", "Lernplan erstellen", "ich will X lernen", "bring mir X von Grund auf bei"), even if they never say "course". Not for a one-off question or a quick explanation.
---

# Build a course

The goal is that the learner **becomes an expert**: able to do the work, find faults, decide and explain, without help. **Everything the course states must be true and proven**, because a learner cannot yet tell a wrong fact from a right one and will build on it. This is the first rule, above every other one here: rather teach less than teach something unproven.

So the plan is where the effort goes. Research widely, verify, revise, and take as long as it needs. Do not trade quality for fewer tokens or a faster finish. Tell the learner once, before you start, that building takes a while and uses a good part of their usage, so the choice is theirs.

Talk to the learner in their language. The course language is their choice, see step 1.

## 1. Understand the learner

Ask one thing at a time, few words needed to answer. Skip what the conversation or their notes already tell you.

- **Language:** in which language should the course be written? Suggest the one they are using. If most sources, tools or exams use another one, offer to keep the technical terms in it, with a translation at first use. Pictures, videos and voice follow the same choice.
- **Goal:** What should they be able to do at the end, and what for (job, exam, hobby, project)?
- **Start:** What do they already do well? Existing knowledge is a bridge: someone who knows PowerShell learns Python fastest by comparison.
- **Level check:** five to eight short questions from the field, one at a time. Always do it, unless the learner declines. Say that it is no exam and that "I don't know" is a good answer. Self-assessment is unreliable, answers are not.
  - Start in the middle: a right answer leads to a harder question, a wrong one to an easier one. Cover each main area of the topic at least once, with small real cases ("what happens if ...") rather than definitions.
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
- What is current? Versions, prices, laws and recommendations change.
- Which certificates or free courses fit, for those who want proof, and which skills will the course show? Read `references/credentials.md`.

If a research skill or subagents are available and permitted, use them for breadth. Verify the claims you keep yourself.

## 3. Design

Read `references/blueprint.md`. Draft stages, modules, order and pass criteria, then attack the draft as a sceptical expert would and revise it. Show the learner the outline in one compact table: stages, modules, what they can do afterwards, cost, optional certificates, and what was left out on purpose. **Get their approval before building.** Changing an outline is cheap, changing twenty finished modules is not.

## 4. Build

Read `references/course-format.md` for files and structure, and start from `templates/`. The format matters because the panel and the tutor read it.

Write every module page completely, not only the first ones, and its rows in `evidence.md` at the same time: first the proof, then the sentence.

Read `references/media.md` for pictures, videos and speech. Build and test the labs stage by stage, starting with stage 1. Save the approved outline first: curriculum, progress file, `course.json`. If the work spans sessions, finish whole modules, stage by stage. Modules that are only outlined stand in `course.json` under `planned`, finished labs under `built`, so any session can continue. Once stage 1 is complete the learner may start. Tell them what is still planned.

A lab is whatever lets the learner do the real thing in a safe place:

| Topic | Lab |
|---|---|
| Software, IT, data | starter files, tests that fail first, a broken variant to repair, the solution in `solution/` |
| Language | dialogues, role play, texts with planted errors |
| Craft, cooking, sport, music | instructions with a measurable result, a log, photos or recordings to compare |
| Law, business, history, theory | invented case files, sources to weigh, decisions to defend |

Run every lab yourself: the starter must fail its tests, the solution must pass, each planted fault must be findable. An exercise that is broken by accident costs the learner's trust.

You cannot bake, play or run for the learner. A lab without software counts as built when each step and each number was checked against a source and recomputed, the planted faults were solved on paper from the page alone, and the page says what a good result looks like in something the learner can measure, photograph, record or log. Tell the learner that nobody has carried it out yet, and correct it after their first attempt.

For medicine, law, finance, electricity and similar fields, say in the course where a professional is required. Do not build exercises that can hurt someone.

## 5. Check

```
python "${CLAUDE_PLUGIN_ROOT}/skills/new-course/scripts/course.py" check "<course folder>"
```

Then the same with `sources` instead of `check`: it opens every source and looks for the wording you quoted. Open by hand what it cannot read, see `references/quality.md`.

On macOS and Linux the command may be `python3`. Pictures and sound are made with `scripts/media.py` in the same folder.

Fix everything both report. **Never** change a quote just to make it pass: a missing wording means the claim is unproven. The script cannot judge whether a source supports a claim, so also do the final review in `references/quality.md`. Without Python, go through the list in `references/course-format.md` by hand.

## 6. Hand over

```
python "${CLAUDE_PLUGIN_ROOT}/skills/new-course/scripts/course.py" register "<course folder>"
```

This runs both checks again, refuses a course that fails, and makes it known to the panel and the tutor. It writes only `~/.become-an-expert/courses.json`.

Tell the learner in a few sentences what was built, what you could not verify, and how to begin: `/become-an-expert:learn` starts a session, `/course` shows the panel.

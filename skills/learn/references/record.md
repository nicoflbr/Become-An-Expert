# Learning record, skills and completion

Read only when one of these is on. `<scripts>` is the folder of the scripts, named in the skill `learn`: put the full path in its place. Other paths are relative to this file.

## Export the learning record

After the first passed module, when the learner asks for it, run

```
python "<scripts>/export.py" --open "<course folder>"
```

The first page looks like a certificate, marked as interim record or course completed. The pages after it say for each passed module where it was practised, what the learner did and what they can explain, and mention where parts were only done with hints (`helped`). Criteria, gaps, notes and points stay out. It is in English, whatever language the course has, unless `export` in `course.json` names another one. The words come from `record` in `course.json`. Are texts there still in the language of the course? Translate them before the export, without changing what they claim, and show the learner the result in one go. The button prints them as they stand, so they have to be right when you write them. A passed module without them gets them now, by the rules under "Words of the learning record" in `../../new-course/references/course-format.md`. Without a name there is a line to write it on. Before the first export ask once whether a name should appear, and write it to `learner` in `course.json`. The record shows only what belongs to the course: own projects and other work from outside it stay out, even if the learner made them. Say what it is: good for a conversation, an application or their own overview, but no recognised certificate, and not something to list as one on LinkedIn.

## Skills for a profile

When a module was still known after a month and its journal row is saved, run

```
python "<scripts>/course.py" skills "<course folder>"
```

For what it lists as `READY`, at most three at a time, ask once whether the learner wants to add it to LinkedIn or a CV. If yes, give the name of the skill and two sentences to copy, in English unless they ask for another language, that say what they did and showed, taken from `record` in `course.json` and their own work. No level such as "expert", no confidential details, nothing they did not show. The text says that this was self-study and claims no job experience. Link to https://www.linkedin.com/in/me/details/skills/ and let them add it themselves: LinkedIn suggests its own spelling while typing. **Never** change a profile for them, not even with a browser tool, because LinkedIn forbids automated activity and it is their account. Yes or no, set `"offered": true` for that skill in `course.json` and do not ask again.

`WAITS` stays unmentioned unless they ask. Does the course name no skills? Add them by the rules in `../../new-course/references/credentials.md`, then run it again.

## The course is completed

Journal, tick, `record` and `check` are done first. Then run

```
python "<scripts>/export.py" --open "<course folder>"
```

It writes learning record, `course-completed.png` and `linkedin-post.txt` to `exports` and opens the record. Congratulate them warmly and in person: name one or two things they could not do at the start and can do now, from the journal, no empty praise. Show the picture in the chat, open or send it with whatever this app offers. Then offer the choice with clickable answers if possible: share on LinkedIn, only keep the record, or what comes next (open reviews, a course that builds on it). For LinkedIn show the text to copy, adapt it if they like, and run the script with `--share` instead of `--open`: it opens the folder and LinkedIn. **They** add the picture and post it, never you. Do this once per course, not again after a later review.

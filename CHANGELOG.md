# Changelog

## 0.14.1

- The course format is settled: an update never breaks a course of format 1. The rules are in `course-format.md`, and a course from the first version with evidence is part of the tests
- A browser that is installed but cannot start no longer stops the export: the learning record is saved as a web page instead
- A course made for a newer format says that the plugin needs an update

## 0.14.0

- Reviews no longer pile up: a session starts with at most three short cases, shaky and overdue ones first, and related modules are combined in one case. The rest stays due. `menu` lists them in that order and says what is not passed yet or was partly done with hints
- The panel shows what is due in your other courses too
- Late checks after 3 and 9 months, as larger cases across several modules. They do not hold back a skill or count as open in the learning record, because both need a month. What is forgotten starts again at 2 days
- `check` notes modules that were kept for a month and have no date for a late check
- `check` no longer asks for a new confirmation date while a part of the module is still open under `helped`
- The tutor reads the rules for learning record, LinkedIn and completion only when they are needed, so sessions use fewer tokens

## 0.13.1

- The learning record shows only the course: the section "Own work" is gone, because other projects have nothing to do with it. `works` in `course.json` is no longer used and can be deleted

## 0.13.0

- Courses no longer miss what everybody in the field is talking about: for every topic the research goes through the field part by part and looks for what practitioners recommend most, what is new and what is being abandoned
- Each of these names gets a place in the course or a reason why it was left out, with an honest recommendation. "You do not need this" is one. The curriculum lists them under "Much talked about"
- The fresh reader of the second check searches for such gaps independently, and the tutor repeats the search when the list is older than three months

## 0.12.0

- New logo: a spiral whose turns grow wider, like the time between two reviews, with the goal at its end. It replaces the bars in the plugin, on the learning record and on the picture for a completed course

## 0.11.0

- What counts comes first: the pass criteria of all modules are written before any page or exercise, checked against what they could prove in the learning record, and shown with the outline
- Each pass criterion has a box and is ticked on its own, once met without help. The panel shows them for the next module
- The check refuses a passed module with an open criterion, unless the open part is named under `helped`
- Courses with plain bullets stay valid. The tutor adds the boxes when a module's turn comes

## 0.10.0

- Completing a course is celebrated: after the last module the tutor congratulates you, opens the learning record by itself and shows a picture with your course. The panel says so too
- New: a picture (`course-completed.png`) and a text for LinkedIn (`linkedin-post.txt`) beside the record. **Share on LinkedIn** in the panel opens LinkedIn and the folder, you add both and post it yourself. The plugin sends nothing

## 0.9.0

- The learning record is in English, whatever language the course has. Skills for LinkedIn and the text for them are in English too. If you want the record in another language, name it under `export` in `course.json`, labels exist in English and German
- New: `export` in `course.json` holds course title and goal in the language of the record. `check` notes what is still to translate
- Before the next export the tutor translates texts that were written in the language of the course
- The pictures of the panel show the export button, and the README has a clearer structure

## 0.8.0

- The learning record separates what you did in practice from what you can explain, and names where you practised: local lab, simulated or real. Pass criteria are gone from it, because nobody outside the course knows what "answers question 2 in two minutes" means
- The tutor writes these words after a module is passed and compares every line with the journal and your files. Rules keep them from claiming more than happened: simulated stays simulated, hints are named, given and own tests are counted apart, and what the tutor could not see is marked
- New: `record` in `course.json` holds them. `check` refuses claims for modules that are not passed, and notes missing words, claims of a level and reviews that are not entered yet
- A forgotten review no longer looks like a newer confirmation: the date is the last day on which everything was shown, and what was forgotten is taken out
- The period counts only passed modules, no longer those you just started
- The first page names the modules passed so far. The goal of the course appears once the course is completed
- The record says that it shows knowledge and practice, not job experience, that course and criteria were made with AI, and how many reviews are still open
- Own work with a web address becomes a link

## 0.7.0

- The learning record looks like a certificate: a first page with name, course, goal, modules passed, period, date and who assessed it, marked as interim record or course completed. The pages after it list every criterion and how it was assessed
- Without a name in the course there is a line to write it on
- It still says plainly that it is not a recognised certificate, that nobody supervised the assessment, and how many modules were partly done with hints

## 0.6.0

- Short way for small topics: three questions and one or two modules, proposed by itself, with the same proof. The full course stays one click away
- Courses are still built in advance. New: when the evidence of the next module is older than 90 days, the tutor checks its sources again before teaching it. `course.py sources <course> M07` checks one module, `menu` says when it is time
- Registering refuses a course without a second check by a fresh reader or with open findings, unless you add `--without-second-check`. The check is written as `<!-- course:second-check 2026-12-30 M01-M04 open=0 -->`
- New: `course.py labs` runs the lab tests named under `tests` in `course.json` in a copy: the starter has to fail, the solution has to pass. Registering does the same, so look into `course.json` before you register a course somebody else made
- `check` also finds: empty exercises, impossible dates, the same claim twice, the same text on two sites as two proofs, ticks without a journal row, a next module that is already passed, unreadable checkboxes. It notes missing review dates, old evidence and courses without any risky claim
- The learning record names what a passed module still owes (`helped` in `course.json`) instead of saying "without help" for everything
- A busy site is asked again before a source counts as unreadable, and without internet the script says so
- Fixed: a shorter label in the module list, such as `[[M02 Full name|M02 Short]]`, was reported as a missing page
- The panel tests run on GitHub too

Courses built with earlier versions stay registered and keep working. Their next `check` may report things it did not look for before.

## 0.5.0

- Second check: a fresh agent that did not write the course compares every claim with its source and looks for sentences without proof. The result stands in the evidence file
- Clear rules for passing: each criterion is met, with help or not met. What is open is tested again on the next day at the earliest, with a new case. A forgotten review starts the intervals again
- `/become-an-expert:learn` without a module shows a choice to click: what is due, what comes next, other courses, any other module. Nobody has to know the name of a module
- `new-course` treats what you name as a direction, not as the full list: it compares all common ways and tools, checks the outline against outside frameworks, says what it added and recommends one way
- Research includes talks, videos and podcasts as leads, with rules for what they may prove. Nothing is downloaded from YouTube
- An existing course can grow: new modules get the next number, your progress stays untouched
- Multiple choice questions say whether one or several answers are right
- New: `course.py menu` lists what can be learned now in every course
- Example course on SQL corrected after its second check: the rule for `ON` and `WHERE` is more precise, `sum(DISTINCT ...)` no longer passes the test, new evidence rows
- README: the picture on proof shows both checks, the script and the fresh reader

## 0.4.0

- Skills for LinkedIn or a CV, optional: a course can name the skills it shows. Once all modules of a skill are passed and kept over a month of reviews, the tutor suggests it once, with a short text to copy. You add it yourself, the plugin never touches your profile
- New: `course.py skills` lists which skills are ready and what the others still need

Courses built with earlier versions keep working. The tutor adds the skills when the first module has no review left.

## 0.3.0

- Three questions about how you like to learn shape order, material, step size and session length. Practice, recall and pass criteria stay for everyone
- The tutor asks after the second module what helped, and adapts
- Learning record: export passed modules and what you showed there as a PDF, from the panel or by asking
- The level check adapts to the answers and decides how much room each area gets
- Large courses can start once their first stage is complete, later modules stay marked as planned
- The source check compares word by word: "unsafe" no longer counts as "safe", nor 2,5 as 25. It reads footnotes and older encodings correctly, and refuses sites that do not exist
- A source the script cannot read must be compared by hand and marked, otherwise the course is not registered
- New: `course.py show` prints the original text around some words, to quote from
- Rules for labs away from the computer, and the tutor checks the course after each change
- The browser for pictures and videos starts without updates, sync and address lookups, and a missing file is an error
- The panel stops reading files once it is closed
- Fixed: links with brackets or umlauts were reported as dead, module names with a comma were cut off in the panel, the media script was not found from its guide

## 0.2.0

- Every claim needs proof: `evidence.md` holds source, wording and date. `course.py sources` opens the sources and looks for the wording, and a course that fails is not registered
- The tutor teaches only what is proven, looks up the rest first, and says when it does not know
- Pictures, narrated videos with captions, and speech, made on your own computer
- Optional certificates and free courses that fit the topic, with what they really prove
- The course language is asked at the start

Courses built with 0.1.0 keep working. They need an `evidence.md` before they can be registered again.

## 0.1.0

- Skill `new-course`: researches, designs, builds and checks a course on any topic
- Skill `learn`: tutors, reviews, examines and keeps the journal
- Progress panel in English and German
- Example course with a tested SQL lab

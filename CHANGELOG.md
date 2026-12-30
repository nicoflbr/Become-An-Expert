# Changelog

## Unreleased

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

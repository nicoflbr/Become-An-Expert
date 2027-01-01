# Course format

```
<course>/
  course.json        what the panel and the tutor need to know
  start.md           goal, how a session runs, cost and safety
  curriculum.md      stages, modules, reasons, what was left out
  progress.md        checkboxes, journal, starting point
  evidence.md        proof for every claim, see quality.md
  modules/M01 <Name>.md
  media/             pictures, videos, speech; what they were made from in media/source/
  practice/          review cases, optional
  exports/           learning records, made by the script; after the last module also picture and text for a post
<lab>/               outside any synced folder
  01-<name>/         starter files, tests, solution/
```

File names may be translated, except `course.json`. The panel and the script read **structure, never words**, so keep the structure exactly.

## What stays the same

Courses live for years, so an update of the plugin never breaks one. Within format 1:

- Files, keys, markers and columns keep their meaning. Nothing that was valid becomes an error, and nothing a course needs is added: new keys are optional.
- Unknown keys and markers are ignored and stay in the file. Never delete one you do not know.
- Progress file and journal are the learner's work. No update rewrites them.
- A change that cannot keep this becomes format 2. The plugin then still reads format 1, or converts a copy after asking.

`tests/courses/format-1-first` is a course from the first version with evidence. Its picture and video are placeholders. It has to pass every check unchanged.

## course.json

```json
{
  "format": 1,
  "id": "sql-basics",
  "title": "SQL basics",
  "language": "en",
  "goal": "Write queries whose numbers can be defended",
  "progress": "progress.md",
  "modules": "modules",
  "lab": "C:/Lab/sql-basics",
  "levels": ["Newcomer", "Reader", "Query builder"],
  "built": ["M01", "M02"],
  "planned": ["M03"],
  "tests": { "M01": { "folder": "01-null", "run": ["python", "-m", "unittest"], "solution": "solution" } },
  "record": { "M01": { "topics": "NULL, filters, counting", "setting": "local database with invented data", "confirmed": "2027-01-06", "done": ["Repaired three queries that dropped rows"], "explains": ["What a query returns when values are missing"] } },
  "skills": [{ "name": "SQL", "modules": ["M01", "M02", "M03"] }]
}
```

`id` is lower case with hyphens. `lab` is an absolute path or relative to the course, or `""` without a lab. `goal` is one sentence and appears on the learning record. Only if the learner wants it, `learner` holds a name (without it the record has a line to write one on). `built` lists modules whose exercises are finished and tested. `planned`, optional, lists modules that are outlined but have no page yet: they need no page and no evidence, links to them are allowed, and they are never taught before they are written. `tests`, optional, says how the script can test a lab: `folder` inside the lab, the command as a list, and the folder with the solution inside `folder`. It works in a temporary copy without files that may hold secrets: first the starter, which must fail as long as the learner has not begun, then with the solution copied over it, which must pass. Labs without such tests are listed as checked by a person only. `export`, optional, holds what the learning record needs in its own language: it is in English unless `language` in it names another one, and `title` and `goal` give course title and goal in that language, such as `{"title": "Baking bread", "goal": "Bake a loaf without a recipe"}`. A course in another language needs both. `helped`, optional, names what a passed module still owes, such as `{"M01": "the last query"}`: the tutor sets it, the learning record only says that parts were done with hints. `record` holds the words of the learning record per module, see below. `skills`, optional, names what the learner can add to a profile once all listed modules are passed and kept, see credentials.md. The tutor adds `"offered": true` after asking.

### Words of the learning record

People who do not know the course read them: a recruiter looks for terms, an expert asks "did you really do that, and where?". Every line has to survive that question.

**Written in English**, whatever language the course has, because it leaves the course and English is read everywhere. That holds for all keys below and for `export`. The learner wants another language? Set `language` in `export` and write everything in that one. The labels exist in English and German, any other language gets English ones. Translate the meaning with the usual terms of the field, never more than the journal says.

| Key | Holds | Written |
|---|---|---|
| `title` | a clearer name, needed if the module name is unclear or in another language | with the course |
| `topics` | the terms of the field, one line | with the course |
| `setting` | where it was practised: "local lab", "local tests against a simulated Azure", "own Azure subscription", "own kitchen", "written cases" | after passing |
| `confirmed` | the date of the last journal row on which everything below was shown | after passing |
| `done` | up to three things the learner made, measured, repaired or decided | after passing |
| `explains` | up to three things they explained, as what follows "can explain" | after passing |

- **Only what happened.** Take it from the journal and the files of the learner, not from the plan of the module. Skipped or open parts do not appear.
- **Name the setting plainly.** Simulated, invented or local is never left out. "Wrote the network as code, tested locally" is true, "built a network in Azure" is not, as long as nothing was rolled out. Say what is missing if a reader would assume it: "not rolled out".
- **Explained is not done.** Whoever only explained something gets it under `explains`. "Used", "secured" and "fixed" need an action that took place.
- **Name the real thing.** A fault in a firewall rule is not "a DNS fault", because the module is about DNS.
- **With hints** is written behind what was made with hints, and "mostly with hints" if that is what the journal says. If one of three faults was found alone, name the other two as well.
- **Whose tests?** Tests that came with the lab and tests the learner wrote are counted apart: "15 provided and 2 self-written tests passed". If the exercise already named the solution, say so.
- **What the tutor did not see** (taste, sound, pronunciation, a workpiece) is marked: "by own account", "judged from a photo", "from a recording".
- **A result, not a test question.** "15 provided and 2 self-written tests passed" behind a script says something. "Answers question 2 in two minutes" and names of functions from the lab do not.
- **No level and no job experience:** no "expert", "proficient" or "professional".
- **Theory is fine.** A module on history or law may have only `explains`. Never invent practice to fill `done`.

**After a review:** everything still there, set `confirmed` to that day. Something forgotten: leave `confirmed` as it is, take the line out, and name the part under `helped` until the learner shows it alone again.

The export shows these words only with a `setting`. `check` refuses them for a module that is not passed, and a `confirmed` without a journal row.

## Progress file

- **Next:** the first line of the form `**Any label:** [[M02 Name]] ...`. Only its first module is shown.
- **Stage:** a line that is only bold: `**Stage 1: Foundation**`
- **Module:** `- [ ] [[M01 Name]]`, with `[x]` once passed. Numbers are `M` and digits, unique across stages.
- **Journal:** a table with exactly five columns: date, module, done without help, gap, review on. Write a pipe inside a cell as `\|`.
- **Optional credentials:** `- [ ] Name, provider` without a module number. They give no points and are never the next module.
- **Dates:** `2027-01-06` or `06.01.2027`. An empty last cell means nothing is left to review, which is so after the check at 9 months. The newest row of a module counts.

Links are `[[M01 Name]]` for Obsidian, or `[M01 Name](<modules/M01 Name.md>)` elsewhere. Use one style per course.

## Module page

The file is named like the module. Headings are free, hidden markers tell the script and the tutor what follows:

| Marker | Section |
|---|---|
| `<!-- course:goal -->` | what the learner can do afterwards, and why it matters |
| `<!-- course:practice -->` | build, break, explain |
| `<!-- course:reveal -->` | optional: cheat sheets and solutions, shown only after the exercise |
| `<!-- course:pass -->` | two to four pass criteria, each as `- [ ]`, ticked one by one once met without help |
| `<!-- course:sources -->` | links, each with `(checked YYYY-MM-DD)` |

In `evidence.md`, below the table, `<!-- course:second-check 2026-12-30 M01-M04 M07 open=0 -->` says which modules a fresh reader has checked and how many findings are open. The sentence for people stands below it, see second-check.md.

**Ticks on criteria** are set by the tutor only: `[x]` means met without help, on this criterion alone. A passed module has all of them ticked, except what is named under `helped`. Forgotten at a review: the box is emptied and the part goes under `helped`. Older pages with plain bullets stay valid, but nothing is tracked there.

A section ends at the next marker. `<!-- course:extra -->` starts anything that belongs to none of them, such as notes after the pass criteria.

Folded solutions are written as `> [!note]- Solution` in Obsidian or `<details>` elsewhere.

## By hand, without Python

- [ ] Every module in the progress file has a page and the other way round
- [ ] Every page has the four required markers, two to four criteria with a box each and a dated source
- [ ] Internal links lead somewhere, no `{{placeholder}}` is left
- [ ] `evidence.md` has five columns and at least three proven claims per module, every source was opened and holds the quoted wording
- [ ] The next module exists and is not passed yet, numbers are unique
- [ ] Every ticked module has a journal row, and no claim stands in `evidence.md` twice
- [ ] The starter of every lab fails its tests, the solution passes them
- [ ] The second check covers every module, and no finding is open
- [ ] Registration: `~/.become-an-expert/courses.json` holds `{"active": "<id>", "courses": [{"id": "<id>", "path": "<absolute path with forward slashes>"}]}`. Keep existing entries.

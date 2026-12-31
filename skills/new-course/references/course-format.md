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
  exports/           learning records, made by the script
<lab>/               outside any synced folder
  01-<name>/         starter files, tests, solution/
```

File names may be translated, except `course.json`. The panel and the script read **structure, never words**, so keep the structure exactly.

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
  "skills": [{ "name": "SQL", "modules": ["M01", "M02", "M03"] }]
}
```

`id` is lower case with hyphens. `lab` is an absolute path or relative to the course, or `""` without a lab. `goal` is one sentence and appears on the learning record. Only if the learner wants it, `learner` holds a name (without it the record has a line to write one on) and `works` a list of own work for that record. `built` lists modules whose exercises are finished and tested. `planned`, optional, lists modules that are outlined but have no page yet: they need no page and no evidence, links to them are allowed, and they are never taught before they are written. `tests`, optional, says how the script can test a lab: `folder` inside the lab, the command as a list, and the folder with the solution inside `folder`. It works in a temporary copy without files that may hold secrets: first the starter, which must fail as long as the learner has not begun, then with the solution copied over it, which must pass. Labs without such tests are listed as checked by a person only. `helped`, optional, names what a passed module still owes, such as `{"M01": "the last query"}`: the tutor sets it, the learning record shows it. `skills`, optional, names what the learner can add to a profile once all listed modules are passed and kept, see credentials.md. The tutor adds `"offered": true` after asking.

## Progress file

- **Next:** the first line of the form `**Any label:** [[M02 Name]] ...`. Only its first module is shown.
- **Stage:** a line that is only bold: `**Stage 1: Foundation**`
- **Module:** `- [ ] [[M01 Name]]`, with `[x]` once passed. Numbers are `M` and digits, unique across stages.
- **Journal:** a table with exactly five columns: date, module, done without help, gap, review on. Write a pipe inside a cell as `\|`.
- **Optional credentials:** `- [ ] Name, provider` without a module number. They give no points and are never the next module.
- **Dates:** `2027-01-06` or `06.01.2027`. An empty last cell means nothing is left to review. The newest row of a module counts.

Links are `[[M01 Name]]` for Obsidian, or `[M01 Name](<modules/M01 Name.md>)` elsewhere. Use one style per course.

## Module page

The file is named like the module. Headings are free, hidden markers tell the script and the tutor what follows:

| Marker | Section |
|---|---|
| `<!-- course:goal -->` | what the learner can do afterwards, and why it matters |
| `<!-- course:practice -->` | build, break, explain |
| `<!-- course:reveal -->` | optional: cheat sheets and solutions, shown only after the exercise |
| `<!-- course:pass -->` | two to four pass criteria as a list |
| `<!-- course:sources -->` | links, each with `(checked YYYY-MM-DD)` |

In `evidence.md`, below the table, `<!-- course:second-check 2026-12-30 M01-M04 M07 open=0 -->` says which modules a fresh reader has checked and how many findings are open. The sentence for people stands below it, see second-check.md.

A section ends at the next marker. `<!-- course:extra -->` starts anything that belongs to none of them, such as notes after the pass criteria.

Folded solutions are written as `> [!note]- Solution` in Obsidian or `<details>` elsewhere.

## By hand, without Python

- [ ] Every module in the progress file has a page and the other way round
- [ ] Every page has the four required markers, two to four criteria and a dated source
- [ ] Internal links lead somewhere, no `{{placeholder}}` is left
- [ ] `evidence.md` has five columns and at least three proven claims per module, every source was opened and holds the quoted wording
- [ ] The next module exists and is not passed yet, numbers are unique
- [ ] Every ticked module has a journal row, and no claim stands in `evidence.md` twice
- [ ] The starter of every lab fails its tests, the solution passes them
- [ ] The second check covers every module, and no finding is open
- [ ] Registration: `~/.become-an-expert/courses.json` holds `{"active": "<id>", "courses": [{"id": "<id>", "path": "<absolute path with forward slashes>"}]}`. Keep existing entries.

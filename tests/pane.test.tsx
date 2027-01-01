import { expect, mock, test } from 'claude-code/testing'

import type { On } from 'claude-code'

import { criteriaOf, isoDate, levelFrom, pageOf, parse } from '../hooks/progress'
import { duration, when, wordsFor } from '../hooks/words'

const PANE = {
  plugin: 'become-an-expert',
  component: 'Pane',
  requestId: 'become-an-expert',
  props: {
    title: 'Become an Expert',
    isFocused: false,
    bodyColumns: 40,
    placement: 'dock',
    scroll: { offset: 0, bodyRows: 40 },
    view: {},
  },
} as const

const TEXT = `# Progress

**Next:** [M02 Joins](<modules/M02 Joins.md>), then review

**Stage 1: Foundation**

- [ ] [M01 NULL](<modules/M01 NULL.md>)
- [ ] [M02 Joins](<modules/M02 Joins.md>)

**Stage 2**

- [ ] [M03 Windows](<modules/M03 Windows.md>)

| Date | Module | Done without help | Gap | Review on |
|---|---|---|---|---|
| 2026-12-27 | [M01 NULL](<modules/M01 NULL.md>) | a \\| b | NOT IN | 2026-12-29 |
`

const GERMAN = `**Als Nächstes:** [[M02 Private Endpoint und DNS]], ab 29.12. zuerst [[M01 State]] wiederholen

**Stufe 1**

- [x] [[M01 State]]
- [ ] [[M02 Private Endpoint und DNS|M02 Private Endpoint]]

- [ ] Bonus: Gespräch, [[04 Aufstieg]]

| Thema | Stand | Ziel |
|---|---|---|
| State | Grundlagen | sicher |

| Datum | Modul | Ohne Hilfe | Lücke | Wiederholen am |
|---|---|---|---|---|
| 27.12.2026 | [[M01 State]] | x | y | 29.12.2026 |
| 28.12.2026 | [[M01 State]] | x | y | 4.1.2027 |
| 28.12.2026 | [[M01 State]] | x | y | |
`

const NOW = new Date(2026, 11, 28, 23, 59, 20).getTime()
const START = new Date(2026, 11, 28, 22, 54, 20).getTime()

/** Stands for the engine: home folder, files, clock and the panel seat. */
function engine(on: On, files: Record<string, string>, history: string[] = []) {
  const seen = { opened: 0, reads: 0, isClosed: false }
  const clock = mock.clock(on, { now: NOW })
  on('command.register', () => ({ value: { command: 'course' } }))
  on('ui.open', () => {
    seen.opened++
    return { value: { isPlaced: true } }
  })
  on('ui.panes', () => ({
    value: seen.opened === 0 || seen.isClosed ? [] : [{ id: 'become-an-expert', title: 'x', isShown: true, isFocused: false, isPlaced: true }],
  }))
  on('session.messages', () => ({ value: history.map(text => ({ role: 'user' as const, text, toolUses: [] })) }))
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  on('skill.prompt', (_, e) => ({ text: e.text }))
  on('env.get', (_, e) => ({ value: e.name === 'HOME' ? '/home/me' : undefined }))
  on('fs.read', (_, e) => {
    seen.reads++
    const text = files[e.path.replaceAll('\\', '/').replace(/^[A-Z]:/i, '')]
    if (text === undefined) throw new Error(`missing: ${e.path}`)
    return { value: text }
  })
  on('session.usage', () => ({ value: { startedAt: START, context: { window: 200_000 }, rateLimits: [] } }))
  return { clock, seen }
}

const course = () => ({
  '/home/me/.become-an-expert/courses.json': JSON.stringify({ active: 'sql', courses: [{ id: 'other', path: '/x' }, { id: 'sql', path: '/c/sql' }] }),
  '/c/sql/course.json': JSON.stringify({ title: 'SQL', language: 'en', progress: 'progress.md', levels: ['Newcomer', 'Reader', 'Analyst'] }),
  '/c/sql/progress.md': TEXT,
})

const LEARN = { skill: 'become-an-expert:learn', text: "You are the learner's tutor for a Become-An-Expert course.", frontmatter: {} }

test('the learn skill opens the panel, which follows the files on every surface', async ($, on) => {
  const files = course()
  const { clock, seen } = engine(on, files)
  await $.session.start({ cwd: '/c', surface: 'desktop', isInteractive: true })
  await $.skill.prompt({ skill: 'pdf', text: 'x', frontmatter: {} })
  await clock.advance(20_000)
  expect(seen).toEqual({ opened: 0, reads: 0, isClosed: false })
  await $.skill.prompt(LEARN)
  await clock.advance(1)
  expect(seen.opened).toBe(1)

  for (const surface of ['terminal', 'desktop', 'vscode', 'mobile'] as const) {
    const ui = await $.ui.mount({ ...PANE, surface })
    for (const text of [/^SQL$/, /^Level 1$/, /^Newcomer$/, /^50 \/ 100$/, /^M02 Joins$/, /^M01 NULL$/, /^tomorrow$/, /^0\/2$/]) {
      expect(await ui.find({ type: 'Text', text })).toBeDefined()
    }
    expect(await ui.find({ type: 'Text', text: /^M03 Windows$/ })).toBeUndefined()
    await ui.press({ key: 'details' })
    expect(await ui.find({ type: 'Text', text: /^M03 Windows$/ })).toBeDefined()
    await ui.press({ key: 'details' })
    await ui.unmount()
  }

  files['/c/sql/progress.md'] = TEXT.replace('- [ ] [M01', '- [x] [M01')
  await clock.advance(60_000)
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  for (const text of [/^1\/2$/, /^200 \/ 300$/, /^today$/, /^Reader$/]) {
    expect(await ui.find({ type: 'Text', text })).toBeDefined()
  }
  await ui.unmount()

  // An unreadable file keeps the last state and says so.
  delete (files as Record<string, string>)['/c/sql/progress.md']
  await clock.advance(5000)
  const later = await $.ui.mount({ ...PANE, surface: 'desktop' })
  expect(await later.find({ type: 'Text', text: /cannot be read/ })).toBeDefined()
  expect(await later.find({ type: 'Text', text: /^Reader$/ })).toBeDefined()
  await later.unmount()
})

test('the export button appears with the first passed module and reports the result', async ($, on) => {
  const files = course()
  const { clock } = engine(on, files)
  const ran: string[][] = []
  let works = true
  on('process.run', (_, e) => {
    ran.push([...e.argv])
    // The first name is not installed, as on many Windows computers.
    if (e.argv[0] === 'python3') throw new Error('not found')
    return { value: { exitCode: works ? 0 : 1, stdout: '', stderr: '', isStdoutTruncated: false, isStderrTruncated: false } }
  })
  await $.skill.prompt(LEARN)
  await clock.advance(1)
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  expect(await ui.find({ type: 'Button', key: 'export' })).toBeUndefined()
  files['/c/sql/progress.md'] = TEXT.replace('- [ ] [M01', '- [x] [M01')
  await clock.advance(5000)
  await ui.press({ key: 'export' })
  expect(await ui.find({ type: 'Text', text: /Saved in the course folder/ })).toBeDefined()
  expect(ran.map(a => a[0])).toEqual(['python3', 'python'])
  expect(ran[1]!.slice(2)).toEqual(['--open'])
  works = false
  await ui.press({ key: 'export' })
  expect(await ui.find({ type: 'Text', text: /did not work/ })).toBeDefined()
  await ui.unmount()
})

test('a completed course is celebrated and can be shared', async ($, on) => {
  const files = course()
  const { clock } = engine(on, files)
  const ran: string[][] = []
  on('process.run', (_, e) => {
    ran.push([...e.argv])
    return { value: { exitCode: 0, stdout: '', stderr: '', isStdoutTruncated: false, isStderrTruncated: false } }
  })
  await $.skill.prompt(LEARN)
  await clock.advance(1)
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  expect(await ui.find({ type: 'Button', key: 'share' })).toBeUndefined()
  files['/c/sql/progress.md'] = TEXT.replaceAll('- [ ]', '- [x]')
  await clock.advance(5000)
  expect(await ui.find({ type: 'Text', text: /Course completed/ })).toBeDefined()
  expect(await ui.find({ type: 'Text', text: /all 3 modules/ })).toBeDefined()
  await ui.press({ key: 'share' })
  expect(ran[0]!.slice(2)).toEqual(['--share'])
  expect(await ui.find({ type: 'Text', text: /You decide what you post/ })).toBeDefined()
  await ui.press({ key: 'export' })
  expect(ran[1]!.slice(2)).toEqual(['--open'])
  await ui.unmount()
})

test('the panel shows what counts in the next module', async ($, on) => {
  const files = course()
  const { clock } = engine(on, files)
  await $.skill.prompt(LEARN)
  await clock.advance(1)
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  expect(await ui.find({ type: 'Text', text: /Passed when/ })).toBeUndefined()
  files['/c/sql/modules/M02 Joins.md'] = '<!-- course:pass -->\n## Passed when\n\n- [x] you predict `count`,\n- [ ] you find a fault.\n\n<!-- course:sources -->\n- [ ] no'
  await clock.advance(5000)
  expect(await ui.find({ type: 'Text', text: /^✓ you predict count$/ })).toBeDefined()
  expect(await ui.find({ type: 'Text', text: /^○ you find a fault$/ })).toBeDefined()
  expect(await ui.find({ type: 'Text', text: /○ no/ })).toBeUndefined()
  await ui.unmount()
})

test('the panel names what is due in other courses', async ($, on) => {
  const files: Record<string, string> = course()
  const { clock } = engine(on, files)
  await $.skill.prompt(LEARN)
  await clock.advance(1)
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  // The other course cannot be read: the rest of the panel stays.
  expect(await ui.find({ type: 'Text', text: /Also due/ })).toBeUndefined()
  expect(await ui.find({ type: 'Text', text: /^SQL$/ })).toBeDefined()
  files['/x/course.json'] = JSON.stringify({ title: 'Baking' })
  files['/x/progress.md'] = TEXT
  await clock.advance(5000)
  expect(await ui.find({ type: 'Text', text: /Baking/ })).toBeUndefined()
  await clock.advance(60_000) // past midnight, now it is due
  expect(await ui.find({ type: 'Text', text: /^Baking$/ })).toBeDefined()
  expect(await ui.find({ type: 'Text', text: /^1 module$/ })).toBeDefined()
  await ui.unmount()
})

test('module pages are found in both link styles', () => {
  expect(pageOf(TEXT, 'M02', 'a/', 'modules')).toBe('a/modules/M02 Joins.md')
  expect(pageOf(GERMAN, 'M02', '', 'Module')).toBe('Module/M02 Private Endpoint und DNS.md')
  expect(pageOf(TEXT, 'M09', '', 'modules')).toBe('')
  expect(criteriaOf('<!-- course:pass -->\n- plain')).toEqual([])
  expect(criteriaOf('no marker')).toEqual([])
})

test('a closed panel reads nothing until it is opened again', async ($, on) => {
  const { clock, seen } = engine(on, course())
  await $.skill.prompt(LEARN)
  await clock.advance(5000)
  seen.isClosed = true
  await clock.advance(5000)
  const before = seen.reads
  await clock.advance(60_000)
  expect(seen.reads).toBe(before)
  seen.isClosed = false
  await $.skill.prompt(LEARN)
  await clock.advance(5000)
  expect(seen.opened).toBe(2)
  expect(seen.reads).toBeGreaterThan(before)
})

test('a resumed learning session opens the panel', async ($, on) => {
  const { clock, seen } = engine(on, course(), [LEARN.text])
  await $.session.start({ cwd: '/c', surface: 'desktop', isInteractive: true })
  await clock.advance(1)
  expect(seen.opened).toBe(1)
})

test('without a course the panel says how to get one', async ($, on) => {
  const { clock } = engine(on, {})
  await $.skill.prompt(LEARN)
  await clock.advance(1)
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  expect(await ui.find({ type: 'Text', text: /No course yet/ })).toBeDefined()
  await ui.unmount()
})

test('structure is read in any language and both link styles', () => {
  const p = parse(GERMAN, '2026-12-28')
  // The name as the module list shows it, so both places read the same.
  expect(p.next).toBe('M02 Private Endpoint')
  expect(p.stages.length).toBe(1)
  expect(p.stages[0]!.modules.map(m => m.status)).toEqual(['passed', 'open'])
  // The newest entry has no date, so nothing is left to review.
  expect(p.reviews).toEqual([])
  // Two days with M01 and one passed module.
  expect(p.level.points).toBe(250)
  expect(parse(TEXT, '2026-12-28').stages[0]!.modules[0]!.status).toBe('started')
  expect(parse(TEXT, '2026-12-29').reviews[0]!.due).toBe(true)
})

test('module names may hold commas and brackets', () => {
  const p = parse('**Next:** [M01 Yes, no (maybe)](<modules/M01 Yes, no (maybe).md>), then review\n- [ ] [M01 Yes, no (maybe)](<modules/M01 Yes, no (maybe).md>)', '2026-12-28')
  expect(p.next).toBe('M01 Yes, no (maybe)')
  expect(p.stages[0]!.modules[0]!.name).toBe('Yes, no (maybe)')
})

test('levels, dates and durations', () => {
  expect(levelFrom(99, []).nr).toBe(1)
  expect(levelFrom(100, []).nr).toBe(2)
  expect(levelFrom(99_999, ['a', 'b']).isMax).toBe(true)
  expect(isoDate('4.1.2027')).toBe('2027-01-04')
  expect(isoDate('soon')).toBe('')
  const en = wordsFor('en')
  expect(when('2026-12-27', '2026-12-28', en)).toBe('overdue')
  expect(when('2027-01-06', '2026-12-28', en)).toBe('01-06')
  expect(when('2027-01-06', '2026-12-28', wordsFor('de'))).toBe('06.01.')
  expect(duration(59)).toBe('59 min')
  expect(duration(125)).toBe('2 h 05 min')
})

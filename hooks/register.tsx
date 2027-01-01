import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register } from 'claude-code'

import type { Snapshot } from '../types'
import { criteriaOf, pageOf, parse } from './progress'
import type { Module } from './progress'
import { duration, when, wordsFor } from './words'

const PANE = 'become-an-expert'
// A sentence of skills/learn/SKILL.md. It marks a resumed learning session.
const TUTOR = /tutor for a Become-An-Expert course/i

const EMPTY: Snapshot = { text: '', title: '', language: '', levels: [], criteria: [], others: [], today: '', problem: '' }
const snapshot = atom({ plugin: 'become-an-expert', key: 'snapshot' } as const, EMPTY, { shape: 'snapshot-3' })
const details = atom({ plugin: 'become-an-expert', key: 'details' } as const, false)
const minutes = atom({ plugin: 'become-an-expert', key: 'minutes' } as const, 0)
const exported = atom({ plugin: 'become-an-expert', key: 'exported' } as const, '' as '' | 'running' | 'done' | 'shared' | 'failed')
const open = atom({ plugin: 'become-an-expert', key: 'open' } as const, false)

type Registry = { active?: string; courses?: { id: string; path: string }[] }
type Course = { title?: string; language?: string; progress?: string; modules?: string; levels?: string[] }

/** The active course, from ~/.become-an-expert/courses.json and the course's own course.json. */
async function load($: EngineInterface, today: string): Promise<Omit<Snapshot, 'today'>> {
  // USERPROFILE first: on Windows a shell may set HOME elsewhere, and course.py uses USERPROFILE too.
  const home = (await $.env.get('USERPROFILE')) ?? (await $.env.get('HOME')) ?? ''
  let registry: Registry
  try {
    registry = JSON.parse(await $.fs.read(`${home}/.become-an-expert/courses.json`)) as Registry
  } catch {
    return { ...EMPTY, problem: 'no-course' }
  }
  const entry = registry.courses?.find(c => c.id === registry.active) ?? registry.courses?.[0]
  if (!entry) return { ...EMPTY, problem: 'no-course' }
  const course = JSON.parse(await $.fs.read(`${entry.path}/course.json`)) as Course
  const progress = course.progress ?? 'progress.md'
  const text = await $.fs.read(`${entry.path}/${progress}`)
  return {
    text,
    criteria: await criteria($, entry.path, text, progress, course.modules ?? 'modules'),
    others: await dueElsewhere($, (registry.courses ?? []).filter(c => c !== entry), today),
    title: course.title ?? '',
    language: course.language ?? '',
    levels: course.levels ?? [],
    problem: '',
  }
}

/** What is due in the other courses. One that cannot be read is left out, the tutor's menu names it. */
async function dueElsewhere($: EngineInterface, courses: { id: string; path: string }[], today: string) {
  const all = await Promise.all(
    courses.map(async ({ id, path }) => {
      try {
        const course = JSON.parse(await $.fs.read(`${path}/course.json`)) as Course
        const text = await $.fs.read(`${path}/${course.progress ?? 'progress.md'}`)
        return { title: course.title ?? id, due: parse(text, today).reviews.filter(r => r.due).length }
      } catch {
        return { title: id, due: 0 }
      }
    }),
  )
  return all.filter(c => c.due > 0)
}

/** What counts in the next module, and what of it is met. A page that cannot be read leaves the rest of the panel alone. */
async function criteria($: EngineInterface, folder: string, text: string, progress: string, modules: string) {
  const nr = parse(text, '').next.split(' ')[0]!
  if (nr === '') return []
  try {
    const page = pageOf(text, nr, progress.slice(0, progress.lastIndexOf('/') + 1), modules)
    return page === '' ? [] : criteriaOf(await $.fs.read(`${folder}/${page}`))
  } catch {
    return []
  }
}

async function refresh($: EngineInterface) {
  const now = await $.clock.now()
  const { startedAt } = await $.session.usage()
  const elapsed = Math.max(0, Math.floor((now - startedAt) / 60_000))
  if (elapsed !== (await read($, minutes))) await update($, minutes, () => elapsed)

  const d = new Date(now)
  const two = (n: number) => String(n).padStart(2, '0')
  const today = `${d.getFullYear()}-${two(d.getMonth() + 1)}-${two(d.getDate())}`
  const before = await read($, snapshot)
  let after: Snapshot
  try {
    after = { ...(await load($, today)), today }
  } catch {
    // Keep the last good state: sync tools lock files for a moment.
    after = { ...before, today, problem: 'unreadable' }
  }
  if (JSON.stringify(after) !== JSON.stringify(before)) await update($, snapshot, () => after)
}

let polling = false

/** Polls only while the panel is open, so ordinary sessions read nothing. */
async function follow($: EngineInterface) {
  if (!polling) {
    polling = true
    const timer = $.clock.every(5000, async () => {
      if ((await $.ui.panes()).some(p => p.id === PANE)) return refresh($)
      timer.cancel()
      polling = false
      await update($, open, () => false)
    })
  }
  await refresh($)
}

async function show($: EngineInterface) {
  await update($, open, () => true)
  await follow($)
  await $.ui.open({ id: PANE, title: 'Become an Expert' })
}

/** Writes the learning record of the active course and opens it, or the folder and LinkedIn to share it. */
async function exportRecord($: EngineInterface, share = false) {
  if ((await read($, exported)) === 'running') return
  await update($, exported, () => 'running' as const)
  const script = `${$.plugin.root}/skills/new-course/scripts/export.py`
  // The command is called differently from system to system, and may be missing.
  for (const python of ['python3', 'python', 'py']) {
    try {
      const { exitCode } = await $.process.run([python, script, share ? '--share' : '--open'], { timeoutMs: 90_000 })
      if (exitCode === 0) return await update($, exported, () => (share ? 'shared' : 'done') as 'shared' | 'done')
    } catch {
      // Not installed under this name: try the next one.
    }
  }
  await update($, exported, () => 'failed' as const)
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    await $.command.register({ name: 'course', description: 'Show your course progress beside the chat' })
    if (await read($, open)) {
      // The module was reloaded: the panel is still there, its timer is not.
      void follow($)
    } else {
      const history = await $.session.messages()
      if (!('deny' in history) && history.some(m => m.role === 'user' && TUTOR.test(m.text))) void show($)
    }
    return next(e)
  })

  on('skill.prompt', { skill: ['become-an-expert:learn', 'learn'] }, async ($, e, next) => {
    if (TUTOR.test(e.text) && !(await read($, open))) void show($)
    return next(e)
  })

  on('turn.complete', async ($, e, next) => {
    if (await read($, open)) void refresh($)
    return next(e)
  })

  on('command.run', { command: 'course' }, async $ => {
    await show($)
    return { text: 'Course progress opened.' }
  })

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const { Box, Button, Text } = $.ui.resolve(e)
    const s = await read($, snapshot)
    const all = await read($, details)
    const elapsed = await read($, minutes)
    const saved = await read($, exported)
    const w = wordsFor(s.language)
    const p = parse(s.text, s.today, s.levels)
    const height = e.surface === 'terminal' ? 1 : 0.3

    if (p.stages.length === 0) {
      return (
        <Box flexDirection="column">
          <Text dimColor={s.problem === 'no-course'} color={s.problem === 'no-course' ? undefined : 'warning'}>
            {s.problem === 'no-course' ? w.noCourse : s.problem === 'unreadable' ? w.unreadable : w.noModules}
          </Text>
        </Box>
      )
    }

    const { level } = p
    const percent = level.isMax ? 100 : Math.round(((level.points - level.from) / (level.to - level.from)) * 100)
    const color = (m: Module) =>
      m.status === 'passed' ? 'success' : m.status === 'started' ? 'warning' : 'promptBorder'

    const modules = p.stages.flatMap(stage => stage.modules)
    const isComplete = modules.every(m => m.status === 'passed')
    const result = (saved === 'done' || saved === 'shared' || saved === 'failed') && (
      <Text size="footnote" dimColor={saved !== 'failed'} color={saved === 'failed' ? 'warning' : undefined}>{w[saved]}</Text>
    )

    return (
      <Box flexDirection="column" gap={1}>
        <Box flexDirection="column">
          {s.title !== '' && <Text weight="semibold">{s.title}</Text>}
          <Box justifyContent="space-between" gap={1}>
            <Text dimColor>{w.session}</Text>
            <Text tabular>{duration(elapsed)}</Text>
          </Box>
        </Box>

        {isComplete && (
          <Box flexDirection="column" gap="xs">
            <Text size="title" weight="bold" color="success">{`🎉 ${w.complete}`}</Text>
            <Text>{w.praise(modules.length)}</Text>
            <Button key="export" label={saved === 'running' ? w.running : w.record} onPress={() => exportRecord($)} />
            <Button key="share" label={w.share} onPress={() => exportRecord($, true)} />
            {result}
          </Box>
        )}

        <Box flexDirection="column" gap="xs">
          {level.title !== '' && <Text dimColor size="footnote">{`${w.level} ${level.nr}`}</Text>}
          <Box justifyContent="space-between" alignItems="flex-end" gap={1}>
            <Text size="title" weight="bold">{level.title || `${w.level} ${level.nr}`}</Text>
            <Text dimColor tabular>{level.isMax ? `${level.points}` : `${level.points} / ${level.to}`}</Text>
          </Box>
          <Box width="100%" height={height} backgroundColor="promptBorder">
            {percent > 0 && <Box width={`${percent}%`} height="100%" backgroundColor="success" />}
          </Box>
        </Box>

        {!isComplete && p.next !== '' && (
          <Box flexDirection="column">
            <Text dimColor size="footnote">{w.next}</Text>
            <Text weight="semibold">{p.next}</Text>
            {s.criteria.length > 0 && <Text dimColor size="footnote">{w.passedWhen}</Text>}
            {s.criteria.map(c => (
              <Text size="footnote" dimColor={!c.isMet} color={c.isMet ? 'success' : undefined}>{`${c.isMet ? '✓' : '○'} ${c.text}`}</Text>
            ))}
          </Box>
        )}

        {p.reviews.length > 0 && (
          <Box flexDirection="column">
            <Text dimColor size="footnote">{w.review}</Text>
            {p.reviews.map(r => (
              <Box justifyContent="space-between" gap={1}>
                <Text>{r.module}</Text>
                <Text dimColor={!r.due} color={r.due ? 'warning' : undefined} tabular>{when(r.iso, s.today, w)}</Text>
              </Box>
            ))}
          </Box>
        )}

        {s.others.length > 0 && (
          <Box flexDirection="column">
            <Text dimColor size="footnote">{w.alsoDue}</Text>
            {s.others.map(c => (
              <Box justifyContent="space-between" gap={1}>
                <Text>{c.title}</Text>
                <Text color="warning" tabular>{w.modules(c.due)}</Text>
              </Box>
            ))}
          </Box>
        )}

        <Box flexDirection="column" gap={all ? 1 : 'sm'}>
          {p.stages.map(stage => (
            <Box flexDirection="column" gap="xs">
              <Box justifyContent="space-between" gap={1}>
                <Text>{stage.name}</Text>
                <Text dimColor tabular>
                  {`${stage.modules.filter(m => m.status === 'passed').length}/${stage.modules.length}`}
                </Text>
              </Box>
              <Box flexDirection="row" gap="xs">
                {stage.modules.map(m => <Box flexGrow={1} height={height} backgroundColor={color(m)} />)}
              </Box>
              {all && (
                <Box flexDirection="column">
                  {stage.modules.map(m => (
                    <Text dimColor={m.status === 'open'} color={m.status === 'open' ? undefined : color(m)}>
                      {`${m.nr} ${m.name}`}
                    </Text>
                  ))}
                </Box>
              )}
            </Box>
          ))}
        </Box>

        {all && <Text dimColor size="footnote">{w.legend}</Text>}

        <Box flexDirection="column" gap="xs">
          <Button key="details" plain dimColor label={all ? w.less : w.more} onPress={() => update($, details, v => !v)} />
          {!isComplete && modules.some(m => m.status === 'passed') && (
            <Button key="export" plain dimColor label={saved === 'running' ? w.running : w.export} onPress={() => exportRecord($)} />
          )}
          {!isComplete && result}
        </Box>

        {s.problem === 'unreadable' && <Text color="warning">{w.unreadable}</Text>}
      </Box>
    )
  })
}

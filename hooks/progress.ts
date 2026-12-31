// Reads a course's progress file. Only the structure counts, never the words,
// so a course can be written in any language. See skills/new-course/references/course-format.md.

export type Module = { nr: string; name: string; status: 'passed' | 'started' | 'open' }
export type Stage = { name: string; modules: Module[] }
export type Review = { module: string; iso: string; due: boolean }
export type Level = { nr: number; title: string; points: number; from: number; to: number; isMax: boolean }
export type Progress = { next: string; stages: Stage[]; reviews: Review[]; level: Level }

// Every session on a module earns points, reviews too, and a passed module earns extra.
// There is no daily streak on purpose: a break is not a setback.
export const POINTS_SESSION = 50
export const POINTS_PASSED = 150

export const DEFAULT_LEVELS = 10

/** Level 2 from 100 points, 3 from 300, 4 from 600 and so on. */
const threshold = (nr: number) => 50 * nr * (nr - 1)

export function levelFrom(points: number, titles: readonly string[]): Level {
  const count = titles.length || DEFAULT_LEVELS
  let nr = 1
  while (nr < count && points >= threshold(nr + 1)) nr++
  return { nr, title: titles[nr - 1] ?? '', points, from: threshold(nr), to: threshold(nr + 1), isMax: nr === count }
}

/** [[Page]], [[Page|Label]] and [Label](file.md) become plain text. */
const plain = (s: string) =>
  s
    .replace(/\[\[([^\]|]+)(?:\|([^\]]+))?\]\]/g, (_, page: string, label?: string) => label ?? page)
    .replace(/\[([^\]]+)\]\((?:<[^>]*>|[^)]*)\)/g, '$1')
    .trim()

/** Path of a module's page, relative to the folder of the progress file or, for [[Page]], inside the module folder. */
export function pageOf(text: string, nr: string, progressFolder: string, moduleFolder: string): string {
  const line = text.split(/\r?\n/).find(l => /^- \[[ xX]\] /.test(l) && plain(l).slice(6).startsWith(`${nr} `)) ?? ''
  const wiki = line.match(/\[\[([^\]|#]+)/)
  if (wiki) return `${moduleFolder}/${wiki[1]!.trim().split('/').at(-1)}.md`
  const link = line.match(/\]\((?:<([^>]*)>|([^)]*))\)/)
  const target = link?.[1] ?? link?.[2] ?? ''
  return target === '' ? '' : `${progressFolder}${decodeURIComponent(target)}`
}

/** The pass criteria that have a box. Older pages have plain bullets, there is no state to show. */
export function criteriaOf(page: string): { text: string; isMet: boolean }[] {
  const parts = page.split(/<!--\s*course:([a-z]+)\s*-->/)
  const section = parts[parts.indexOf('pass') + 1]
  if (!parts.includes('pass') || section === undefined) return []
  return [...section.matchAll(/^- \[([ xX])\] +(.+?)[\s,;.]*$/gm)].map(m => ({
    text: plain(m[2]!).replace(/\*\*|`/g, ''),
    isMet: m[1] !== ' ',
  }))
}

/** 2027-01-06 or 06.01.2027, as YYYY-MM-DD. Empty if there is no date. */
export function isoDate(s: string): string {
  const iso = s.match(/\b(\d{4})-(\d{2})-(\d{2})\b/)
  if (iso) return iso[0]
  const dotted = s.match(/\b(\d{1,2})\.(\d{1,2})\.(\d{4})\b/)
  return dotted ? `${dotted[3]}-${dotted[2]!.padStart(2, '0')}-${dotted[1]!.padStart(2, '0')}` : ''
}

/** Whole days from today to the date, negative once it has passed. */
export const daysUntil = (iso: string, today: string) =>
  Math.round((Date.parse(iso) - Date.parse(today)) / 86_400_000)

export function parse(text: string, today: string, titles: readonly string[] = []): Progress {
  const stages: Stage[] = []
  const latest = new Map<string, Review | undefined>()
  const sessions = new Set<string>()
  let next = ''

  for (const raw of text.split(/\r?\n/)) {
    const line = plain(raw)

    const lead = line.match(/^\*\*[^*]+:\*\*\s*(.+)$/)
    if (lead && next === '') next = lead[1]!.match(/M\d+/)?.[0] ?? ''

    const stage = line.match(/^\*\*([^*]+)\*\*$/)
    if (stage) stages.push({ name: stage[1]!, modules: [] })

    const module = line.match(/^- \[([ xX])\] (M\d+) (.+)$/)
    if (module) {
      if (stages.length === 0) stages.push({ name: '', modules: [] })
      stages.at(-1)!.modules.push({
        nr: module[2]!,
        name: module[3]!,
        status: module[1] === ' ' ? 'open' : 'passed',
      })
    }

    // Journal: date | module | done without help | gap | review on
    const cells = raw.split(/(?<!\\)\|/).slice(1, -1).map(plain)
    const nr = cells[1]?.match(/^M\d+/)?.[0]
    if (cells.length === 5 && nr && isoDate(cells[0]!) !== '') {
      // One session per day and module counts.
      sessions.add(`${isoDate(cells[0]!)} ${nr}`)
      const iso = isoDate(cells[4]!)
      // The newest entry of a module replaces its older review dates.
      latest.set(nr, iso ? { module: cells[1]!, iso, due: iso <= today } : undefined)
    }
  }

  const filled = stages.filter(s => s.modules.length > 0)
  const modules = filled.flatMap(s => s.modules)
  for (const m of modules) if (m.status === 'open' && latest.has(m.nr)) m.status = 'started'

  const reviews = [...latest.values()]
    .filter(r => r !== undefined)
    .sort((a, b) => a.iso.localeCompare(b.iso))
  const passed = modules.filter(m => m.status === 'passed').length

  // The number decides, the name comes from the list: names may hold commas and brackets.
  const following = modules.find(m => m.nr === next)
  return {
    next: following ? `${following.nr} ${following.name}` : '',
    stages: filled,
    reviews,
    level: levelFrom(sessions.size * POINTS_SESSION + passed * POINTS_PASSED, titles),
  }
}

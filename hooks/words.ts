import { daysUntil } from './progress'

const en = {
  session: 'This session',
  level: 'Level',
  next: 'Up next',
  passedWhen: 'Passed when',
  review: 'Review',
  alsoDue: 'Also due',
  modules: (n: number) => (n === 1 ? '1 module' : `${n} modules`),
  overdue: 'overdue',
  today: 'today',
  tomorrow: 'tomorrow',
  more: 'Show all modules',
  less: 'Show less',
  legend: 'Green: passed, orange: in progress',
  export: 'Export what I can do',
  running: 'Exporting ...',
  done: 'Saved in the course folder under exports.',
  failed: 'The export did not work. Ask Claude: export my learning record.',
  complete: 'Course completed',
  praise: (n: number) => `Well done! You passed all ${n} modules.`,
  record: 'Open learning record',
  share: 'Share on LinkedIn',
  shared: 'LinkedIn and the folder with picture and text are open. You decide what you post.',
  noCourse: 'No course yet. Ask Claude to build one with /become-an-expert:new-course.',
  noModules: 'No modules found in the progress file.',
  unreadable: 'The course file cannot be read right now.',
}

const de: typeof en = {
  session: 'Diese Sitzung',
  level: 'Level',
  next: 'Als Nächstes',
  passedWhen: 'Bestanden, wenn',
  review: 'Wiederholen',
  alsoDue: 'Auch fällig',
  modules: n => (n === 1 ? '1 Modul' : `${n} Module`),
  overdue: 'überfällig',
  today: 'heute',
  tomorrow: 'morgen',
  more: 'Alle Module anzeigen',
  less: 'Weniger anzeigen',
  legend: 'Grün: bestanden, orange: in Arbeit',
  export: 'Lernnachweis exportieren',
  running: 'Export läuft ...',
  done: 'Gespeichert im Kursordner unter exports.',
  failed: 'Der Export hat nicht geklappt. Sag Claude: Exportiere meinen Lernnachweis.',
  complete: 'Kurs abgeschlossen',
  praise: n => `Stark! Du hast alle ${n} Module bestanden.`,
  record: 'Lernnachweis öffnen',
  share: 'Auf LinkedIn teilen',
  shared: 'LinkedIn und der Ordner mit Bild und Text sind offen. Du entscheidest, was du postest.',
  noCourse: 'Noch kein Kurs. Lass Claude mit /become-an-expert:new-course einen bauen.',
  noModules: 'Keine Module in der Fortschrittsdatei gefunden.',
  unreadable: 'Die Kursdatei ist gerade nicht lesbar.',
}

export type Words = typeof en

/** The panel speaks English and German. Other courses get English labels around their own text. */
export const wordsFor = (language: string): Words => (/^de\b/i.test(language) ? de : en)

export function when(iso: string, today: string, w: Words): string {
  const days = daysUntil(iso, today)
  if (days < 0) return w.overdue
  if (days === 0) return w.today
  if (days === 1) return w.tomorrow
  return w === de ? `${iso.slice(8)}.${iso.slice(5, 7)}.` : iso.slice(5)
}

/** "45 min" or "1 h 05 min". */
export function duration(minutes: number): string {
  const h = Math.floor(minutes / 60)
  return h === 0 ? `${minutes} min` : `${h} h ${String(minutes % 60).padStart(2, '0')} min`
}

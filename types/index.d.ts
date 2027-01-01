export type Snapshot = {
  /** Text of the course's progress file, empty while no course is known. */
  text: string
  title: string
  language: string
  levels: string[]
  /** Pass criteria of the next module, empty if its page has none with a box. */
  criteria: { text: string; isMet: boolean }[]
  /** Other registered courses with something to review, and how many modules. */
  others: { title: string; due: number }[]
  /** Local date, YYYY-MM-DD. */
  today: string
  problem: '' | 'no-course' | 'unreadable'
}

declare module 'claude-code' {
  interface PluginState {
    'become-an-expert': {
      snapshot: Shaped<Snapshot>
      details: boolean
      minutes: number
      open: boolean
      /** What the export button last did. */
      exported: '' | 'running' | 'done' | 'shared' | 'failed'
    }
  }
}

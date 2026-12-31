export type Snapshot = {
  /** Text of the course's progress file, empty while no course is known. */
  text: string
  title: string
  language: string
  levels: string[]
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

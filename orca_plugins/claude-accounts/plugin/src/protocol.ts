import type { Tier, Tone, WindowView } from './quota'
import type { Link, Report } from './speed'
import type { Log, WeekDay } from './usage'

export type AccountView = {
  n: number
  label: string
  email: string
  tier: Tier | null
  /** `none`: the instance has no Claude credential yet. */
  state: 'loading' | 'ok' | 'limited' | 'none' | 'error'
  status: string
  tone: Tone
  /** The account new requests go to. */
  main: boolean
  windows: WindowView[]
  /** When Anthropic last reported this account's quota; null when it never did. */
  quotaAt: number | null
  /** No fresh report for longer than two query intervals. */
  quotaStale: boolean
  /** Set while Anthropic's rate limit keeps the plugin from asking again. */
  quotaHoldUntil: number | null
  forecast: { text: string; warn: boolean } | null
}
/** `fix` names what the panel can offer: reconnect the tunnel, restart the switcher, or open the login page. */
export type Check = { name: string; state: 'ok' | 'slow' | 'bad' | 'skip'; text: string; fix?: 'tunnel' | 'switch' | 'login'; n?: number }
/** Another account with clearly more room than the one in use. */
export type Suggestion = { n: number; label: string; text: string }
export type Snapshot = {
  accounts: AccountView[]
  updatedAt: number | null
  refreshing: boolean
  today: { tokens: number; cost: number; requests: number; unpriced: number }
  total: { tokens: number; since: number }
  logs: Log[]
  week: WeekDay[]
  maxAccount: number
  /** Set while the local switcher is not answering, or requests go to no listed account. */
  switchError: string | null
  suggestion: Suggestion | null
}

declare module 'orca' {
  interface PluginRequests {
    'accounts.snapshot': { output: Snapshot }
    'accounts.refresh': { output: Snapshot }
    'accounts.speed': { output: { report: Report | null; link: Link } }
    'accounts.use': { input: { n: number }; output: { error: string | null; snapshot: Snapshot } }
    'accounts.save': { input: { n: number; label?: string; key?: string }; output: { error: string | null } }
    'accounts.diagnose': { output: Check[] }
    'accounts.repair': { input: { what: 'tunnel' | 'switch' }; output: { error: string | null } }
    'accounts.remove': { input: { n: number }; output: Snapshot }
  }
  interface PluginPanelEvents {
    'accounts.changed': Snapshot
  }
}

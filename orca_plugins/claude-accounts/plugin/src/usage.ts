import { costOf } from './pricing'

export type Log = {
  id: string
  n: number
  at: number
  model: string
  effort: string
  ms: number | null
  ok: boolean
  status: number | null
  input: number
  write: number
  read: number
  output: number
  cost: number | null
}
export type Sum = { tokens: number; cost: number; requests: number; unpriced: number }
export type Stats = { since: number; total: Sum; days: Record<string, Sum>; logs: Log[]; split?: Record<string, Record<string, Sum>> }
/** `rest` is what was recorded before usage was kept per account. */
export type WeekDay = { day: string; known: boolean; sum: Sum; parts: { n: number; tokens: number; cost: number }[]; rest: number }

export const MAX_LOGS = 80
const MAX_DAYS = 60
const zero = (): Sum => ({ tokens: 0, cost: 0, requests: 0, unpriced: 0 })
export const emptyStats = (now: number): Stats => ({ since: now, total: zero(), days: {}, logs: [] })

export function dayKey(ms: number): string {
  const d = new Date(ms)
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

type Obj = Record<string, unknown>
const obj = (v: unknown): Obj => (v && typeof v === 'object' && !Array.isArray(v) ? (v as Obj) : {})
const count = (v: unknown): number => (typeof v === 'number' && Number.isFinite(v) && v > 0 ? v : 0)
const text = (v: unknown, max: number): string => (typeof v === 'string' ? v.slice(0, max) : '')

/**
 * Keeps only what the panel shows. A gateway record also carries the client API key, the
 * account's email, IPs, response headers and error bodies: none of them may leave this function.
 */
export function toLog(raw: unknown, n: number, now: number): Log | null {
  const r = obj(raw)
  const model = text(r.model, 80) || text(r.alias, 80)
  if (!model) return null
  const t = obj(r.tokens)
  const inp = obj(obj(r.token_breakdown).input)
  const read = count(inp.cache_read_tokens ?? t.cache_read_tokens)
  const write = count(inp.cache_write_tokens ?? t.cache_creation_tokens)
  const input = count(inp.uncached_tokens ?? t.input_tokens)
  const output = count(t.output_tokens)
  const write1h = Math.min(write, count(t.cache_creation_1h_tokens))
  const parsed = Date.parse(text(r.timestamp, 40))
  const code = obj(r.fail).status_code
  const status = typeof code === 'number' && code > 0 ? code : null
  const at = Number.isFinite(parsed) ? parsed : now
  return {
    id: text(r.request_id, 64) || `${n}-${at}-${input}-${output}`,
    n,
    at,
    model,
    effort: text(r.reasoning_effort, 16),
    ms: typeof r.latency_ms === 'number' && r.latency_ms >= 0 ? r.latency_ms : null,
    ok: r.failed !== true,
    status,
    input,
    write,
    read,
    output,
    cost: costOf(model, { input, write5m: write - write1h, write1h, read, output }, {
      fast: r.speed === 'fast',
      us: r.inference_geo === 'us'
    })
  }
}

function add(s: Sum, l: Log): Sum {
  return {
    tokens: s.tokens + l.input + l.write + l.read + l.output,
    cost: s.cost + (l.cost ?? 0),
    requests: s.requests + 1,
    unpriced: s.unpriced + (l.cost === null ? 1 : 0)
  }
}

export function addLogs(prev: Stats, logs: Log[]): Stats {
  if (!logs.length) return prev
  const days = { ...prev.days }
  const split = { ...prev.split }
  let total = prev.total
  for (const l of logs) {
    const k = dayKey(l.at)
    days[k] = add(days[k] ?? zero(), l)
    total = add(total, l)
    split[k] = { ...split[k], [l.n]: add(split[k]?.[l.n] ?? zero(), l) }
  }
  const keep = Object.keys(days).sort().slice(-MAX_DAYS)
  return {
    since: prev.since,
    total,
    days: Object.fromEntries(keep.map((k) => [k, days[k]])),
    split: Object.fromEntries(keep.filter((k) => split[k]).map((k) => [k, split[k]])),
    logs: [...logs, ...prev.logs].sort((a, b) => b.at - a.at).slice(0, MAX_LOGS)
  }
}

export function week(s: Stats, now: number): WeekDay[] {
  const start = dayKey(s.since)
  return Array.from({ length: 7 }, (_, i) => {
    const d = new Date(now)
    d.setDate(d.getDate() - 6 + i)
    const day = dayKey(d.getTime())
    const sum = s.days[day] ?? zero()
    const parts = Object.entries(s.split?.[day] ?? {}).map(([n, x]) => ({ n: Number(n), tokens: x.tokens, cost: x.cost })).sort((a, b) => a.n - b.n)
    const rest = sum.cost - parts.reduce((a, p) => a + p.cost, 0)
    return { day, known: day >= start || sum.requests > 0, sum, parts, rest: rest > 0.0001 ? rest : 0 }
  })
}

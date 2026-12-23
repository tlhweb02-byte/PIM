export type WindowKey = '5h' | '7d' | 'Fable'
export type Tone = 'neutral' | 'success' | 'warning' | 'danger'
/** `at` is when Anthropic reported it; `resetAt` null means no window is running. */
export type Reading = { pct: number; resetAt: number | null; at: number }
export type Readings = Partial<Record<WindowKey, Reading>>
/** `elapsed`: how much of the window's time has passed, in percent; null when its reset time is unknown. */
export type WindowView = { key: WindowKey; pct: number | null; elapsed: number | null; tone: Tone; resetShort: string; resetLong: string; tooltip: string }
export type Tier = { kind: 'pro' | 'max' | 'ultra' | 'other'; label: string }

type Obj = Record<string, unknown>
const obj = (v: unknown): Obj => (v && typeof v === 'object' && !Array.isArray(v) ? (v as Obj) : {})

function reading(pct: unknown, reset: unknown, at: number): Reading | undefined {
  const p = typeof pct === 'string' && pct.trim() ? Number(pct) : pct
  if (typeof p !== 'number' || !Number.isFinite(p)) return undefined
  const ms = typeof reset === 'string' ? (/^\d+$/.test(reset) ? Number(reset) * 1000 : Date.parse(reset)) : NaN
  return { pct: Math.max(0, Math.min(100, Math.round(p))), resetAt: Number.isFinite(ms) ? ms : null, at }
}

/** Body of GET api.anthropic.com/api/oauth/usage. */
export function parseUsage(body: unknown, at: number): Readings {
  const b = obj(body)
  const out: Readings = {}
  const w5 = obj(b.five_hour)
  const w7 = obj(b.seven_day)
  out['5h'] = reading(w5.utilization, w5.resets_at, at)
  out['7d'] = reading(w7.utilization, w7.resets_at, at)
  const limits = Array.isArray(b.limits) ? b.limits.map(obj) : []
  const scoped = limits.find((l) => l.scope && /fable/i.test(JSON.stringify(l.scope)))
  const legacy = obj(b.iguana_necktie)
  out.Fable = scoped ? reading(scoped.percent, scoped.resets_at, at) : reading(legacy.utilization, legacy.resets_at, at)
  return out
}

/** Rate-limit headers the gateway kept from the account's latest reply. */
export function parseSignals(quota: unknown): Readings {
  const q = obj(quota)
  const at = Date.parse(String(q.observed_at ?? ''))
  if (!Number.isFinite(at)) return {}
  const h = Object.fromEntries(Object.entries(obj(q.signals)).map(([k, v]) => [k.toLowerCase(), v]))
  const get = (w: string) => {
    const u = h[`anthropic-ratelimit-unified-${w}-utilization`]
    return typeof u === 'string' && u.trim() ? reading(Number(u) * 100, h[`anthropic-ratelimit-unified-${w}-reset`], at) : undefined
  }
  return { '5h': get('5h'), '7d': get('7d') }
}

/** Usage only grows inside one window, so of two reports on the same window the higher is current. */
export function mergeReading(a: Reading | undefined, b: Reading | undefined): Reading | undefined {
  if (!a || !b) return a ?? b
  if (a.resetAt !== null && b.resetAt !== null) {
    if (Math.abs(a.resetAt - b.resetAt) > 120_000) return a.resetAt > b.resetAt ? a : b
    return a.pct >= b.pct ? a : b
  }
  return a.at >= b.at ? a : b
}

export function mergeReadings(a: Readings, b: Readings): Readings {
  return { '5h': mergeReading(a['5h'], b['5h']), '7d': mergeReading(a['7d'], b['7d']), Fable: mergeReading(a.Fable, b.Fable) }
}

type Room = { n: number; label: string; state: string; main: boolean; quotaStale: boolean; windows: WindowView[] }

/** Offers another account once the one in use is nearly full. It only suggests: switching stays a person's choice. */
export function suggest(accounts: Room[]): { n: number; label: string; text: string } | null {
  const pct = (a: Room, k: WindowKey) => a.windows.find((w) => w.key === k)?.pct ?? null
  const cur = accounts.find((a) => a.main)
  if (!cur || !['ok', 'limited'].includes(cur.state)) return null
  const used = Math.max(pct(cur, '5h') ?? 0, pct(cur, '7d') ?? 0)
  if (used < 80) return null
  let best: { a: Room; h5: number; d7: number; top: number } | null = null
  for (const a of accounts) {
    const h5 = pct(a, '5h'), d7 = pct(a, '7d')
    if (a.main || a.state !== 'ok' || a.quotaStale || h5 === null || d7 === null) continue // never recommend on a guess
    const top = Math.max(h5, d7)
    if (top < 80 && used - top >= 20 && (!best || top < best.top)) best = { a, h5, d7, top }
  }
  return best && { n: best.a.n, label: best.a.label, text: `${best.a.label} 更宽裕：5h 剩 ${100 - best.h5}%，7d 剩 ${100 - best.d7}%` }
}

export function toneFor(pct: number | null): Tone {
  return pct === null ? 'neutral' : pct >= 80 ? 'danger' : pct >= 50 ? 'warning' : 'success'
}

function untilText(ms: number): { short: string; long: string } {
  const min = Math.max(1, Math.ceil(ms / 60_000))
  const d = Math.floor(min / 1440)
  const h = Math.floor((min % 1440) / 60)
  const m = min % 60
  if (d) return { short: `${d}d${h}h`, long: `${d}d ${h}h 后重置` }
  if (h) return { short: `${h}h${String(m).padStart(2, '0')}m`, long: `${h}h ${m}m 后重置` }
  return { short: `${m}m`, long: `${m}m 后重置` }
}

const HOURS: Record<WindowKey, number> = { '5h': 5, '7d': 168, Fable: 168 }

export function windowView(key: WindowKey, r: Reading | undefined, now: number): WindowView {
  const none = (long: string): WindowView => ({ key, pct: null, elapsed: null, tone: 'neutral', resetShort: '', resetLong: long, tooltip: `${key} 窗口：${long}` })
  if (!r) return none('等待同步')
  if (r.resetAt === null) {
    return { key, pct: r.pct, elapsed: null, tone: toneFor(r.pct), resetShort: '', resetLong: r.pct === 0 ? '尚未开始计时' : '重置时间未知', tooltip: `${key} 窗口：已用 ${r.pct}%` }
  }
  if (r.resetAt <= now) return none('已重置，等待同步')
  const u = untilText(r.resetAt - now)
  const d = new Date(r.resetAt)
  const clock = `${d.getMonth() + 1}/${d.getDate()} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
  const elapsed = Math.min(100, Math.max(0, Math.round(100 - (r.resetAt - now) / (HOURS[key] * 36_000))))
  return { key, pct: r.pct, elapsed, tone: toneFor(r.pct), resetShort: u.short, resetLong: u.long, tooltip: `${key} 窗口：已用 ${r.pct}%，剩余 ${100 - r.pct}% · ${u.long}（${clock}）` }
}

/** Body of GET api.anthropic.com/api/oauth/profile. */
export function tierOf(profile: unknown): Tier | null {
  const p = obj(profile)
  const org = obj(p.organization)
  const type = `${String(org.organization_type ?? '')} ${String(org.rate_limit_tier ?? '')}`
  if (!type.trim()) return null
  const x = /(\d+)x/i.exec(type)?.[1]
  const tail = x ? ` ${x}x` : ''
  if (/ultra/i.test(type)) return { kind: 'ultra', label: `Ultra${tail}` }
  if (/max/i.test(type) || obj(p.account).has_claude_max === true) return { kind: 'max', label: `Max${tail}` }
  if (/pro\b/i.test(type) || obj(p.account).has_claude_pro === true) return { kind: 'pro', label: 'Pro' }
  return { kind: 'other', label: String(org.organization_type ?? '').replace(/^claude_/, '').slice(0, 20) || '未知套餐' }
}

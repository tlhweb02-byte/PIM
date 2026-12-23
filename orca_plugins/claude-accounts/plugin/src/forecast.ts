/** One report of a quota window, kept to see how fast it fills. */
export type Sample = { at: number; pct: number; resetAt: number }
export type Forecast = { fullAt: number; beforeReset: boolean }

const MIN = 60_000
const RULES = {
  '5h': { look: 60 * MIN, span: 15 * MIN, gap: 4 * MIN },
  '7d': { look: 24 * 60 * MIN, span: 180 * MIN, gap: 30 * MIN }
}
export type ForecastKey = keyof typeof RULES
const MIN_GROWTH = 3 // percentages arrive rounded, so smaller changes say nothing about speed

/** Returns the same list when the report adds nothing new. */
export function addSample(list: Sample[], s: Sample, key: ForecastKey): Sample[] {
  const last = list[list.length - 1]
  if (!last || Math.abs(last.resetAt - s.resetAt) > 2 * MIN || s.pct < last.pct) return last && s.at <= last.at ? list : [s]
  if (s.at <= last.at || (s.pct === last.pct && s.at - last.at < RULES[key].gap)) return list
  const next = [...list, s]
  while (next.length > 2 && next[1].at <= s.at - RULES[key].look) next.shift()
  return next
}

/** Null when there is too little recent change to say anything. */
export function forecast(list: Sample[], key: ForecastKey, now: number): Forecast | null {
  const { look, span } = RULES[key]
  const last = list[list.length - 1]
  if (!last || last.pct >= 100 || last.resetAt <= now || now - last.at > look / 2) return null
  const first = list.find((x) => x.at >= now - 1.5 * look)!
  const ms = last.at - first.at, grown = last.pct - first.pct
  if (ms < span || grown < MIN_GROWTH) return null
  const fullAt = last.at + ((100 - last.pct) * ms) / grown
  return { fullAt, beforeReset: fullAt < last.resetAt }
}

function wait(ms: number): string {
  const min = Math.round(ms / MIN)
  if (min < 1) return '马上'
  if (min < 60) return `约 ${min} 分钟后`
  const h = Math.floor(min / 60)
  return h < 24 ? `约 ${h} 小时${min % 60 ? ` ${min % 60} 分` : ''}后` : `约 ${Math.floor(h / 24)} 天${h % 24 ? ` ${h % 24} 小时` : ''}后`
}

/** One line for the panel: the window that runs out first, or that the current pace is fine. */
export function forecastText(of: Partial<Record<ForecastKey, Forecast | null>>, now: number): { text: string; warn: boolean } | null {
  const known = (['5h', '7d'] as const).flatMap((k) => (of[k] ? [{ k, f: of[k]! }] : []))
  const first = known.filter((x) => x.f.beforeReset).sort((a, b) => a.f.fullAt - b.f.fullAt)[0]
  if (first) return { text: `照最近的速度，${first.k} ${wait(first.f.fullAt - now)}用完`, warn: true }
  return known.length ? { text: `照最近的速度，${known.map((x) => x.k).join(' 和 ')} 重置前用不完`, warn: false } : null
}

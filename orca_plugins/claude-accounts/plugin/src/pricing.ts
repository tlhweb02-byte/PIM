// USD per million tokens: [input, 5m cache write, 1h cache write, cache read, output].
// Source: https://platform.claude.com/docs/en/about-claude/pricing (read 2026-12-23).
type Price = [number, number, number, number, number]
const PRICES: Record<string, Price> = {
  'fable-5-2': [8, 10, 16, 0.2, 40],
  'fable-5-1': [10, 12.5, 20, 0.25, 50],
  'fable-5': [10, 12.5, 20, 1, 50],
  'opus-5-6': [4, 5, 8, 0.2, 20],
  'opus-5-5': [4, 5, 8, 0.2, 20],
  'opus-5': [5, 6.25, 10, 0.5, 25],
  'opus-4-8': [5, 6.25, 10, 0.5, 25],
  'opus-4-7': [5, 6.25, 10, 0.5, 25],
  'opus-4-6': [5, 6.25, 10, 0.5, 25],
  'opus-4-5': [5, 6.25, 10, 0.5, 25],
  'sonnet-5-6': [2, 2.5, 4, 0.1, 10],
  'sonnet-5-5': [2, 2.5, 4, 0.1, 10],
  'sonnet-5': [2, 2.5, 4, 0.2, 10],
  'sonnet-4-6': [3, 3.75, 6, 0.3, 15],
  'sonnet-4-5': [3, 3.75, 6, 0.3, 15],
  'haiku-5-5': [0.1, 0.125, 0.2, 0.01, 0.5],
  'haiku-4-5': [1, 1.25, 2, 0.1, 5]
}
const HAIKU_55_LONG: Price = [0.5, 0.625, 1, 0.05, 2.5]
const FAST = new Set(['fable-5-2', 'opus-5-6', 'opus-5-5', 'opus-5'])
const NO_GEO = new Set(['opus-4-5', 'sonnet-4-5', 'haiku-4-5'])

export type Tokens = { input: number; write5m: number; write1h: number; read: number; output: number }

export function modelKey(model: string): string {
  return /claude-([a-z]+-\d+(?:-\d{1,2})?)(?!\d)/i.exec(model)?.[1].toLowerCase() ?? ''
}

/** Null when the model has no known price: never guess. */
export function costOf(model: string, t: Tokens, opts: { fast?: boolean; us?: boolean } = {}): number | null {
  const key = modelKey(model)
  let p = Object.hasOwn(PRICES, key) ? PRICES[key] : undefined
  if (!p) return null
  if (key === 'haiku-5-5' && t.input + t.write5m + t.write1h + t.read > 100_000) p = HAIKU_55_LONG
  let usd = (t.input * p[0] + t.write5m * p[1] + t.write1h * p[2] + t.read * p[3] + t.output * p[4]) / 1e6
  if (opts.fast && FAST.has(key)) usd *= 2
  if (opts.us && !NO_GEO.has(key)) usd *= 1.1
  return usd
}

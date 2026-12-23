// 「Claude 账号总览」介绍页里能点的演示：运行插件自己的界面代码，后台换成这里的虚构数据，不联网、不读写任何真实账号。
// 由 build.mjs 打包成 assets/claude_accounts/demo.html；#shot 是拍截图用的状态，#light / #dark 固定深浅。
import { forecastText } from '@plugin/forecast'
import { costOf } from '@plugin/pricing'
import type { AccountView, Check, Snapshot } from '@plugin/protocol'
import { suggest, windowView, type WindowKey } from '@plugin/quota'
import { addLogs, dayKey, emptyStats, week, type Log, type Stats, type Sum } from '@plugin/usage'

const MIN = 60_000, HOUR = 60 * MIN, DAY = 24 * HOUR
const born = Date.now()
const shot = /shot/.test(location.hash)

type Demo = { n: number; label: string; email: string; tier: AccountView['tier']; pct: Partial<Record<WindowKey, number>>; reset: Record<WindowKey, number>; full: Partial<Record<'5h' | '7d', number>> }
const reset = (h5: number, d7: number): Record<WindowKey, number> => ({ '5h': born + h5, '7d': born + d7, Fable: born + d7 })
let accounts: Demo[] = [
  { n: 1, label: '工作号', email: 'work@example.com', tier: { kind: 'max', label: 'Max 5x' }, pct: shot ? { '5h': 34, '7d': 41, Fable: 52 } : { '5h': 83, '7d': 46, Fable: 58 },
    reset: reset(shot ? 2.2 * HOUR : 1.7 * HOUR, 2.7 * DAY), full: shot ? {} : { '5h': born + 38 * MIN } },
  { n: 2, label: '备用号', email: 'spare@example.com', tier: { kind: 'pro', label: 'Pro' }, pct: { '5h': 12, '7d': 27 }, reset: reset(3.4 * HOUR, 4.3 * DAY), full: {} }
]
let mainN = 1
let updatedAt = born - 6000
let refreshing = false

/* ---------- 用量 ---------- */
const sum = (cost: number, requests: number): Sum => ({ tokens: Math.round(cost * 2.38e6), cost, requests, unpriced: 0 })
const plus = (a: Sum, b: Sum): Sum => ({ tokens: a.tokens + b.tokens, cost: a.cost + b.cost, requests: a.requests + b.requests, unpriced: 0 })
const DAYS: [number, number][] = [[9.6, 0], [21.4, 6.2], [13.8, 11.5], [30.2, 8.9], [6.1, 17.3], [24.7, 12.6], [14.3, 5.1]]
let stats: Stats = { ...emptyStats(born - 12 * DAY), split: {} }
DAYS.forEach(([a, b], i) => {
  const k = dayKey(born - (6 - i) * DAY)
  const one = sum(a, Math.round(a * 8.6)), two = sum(b, Math.round(b * 9.4))
  stats.days[k] = plus(one, two)
  stats.split![k] = b ? { 1: one, 2: two } : { 1: one }
  stats.total = plus(stats.total, stats.days[k])
})
stats.total.tokens += 612e6 // 7 天以前的

const KINDS: [string, string, number, number, number, number, number][] = [ // 模型、强度、耗时、输入、缓存写、缓存读、输出
  ['claude-opus-5-6', 'high', 18.4, 1240, 6200, 148_000, 1960], ['claude-sonnet-5-6', '', 6.2, 820, 2400, 61_000, 740],
  ['claude-haiku-5-5', '', 2.1, 640, 0, 18_000, 210], ['claude-opus-5-6', 'high', 31.7, 2100, 11_800, 172_000, 3480], ['claude-opus-5-6', '', 9.8, 930, 3100, 96_000, 1120]
]
let serial = 0
function log(n: number, at: number, kind = serial): Log {
  const [model, effort, s, input, write, read, output] = KINDS[kind % KINDS.length]
  serial++
  return { id: 'demo' + serial, n, at, model, effort, ms: s * 1000, ok: true, status: 200, input, write, read, output, cost: costOf(model, { input, write5m: write, write1h: 0, read, output }) }
}
stats.logs = Array.from({ length: 14 }, (_, i) => log(i % 5 === 3 ? 2 : 1, born - (i * 6 + 1) * MIN))

/* ---------- 面板要的数据 ---------- */
function view(a: Demo): AccountView {
  const now = Date.now()
  const windows = (['5h', '7d', 'Fable'] as const).flatMap((k) => (a.pct[k] === undefined ? [] : [windowView(k, { pct: a.pct[k]!, resetAt: a.reset[k], at: now }, now)]))
  const of = a.full['5h'] ? { '5h': { fullAt: a.full['5h'], beforeReset: true } } : { '5h': { fullAt: a.reset['5h'] + HOUR, beforeReset: false }, '7d': { fullAt: a.reset['7d'] + DAY, beforeReset: false } }
  return { n: a.n, label: a.label, email: a.email, tier: a.tier, state: windows.length ? 'ok' : 'none', status: windows.length ? '运行正常' : '未授权', tone: windows.length ? 'success' : 'neutral',
    main: a.n === mainN, windows, quotaAt: updatedAt - 70_000, quotaStale: false, quotaHoldUntil: null, forecast: windows.length ? forecastText(of, now) : null }
}
function snapshot(): Snapshot {
  const now = Date.now(), list = accounts.map(view)
  return { accounts: list, updatedAt, refreshing, today: stats.days[dayKey(now)] ?? sum(0, 0), total: { tokens: stats.total.tokens, since: stats.since }, logs: stats.logs.slice(0, 30),
    week: week(stats, now), maxAccount: 3, switchError: list.some((a) => a.main) ? null : '正在使用的账号不在列表里，请重新选一个', suggestion: suggest(list) }
}

let post: (s: Snapshot) => void = () => {}
const wait = (ms: number) => new Promise((r) => setTimeout(r, shot ? 0 : ms))
let turn = born // 这一条回复从什么时候开始
let next = 0
/** 换号以后很快来一条新请求，记在新账号名下 */
function soon(ms: number): void {
  clearTimeout(next)
  next = window.setTimeout(() => {
    const now = Date.now()
    if (accounts.some((a) => a.n === mainN && a.pct['5h'] !== undefined)) stats = addLogs(stats, [log(mainN, now)])
    updatedAt = turn = now
    post(snapshot())
    soon(14_000)
  }, ms)
}

function toast(text: string): void {
  document.querySelector('.demo-toast')?.remove()
  const el = document.createElement('div')
  el.className = 'demo-toast'
  el.setAttribute('role', 'status')
  el.textContent = text
  document.body.append(el)
  setTimeout(() => el.remove(), 3200)
}

let rate = 62
type Input = { n: number; label?: string }
const handlers: Record<string, (i: Input) => unknown> = {
  'accounts.snapshot': snapshot,
  'accounts.refresh': async () => { await wait(700); updatedAt = Date.now(); return snapshot() },
  'accounts.speed': () => {
    const ms = shot ? 21_000 : Date.now() - turn
    rate = shot ? 64 : Math.round(Math.min(82, Math.max(41, rate + (Math.random() - 0.5) * 16)))
    const wait = ms < 2500 && !shot
    return { report: { active: [{ account: mainN, model: 'claude-opus-5-6', phase: wait ? 'wait' : 'write', blind: false, ms, streamMs: wait ? null : ms - 2400, quietMs: 300, silentMs: 300, rate: wait ? 0 : rate }], last: null },
      link: { state: 'ok', ms: shot ? 168 : 150 + Math.random() * 60 } }
  },
  'accounts.use': ({ n }) => { mainN = n; soon(4000); turn = Date.now(); return { error: null, snapshot: snapshot() } },
  'accounts.save': ({ n, label }) => {
    const old = accounts.find((a) => a.n === n)
    if (old) old.label = label || `账号 ${n}`
    else accounts = [...accounts, { n, label: label || `账号 ${n}`, email: 'new@example.com', tier: null, pct: {}, reset: reset(HOUR, DAY), full: {} }].sort((a, b) => a.n - b.n)
    return { error: null }
  },
  'accounts.remove': ({ n }) => { accounts = accounts.filter((a) => a.n !== n); return snapshot() },
  'accounts.diagnose': async (): Promise<Check[]> => {
    await wait(1300)
    return [{ name: '切换程序', state: 'ok', text: '正常' }, { name: 'SSH 隧道', state: 'ok', text: '已连接' }, ...accounts.map((a, i): Check => a.pct['5h'] === undefined
      ? { name: a.label, state: 'bad', text: '还没授权 Claude', fix: 'login', n: a.n }
      : i ? { name: a.label, state: 'slow', text: '线路很慢，没等到网关回应，请稍后再试', n: a.n } : { name: a.label, state: 'ok', text: '网关、代理和登录都正常（1.2 秒）', n: a.n })]
  },
  'accounts.repair': async () => { await wait(1500); return { error: null } }
}

const demo = {
  shell: { openExternal: () => toast('演示里不打开。真实的插件会在浏览器里打开这个账号的登录页') },
  plugin: { on: (_: string, f: typeof post) => { post = f }, request: async (kind: string, input: Input) => handlers[kind](input) }
}
Object.assign(window, { orca: demo })

/* ---------- 演示页自己的样式和深浅 ---------- */
const css = document.createElement('style')
css.textContent = `:root { --orca-font-sans: -apple-system, BlinkMacSystemFont, "SF Pro Text", "PingFang SC", "Microsoft YaHei", sans-serif; }
#main { scrollbar-width: thin; scrollbar-color: color-mix(in srgb, currentColor 22%, transparent) transparent; }
.demo-toast { position: fixed; z-index: 99; left: 16px; right: 16px; bottom: 16px; padding: 10px 14px; border-radius: 14px; background: #0a84ff; color: #fff; font-size: .75rem; text-align: center; animation: demoIn .25s ease-out; }
@keyframes demoIn { from { opacity: 0; transform: translateY(8px); } }
@media (prefers-reduced-motion: reduce) { .demo-toast { animation: none; } }`
document.head.append(css)

const fixed = /light|dark/.exec(location.hash)?.[0]
const theme = () => {
  let host = 'dark'
  try { host = parent.document.documentElement.dataset.theme ?? 'light' } catch {}
  document.documentElement.classList.toggle('light', (fixed ?? host) !== 'dark')
}
theme()
if (!fixed) try { new MutationObserver(theme).observe(parent.document.documentElement, { attributes: true, attributeFilter: ['data-theme'] }) } catch {}

// 演示里不收真实密钥：密钥框一律停用
new MutationObserver(() => {
  for (const el of document.querySelectorAll<HTMLInputElement>('input[name=key]:not(:disabled)')) { el.disabled = true; el.placeholder = '演示里不用填' }
}).observe(document.documentElement, { childList: true, subtree: true })
if (!shot) soon(12_000)

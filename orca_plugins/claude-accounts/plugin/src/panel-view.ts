// Layout adapted from GPTSWAG cloud-cat-quota (MIT, see LICENSE); the mascot is drawn for this plugin.
import { addLens } from './glass'
import { modelKey } from './pricing'
import { PANEL_CSS } from './panel-style'
import type { AccountView, Check, Snapshot } from './protocol'
import type { WindowView } from './quota'
import { speedView, type SpeedView } from './speed'
import type { Log, WeekDay } from './usage'

const PANEL_URL = 'http://127.0.0.1:6090/'
const SLOW_MS = 110_000
const SPEED_MS = 2000
const RING_R = 34
const RING_C = 2 * Math.PI * RING_R

let snap: Snapshot | null = null
let popOpen = false
let diag: { busy: string; checks: Check[]; note: string } | null = null
let editing: number | null = null
let failure = ''
let speed: SpeedView | null = null
const openLogs = new Set<string>()
const FEW_LOGS = 5
let allLogs = false

const esc = (s: string) => s.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`)
const $ = (id: string) => document.getElementById(id)
const two = (n: number) => String(n).padStart(2, '0')

const icon = (paths: string, cls = '', size = 15) =>
  `<svg class="${cls}" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${paths}</svg>`
const REFRESH = '<path d="M3 12a9 9 0 0 1 15-6.7L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-15 6.7L3 16"/>'
const PULSE = '<path d="M2 12h4l3-8 6 16 3-8h4"/>'
const WINDOW = '<path d="M14 4h6v6M20 4l-9 9M18 14v4a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4"/>'
const SLIDERS = '<path d="M4 7h9M19 7h1M4 17h1M11 17h9"/><circle cx="16" cy="7" r="2.6"/><circle cx="8" cy="17" r="2.6"/>'
const CHECK = '<path d="m5 12.500 4.500 4.500L19 7.500"/>'
const CHEVRON = '<path d="m9 5 7 7-7 7"/>'

// The raccoon from the rako.im logo, typing on a laptop. Class names drive the shared mood animations.
const MASCOT = `<svg class="cat-svg" viewBox="10 12 80 77" fill="none" aria-hidden="true">
  <defs>
    <linearGradient id="mLap" x1="22" y1="68" x2="78" y2="86" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#46566b"/><stop offset="1" stop-color="#28364a"/></linearGradient>
  </defs>
  <g class="cat-head">
    <g transform="translate(10.06 1.6) scale(.078)">
      <path d="M512 290C470 290 425 298 390 308C335 262 270 215 200 212C170 215 158 235 155 255C142 325 165 395 200 450C175 490 150 540 138 597C200 700 300 775 400 805C440 825 480 832 512 832C544 832 584 825 624 805C724 775 824 700 886 597C874 540 849 490 824 450C859 395 882 325 869 255C866 235 854 215 824 212C754 215 689 262 634 308C599 298 554 290 512 290Z" fill="#fff"/>
      <path d="M383.8 323.6C318.6 346.5 259.7 389.2 221.7 447.3C188.2 389.2 162.9 318.9 178.8 252.0C181.2 246.3 184.4 240.9 189.5 237.3C193 234.5 197.3 233.3 201.5 232.1C271.2 234.9 333.1 279 383.8 323.6ZM640.2 323.6C690.9 279 752.8 234.9 822.5 232.1C826.7 233.3 831 234.5 834.5 237.3C839.6 240.9 842.8 246.3 845.2 252.0C861.1 318.9 835.8 389.2 802.3 447.3C764.3 389.2 705.4 346.5 640.2 323.6ZM477.1 599.9C420.4 618.2 348.1 664.2 361.8 733.0C364 741 366.5 749.1 371.2 756.0C375 763.6 382.5 770.4 386.4 776.9C294.9 744.6 215.6 679.1 164.6 597.0C220.4 512.2 362.7 399.5 454.2 495.0C464.2 510.1 470.3 527.4 473.8 545.0C477.3 563 479.3 581.7 477.1 599.9ZM546.9 599.9C544.7 581.7 546.7 563 550.2 545.0C553.7 527.4 559.8 510.1 569.8 495.0C661.3 399.5 803.6 512.2 859.4 597.0C808.4 679.1 729.1 744.6 637.6 776.9C641.5 770.4 649 763.6 652.8 756.0C657.5 749.1 660 741 662.2 733.0C675.9 664.2 603.6 618.2 546.9 599.9ZM510.5 695.0C532.3 696.7 559.7 696.1 573.7 716.0C575.4 719.5 575.6 723.3 576.5 727.0C571.1 756.3 547 784.4 517.5 791.0C499.1 793.2 481.8 782.6 470.5 769.0C459.5 757.4 449.1 743.4 447.5 727.0C450.9 697.3 487.8 697.2 510.5 695.0Z" fill="#000"/>
      <g class="cat-eye-open" fill="#fff"><path class="cat-eye" d="M356.5 515.0C382.9 513.3 416.3 528.1 419.9 557.0C420.5 571.2 406.2 580 393.5 581.0C367.1 582.6 335.2 567.1 330.5 539.0C329.8 524.8 343.9 516.2 356.5 515.0Z"/><path class="cat-eye" d="M667.5 515.0C680.1 516.2 694.2 524.8 693.5 539.0C688.8 567.1 656.9 582.6 630.5 581.0C617.8 580 603.5 571.2 604.1 557.0C607.7 528.1 641.1 513.3 667.5 515.0Z"/></g>
      <g class="cat-eye-closed" stroke="#fff" stroke-width="26" stroke-linecap="round"><path d="M332 542q43 38 86 10"/><path d="M692 542q-43 38-86 10"/></g>
    </g>
    <path class="cat-sweat" d="M80 27s3.500 5 3.500 7.200a3.500 3.500 0 0 1-7 0C76.500 32 80 27 80 27Z" fill="#d8f3ff" stroke="#0a6fc2" stroke-width=".8"/>
  </g>
  <g class="cat-desk"><path d="M20 85h60l-6-15H26Z" fill="url(#mLap)" stroke="#1c2838" stroke-width="1.6" stroke-linejoin="round"/><path d="M31 75h38M29 79.500h42" stroke="#7fd8ff" stroke-width="1.500" stroke-dasharray="4 2.500" stroke-linecap="round"/></g>
  <ellipse class="cat-paw-l" cx="39" cy="73" rx="6" ry="4.300" fill="#000" stroke="#fff" stroke-width="1.600"/>
  <ellipse class="cat-paw-r" cx="61" cy="73" rx="6" ry="4.300" fill="#000" stroke="#fff" stroke-width="1.600"/>
  <text class="cat-zzz" x="48" y="24" text-anchor="middle" font-size="12" font-weight="800" fill="#fff">zZ</text>
</svg>`

function tokens(n: number): string {
  for (const [base, unit] of [[1e9, 'B'], [1e6, 'M'], [1e3, 'K']] as const) {
    if (n >= base) return `${Number((n / base).toFixed(n / base >= 100 ? 1 : 2))}${unit}`
  }
  return String(Math.round(n))
}
function usd(n: number | null): string {
  if (n === null) return '—'
  if (n === 0) return '$0.00'
  return `$${n.toFixed(n >= 1 ? 2 : n >= 0.01 ? 3 : 4)}`
}
function ago(at: number | null): string {
  if (!at) return ''
  const s = Math.max(0, Math.round((Date.now() - at) / 1000))
  return s < 60 ? `${s} 秒前` : s < 3600 ? `${Math.floor(s / 60)} 分钟前` : `${Math.floor(s / 3600)} 小时前`
}
const synced = (s: Snapshot | null) => (s?.updatedAt ? `${ago(s.updatedAt)}同步` : '')
/** The age of the numbers themselves, which can be much older than the last contact with the gateway. */
function quotaAge(a: AccountView): string {
  const wait = a.quotaHoldUntil ? Math.ceil((a.quotaHoldUntil - Date.now()) / 60_000) : 0
  return `${a.quotaAt ? `额度更新于 ${ago(a.quotaAt)}` : '还没有读到额度'}${wait > 0 ? ` · 官方限制查询，约 ${wait} 分钟后再查` : ''}`
}
function clock(ms: number): string {
  const d = new Date(ms)
  const hm = `${two(d.getHours())}:${two(d.getMinutes())}`
  return d.toDateString() === new Date().toDateString() ? hm : `${two(d.getMonth() + 1)}-${two(d.getDate())} ${hm}`
}
function modelName(id: string): string {
  const [family, ...ver] = modelKey(id).split('-')
  return family ? `${family[0].toUpperCase()}${family.slice(1)} ${ver.join('.')}` : id
}
const main = (s: Snapshot | null) => s?.accounts.find((a) => a.main)
const win = (a: AccountView | undefined, k: string) => a?.windows.find((w) => w.key === k)

const labelOf = (s: Snapshot, n: number) => s.accounts.find((a) => a.n === n)?.label ?? `账号 ${n}`

function mood(a: AccountView): { cls: string; dot: string; chip: string; text: string; msg: string } {
  const top = Math.max(win(a, '5h')?.pct ?? 0, win(a, '7d')?.pct ?? 0)
  const tight = (win(a, '5h')?.pct ?? 0) >= (win(a, '7d')?.pct ?? 0) ? '5h' : '7d'
  if (a.state === 'error') return { cls: 'mood-sleep', dot: 'danger', chip: 'danger', text: '需要处理', msg: a.status }
  if (a.state === 'limited') return { cls: 'mood-sleep', dot: 'danger', chip: 'danger', text: '冷却中', msg: `${tight} 额度已用完，等重置或换账号` }
  if (a.state === 'none') return { cls: 'mood-sleep', dot: 'neutral', chip: 'neutral', text: '未授权', msg: '点下方「去授权」登录 Claude' }
  if (a.state === 'loading') return { cls: '', dot: 'neutral', chip: 'neutral', text: '读取中', msg: '正在连接网关…' }
  if (top >= 80) return { cls: 'mood-warn', dot: 'danger', chip: 'danger', text: '接近上限', msg: `${tight} 已用 ${top}%，省着点用` }
  if (top >= 50) return { cls: '', dot: 'warn', chip: 'warn', text: '用量过半', msg: `${tight} 已用 ${top}%` }
  return { cls: '', dot: '', chip: '', text: '运行正常', msg: '额度充足，放心用' }
}

function header(s: Snapshot | null): string {
  const m = main(s)
  const busy = s?.refreshing ?? false
  const tool = (act: string, name: string, tip: string, paths: string, more = '', cls = '') =>
    `<button type="button" class="tbtn" data-act="${act}" aria-label="${name}" title="${tip}" ${more}>${icon(paths, cls)}</button>`
  return `<div class="brand"><h1><span class="p-dot ${m ? mood(m).dot : 'neutral'}"></span><span class="cut">Claude 账号总览</span></h1>
    <span class="when" id="when" title="上次连上网关的时间。额度的更新时间在圆环下方">${busy ? '同步中…' : synced(s)}</span></div>
    <div class="tools">${tool('refresh', '刷新', '刷新：重新读取额度', REFRESH, busy || !s?.accounts.length ? 'disabled' : '', busy ? 'spin' : '')}
    ${tool('diagnose', '诊断', '诊断：检查哪里连不上', PULSE, `aria-expanded="${popOpen && !!diag}"`)}
    ${tool('panel', '账号面板', '账号面板：在浏览器里登录和授权', WINDOW)}
    ${tool('config', '账号设置', '账号设置', SLIDERS, `aria-expanded="${popOpen && !diag}"`)}</div>`
}

/** One value for "is it moving": everything being generated now, coloured by the worst task. */
function speedCard(): string {
  const v = speed
  const tip = `所有正在生成的回复加起来，每秒约生成多少 token（最近 8 秒平均，思考也算）。电脑在跑命令或等你确认时算空闲。claude-vps1 / 2 命令不经过切换程序，不计入。${v?.detail ? `\n\n${v.detail}` : ''}`
  return `<div class="card spd ${v?.level ?? 'idle'}" title="${esc(tip)}"><div class="spd-num"><b>${v?.rate ?? '—'}</b>token/秒</div>
    <div class="spd-info"><div class="spd-top"><h3>实时速度</h3><span class="pill">${esc(v?.label ?? '读取中')}</span>${v?.level === 'stuck' || v?.level === 'off' ? '<button type="button" class="btn alert" data-act="diagnose">诊断</button>' : ''}</div>
    <div>${esc(v?.text ?? '正在读取…')}</div><div class="note ${v?.linkBad ? 'bad' : ''}">${esc(v?.link ?? '')}</div></div></div>`
}
let asking = false
async function pollSpeed(): Promise<void> {
  if (document.hidden || asking || !snap?.accounts.length) return
  asking = true
  try {
    const r = await orca.plugin.request('accounts.speed')
    speed = speedView(r.report, r.link, modelName)
  } catch { speed = speedView(null, null, modelName) }
  asking = false
  const el = $('speed'), html = speedCard()
  if (el && el.dataset.html !== html) { el.innerHTML = html; el.dataset.html = html }
}

// The weekly ring has seven segments, about one day's share each, and a tick at the time passed; the 5h ring stays whole.
const DAY = RING_C / 7
const DAY_GAP = 3.5
const DAY_CAP = 6.5 // the round ends add one stroke width
const DAYS = `<mask id="days" maskUnits="userSpaceOnUse" x="0" y="0" width="84" height="84"><circle cx="42" cy="42" r="${RING_R}" fill="none" stroke="#fff" stroke-width="6.5" stroke-linecap="round" stroke-dasharray="${(DAY - DAY_GAP - DAY_CAP).toFixed(3)} ${(DAY_GAP + DAY_CAP).toFixed(3)}" stroke-dashoffset="${(-(DAY_GAP + DAY_CAP) / 2).toFixed(3)}"/></mask>`

function ring(w: WindowView | undefined, label: string): string {
  const pct = w?.pct ?? null
  const week = label.startsWith('7d')
  const passed = week ? w?.elapsed ?? null : null
  const tip = (w?.tooltip ?? label) + (week ? '\n一格约等于一天的额度' : '') + (passed !== null ? '；刻度是这 7 天已经过去的时间，用量没到刻度就不算快' : '')
  const tick = (cls: string) => `<line class="${cls}" x1="71" x2="81.5" y1="42" y2="42" transform="rotate(${(passed! * 3.6).toFixed(1)} 42 42)"/>`
  return `<div class="gauge" title="${esc(tip)}"><div class="ring-wrap">
      <svg class="ring-svg ${week ? 'week' : ''}" viewBox="0 0 84 84" aria-hidden="true">${week ? DAYS : ''}<g${week ? ' mask="url(#days)"' : ''}><circle class="ring-bg" cx="42" cy="42" r="${RING_R}"/>${pct ? `<circle class="ring-fg ${w?.tone ?? 'neutral'}" cx="42" cy="42" r="${RING_R}" stroke-dasharray="${RING_C.toFixed(2)}" stroke-dashoffset="${(RING_C * (1 - pct / 100)).toFixed(2)}"/>` : ''}</g>${passed !== null ? tick('tick-edge') + tick('tick') : ''}</svg>
      <div class="ring-center"><div class="ring-num">${pct ?? '—'}${pct !== null ? '<small>%</small>' : ''}</div><div class="ring-lbl">${esc(label)}</div></div>
    </div><div class="g-reset">${esc(w?.resetLong ?? '暂无数据')}</div>${passed !== null ? `<div class="g-time"><i></i>时间已过 ${passed}%</div>` : ''}</div>`
}

function bar(w: WindowView | undefined, label: string): string {
  const pct = w?.pct ?? null
  return `<div title="${esc(w?.tooltip ?? label)}"><div class="s-bar-row"><span>${label}</span><b>${pct !== null ? `${pct}%` : '—'}</b></div>
    <div class="s-track ${label === '7d' ? 'week' : ''}"><div class="s-fill ${w?.tone ?? 'neutral'}" style="width:${pct ?? 0}%"></div></div>
    <div class="note cut">${esc(w?.resetShort ? `${w.resetShort} 后重置` : w?.resetLong ?? '')}</div></div>`
}

const tierPill = (a: AccountView) => (a.tier ? `<span class="pill ${a.tier.kind === 'max' || a.tier.kind === 'ultra' ? 'gold' : 'plan'}">${esc(a.tier.label)}</span>` : '')

function seats(s: Snapshot): string {
  const rows = s.accounts.map((a) => `<div class="card seat ${a.main ? 'active' : ''}">
      <div class="seat-top"><span class="seat-name cut" title="${esc(a.label)}">${esc(a.label)}</span>${tierPill(a)}<span class="note cut" title="${esc(a.email)}">${esc(a.email)}</span></div>
      ${a.windows.length ? `<div class="seat-metrics">${bar(win(a, '5h'), '5h')}${bar(win(a, '7d'), '7d')}</div>` : ''}
      <div class="seat-foot"><span class="seat-state ${a.tone}" title="${esc(`${a.status} · ${quotaAge(a)}`)}">${esc(a.status)}${a.quotaStale ? ' · 额度较旧' : ''}</span><div class="seat-acts">
        <button type="button" class="btn" data-act="manage" data-n="${a.n}" title="在浏览器里打开这个账号的登录和授权页面">${a.state === 'none' ? '去授权 ↗' : '管理 ↗'}</button>
        ${a.main ? `<span class="in-use" title="默认的 Claude 正在用这个账号">${icon(CHECK, '', 13)}使用中</span>`
          : a.state === 'none' ? '' : `<button type="button" class="btn" data-act="use" data-n="${a.n}" title="下一条消息起改用这个账号，不用重启">使用这个账号</button>`}</div></div></div>`).join('')
  const ok = s.accounts.filter((a) => a.state === 'ok').length
  return `<section><div class="sec-hd"><h2>我的账号（${ok}/${s.accounts.length} 可用）</h2><span class="note">切换后下一条消息生效</span></div><div class="seat-list">${rows}</div></section>`
}

const dayName = (d: WeekDay, i: number) => (i === 6 ? '今天' : `${Number(d.day.slice(5, 7))}/${Number(d.day.slice(8))}`)
function dayText(s: Snapshot, i: number): string {
  const d = s.week[i]
  if (!d.known) return `${dayName(d, i)}：还没开始统计`
  const parts = d.parts.map((p) => `${labelOf(s, p.n)} ${usd(p.cost)}`)
  if (d.rest) parts.push(`未分账号 ${usd(d.rest)}`)
  return `${dayName(d, i)}：${usd(d.sum.cost)} · ${tokens(d.sum.tokens)} · ${d.sum.requests} 次${parts.length > 1 ? `（${parts.join('，')}）` : ''}`
}
function weekText(s: Snapshot): string {
  const sum = (f: (d: WeekDay) => number) => s.week.reduce((a, d) => a + f(d), 0)
  return `7 天合计 ${usd(sum((d) => d.sum.cost))} · ${tokens(sum((d) => d.sum.tokens))} · ${sum((d) => d.sum.requests)} 次`
}
/** Daily cost, stacked by account. An account keeps its colour whatever else is shown. */
function trend(s: Snapshot): string {
  const top = Math.max(...s.week.map((d) => d.sum.cost))
  if (!top) return ''
  const peak = s.week.findIndex((d) => d.sum.cost === top)
  const seg = (cls: string, cost: number) => (cost > 0 ? `<i class="${cls}" style="flex-grow:${cost}"></i>` : '')
  const cols = s.week.map((d, i) => `<div class="wk-col" data-day="${i}" tabindex="0" role="img" aria-label="${esc(dayText(s, i))}">
      <div class="wk-plot"><span class="wk-val">${d.sum.cost && (i === peak || i === 6) ? `$${d.sum.cost.toFixed(d.sum.cost < 10 ? 1 : 0)}` : ''}</span>
        ${d.sum.cost ? `<div class="wk-bar" style="height:${Math.max(3, Math.round((d.sum.cost / top) * 56))}px">${seg('rest', d.rest)}${[...d.parts].reverse().map((p) => seg(`a${p.n}`, p.cost)).join('')}</div>` : ''}</div>
      <span class="wk-day ${d.known ? '' : 'off'}">${dayName(d, i).replace(/^\d+\//, '<span class="mo">$&</span>')}</span></div>`).join('')
  const ns = [...new Set(s.week.flatMap((d) => d.parts.map((p) => p.n)))].sort((a, b) => a - b)
  const keys = [...ns.map((n) => [`a${n}`, labelOf(s, n)]), ...(s.week.some((d) => d.rest) ? [['rest', '未分账号']] : [])]
  const legend = keys.map(([c, t]) => `<span class="cut" title="${esc(t)}"><i class="${c}"></i>${esc(t)}</span>`).join('')
  return `<div class="wk"><div class="sec-hd"><h3>最近 7 天</h3>${keys.length > 1 ? `<span class="wk-keys note">${legend}</span>` : ''}</div>
    <div class="wk-cols">${cols}</div><div class="wk-read note" id="wkread">${esc(weekText(s))}</div></div>`
}

function usage(s: Snapshot): string {
  const since = new Date(s.total.since)
  const cell = (label: string, value: string, sub: string, tip = '') => `<div class="kpi" title="${tip}"><span class="note">${label}</span><b>${value}</b><span class="note">${sub}</span></div>`
  return `<section><div class="sec-hd"><h2>用量</h2><span class="note">金额按官价估算，不扣费</span></div><div class="card"><div class="kpis">
      ${cell('今日折合', usd(s.today.cost), s.today.unpriced ? `${s.today.unpriced} 条未计价` : `${s.today.requests} 次请求`, '所有账号今天的用量按官方 API 单价估算。订阅账号不会按这个扣费。')}
      ${cell('今日吞吐', tokens(s.today.tokens), 'token')}
      ${cell('累计吞吐', tokens(s.total.tokens), `${since.getMonth() + 1}/${since.getDate()} 起`, '插件开始统计之后的总量，之前的用量不在内')}
    </div>${trend(s)}</div></section>`
}

function diagView(): string {
  const d = diag!
  const mark = { ok: '✓', slow: '!', bad: '✕', skip: '–' }
  const fixes = { tunnel: '重连隧道', switch: '启动切换程序', login: '去授权 ↗' }
  const rows = d.checks.map((c) => `<li class="${c.state}"><b aria-label="${{ ok: '正常', slow: '很慢', bad: '有问题', skip: '未检查' }[c.state]}">${mark[c.state]}</b><div><strong>${esc(c.name)}</strong><span>${esc(c.text)}</span></div>${c.fix && !d.busy
    ? c.fix === 'login' ? `<button type="button" class="btn" data-act="manage" data-n="${c.n}">${fixes.login}</button>` : `<button type="button" class="btn pri" data-act="repair" data-what="${c.fix}" data-sure="1">${fixes[c.fix]}</button>` : ''}</li>`).join('')
  const good = d.checks.length > 0 && d.checks.every((c) => c.state === 'ok')
  const head = d.busy || d.note || (good ? '全部正常' : d.checks.some((c) => c.state === 'bad') ? '有问题的地方已标出' : '没有发现故障，只是线路很慢，请稍后再试')
  const spare = !d.busy && d.checks.length > 0 && !d.checks.some((c) => c.fix === 'tunnel')
  return `<div class="cfg diag"><h2>一键诊断</h2><div class="diag-head" role="status">${esc(head)}</div>${rows ? `<ul>${rows}</ul>` : ''}
    <div class="actions">${spare ? '<button type="button" class="btn del" data-act="repair" data-what="tunnel">重连隧道</button>' : ''}<button type="button" class="btn" data-act="diagnose" ${d.busy ? 'disabled' : ''}>重新检查</button><button type="button" class="btn pri" data-act="cancel">关闭</button></div></div>`
}

function cachePill(l: Log): string {
  const all = l.input + l.write + l.read
  if (!all || (!l.read && !l.write)) return ''
  if (!l.read) return '<span class="pill neutral">首次建缓存</span>'
  const pct = Math.round((l.read / all) * 100)
  return `<span class="pill ${pct >= 80 ? '' : pct >= 30 ? 'gold' : 'neutral'}">缓存 ${pct}%</span>`
}

function logs(s: Snapshot): string {
  const rows = (allLogs ? s.logs : s.logs.slice(0, FEW_LOGS)).map((l) => `<div class="log ${openLogs.has(l.id) ? 'open' : ''} ${l.ok ? '' : 'fail'}" data-log="${esc(l.id)}" role="button" tabindex="0" aria-expanded="${openLogs.has(l.id)}">
      <div class="log-name"><span class="cut" title="${esc(l.model)}">${esc(modelName(l.model))}</span>${l.effort ? `<span class="pill neutral">${esc(l.effort)}</span>` : ''}</div>
      <span class="log-cost">${l.ok ? usd(l.cost) : `失败${l.status ? ` ${l.status}` : ''}`}</span>${icon(CHEVRON, 'chev', 12)}
      <div class="log-r2"><span class="note cut">${clock(l.at)}${l.ms !== null ? ` · ${(l.ms / 1000).toFixed(1)}s` : ''} · ${esc(labelOf(s, l.n))}</span>${cachePill(l)}</div>
      <div class="log-detail">输入 ${tokens(l.input)} · 输出 ${tokens(l.output)}<br>缓存读 ${tokens(l.read)} · 缓存写 ${tokens(l.write)}</div></div>`).join('')
  const more = s.logs.length > FEW_LOGS ? `<button type="button" class="more" data-act="logs" aria-expanded="${allLogs}">${allLogs ? '收起' : `显示全部 ${s.logs.length} 条`}</button>` : ''
  return `<section><div class="sec-hd"><h2>最近请求</h2>${rows ? '<span class="note">点一条看 token</span>' : ''}</div>
    <div class="card logs">${rows ? rows + more : '<div class="empty">还没有记录。发一条消息，30 秒内会出现在这里</div>'}</div></section>`
}

function form(s: Snapshot, inPop: boolean): string {
  const n = editing ?? s.accounts[0]?.n ?? 1
  const known = s.accounts.find((a) => a.n === n)
  const options = Array.from({ length: s.maxAccount }, (_, i) => i + 1)
    .map((i) => `<option value="${i}" ${i === n ? 'selected' : ''}>账号 ${i}（端口 ${8316 + i}）${s.accounts.some((a) => a.n === i) ? '' : ' · 未添加'}</option>`).join('')
  return `<form class="cfg" autocomplete="off"><h2>${known ? '账号设置' : '添加账号'}</h2>
    <label>账号<select name="n">${options}</select></label>
    <label>显示名称<input name="label" maxlength="20" placeholder="账号 ${n}" value="${esc(known?.label ?? '')}"></label>
    <label>管理密钥<input name="key" type="password" placeholder="${known ? '已加密保存，留空则不修改' : 'MANAGEMENT_KEY'}"></label>
    <div class="ferr" role="alert" hidden></div>
    <div class="actions">${known ? '<button type="button" class="btn del" data-act="remove">移除</button>' : ''}${inPop ? '<button type="button" class="btn" data-act="cancel">取消</button>' : ''}<button type="submit" class="btn pri">保存</button></div></form>`
}

function body(s: Snapshot | null): string {
  const problem = failure || s?.switchError
  const alarm = (text: string) => `<div class="err" role="alert"><span>${esc(text)}</span><button type="button" class="btn alert" data-act="diagnose">诊断</button></div>`
  const banner = problem ? alarm(problem) : ''
  const page = (html: string) => `<div class="wrap">${html}</div>`
  const cols = (lead: string) => `<div class="cols"><div class="col">${lead}</div><div class="col">${usage(s!)}${logs(s!)}</div></div>`
  if (!s) return page(`${banner}<div class="loading">正在读取…</div>`)
  if (!s.accounts.length) return page(banner + form(s, false))
  const a = main(s)
  // Nobody is in use: choosing an account comes first.
  if (!a) return page(banner + cols(`${seats(s)}<div id="speed">${speedCard()}</div>`))
  const m = mood(a)
  const wf = win(a, 'Fable')
  const tip = s.suggestion
  return page(`${banner || (a.state === 'error' ? alarm(`${a.label}：${a.status}`) : '')}
    ${tip ? `<div class="tip" role="status"><span>${esc(tip.text)}</span><button type="button" class="btn pri" data-act="use" data-n="${tip.n}" title="下一条消息起改用 ${esc(tip.label)}，不用重启">切换</button></div>` : ''}
    ${cols(`<div class="now"><section class="card ${m.cls}"><div class="hero"><div class="cat-box"><div class="cat-aurora"></div>${MASCOT}</div>
        <div class="hero-info"><div class="hero-name" title="${esc(a.email)}"><h2 class="cut" style="font-size:inherit">${esc(a.label)}</h2>${tierPill(a)}</div>
        <div class="hero-msg"><span class="pill ${m.chip}">${esc(m.text)}</span><span>${esc(m.msg)}</span></div></div></div>
      <div class="gauges">${ring(win(a, '5h'), '5h 已用')}${ring(win(a, '7d'), '7d 已用')}</div>
      <div class="q-foot">${wf && wf.pct !== null ? `<div class="fable" title="${esc(wf.tooltip)}"><span>Fable 7d</span><div class="s-track week"><div class="s-fill ${wf.tone}" style="width:${wf.pct}%"></div></div><b>${wf.pct}%</b></div>` : ''}
        ${a.forecast ? `<div class="pace ${a.forecast.warn ? 'warn' : ''}" title="按最近一段时间的平均速度估算：5h 看最近 1 小时，7d 看最近 24 小时">${esc(a.forecast.text)}</div>` : ''}
        <div class="note ${a.quotaStale || a.quotaHoldUntil ? 'old' : ''}" id="qage">${esc(quotaAge(a))}</div></div></section>
      <div id="speed">${speedCard()}</div></div>${seats(s)}`)}`)
}

function paint(): void {
  const focused = (document.activeElement as HTMLElement | null)?.dataset
  const back = focused?.log ? `[data-log="${CSS.escape(focused.log)}"]` : focused?.act ? `[data-act="${focused.act}"]${focused.n ? `[data-n="${focused.n}"]` : ''}` : null
  $('hd')!.innerHTML = header(snap)
  const el = $('main')!
  // Keep the first-run form while someone types in it.
  if (snap && !snap.accounts.length && !failure && el.querySelector('form')) return
  const top = el.scrollTop
  el.innerHTML = body(snap)
  el.scrollTop = top
  if (back && !$('pop')!.contains(document.activeElement)) $('app')!.querySelector<HTMLElement>(back)?.focus({ preventScroll: true })
}

function togglePop(open: boolean): void {
  popOpen = open
  diag = null
  const pop = $('pop')!
  pop.hidden = !open
  pop.innerHTML = open && snap ? form(snap, true) : ''
  paint()
}

function showDiag(next: NonNullable<typeof diag>): void {
  popOpen = true
  diag = next
  const pop = $('pop')!
  pop.hidden = false
  pop.innerHTML = diagView()
  $('hd')!.innerHTML = header(snap)
}
async function diagnose(note = ''): Promise<void> {
  const mine: NonNullable<typeof diag> = { busy: '正在检查，线路慢时最多约 1 分钟…', checks: [], note }
  showDiag(mine)
  let next = mine
  try { next = { busy: '', checks: await orca.plugin.request('accounts.diagnose', undefined, { timeoutMs: SLOW_MS }), note } } catch { next = { busy: '', checks: [], note: '插件后台没有响应，请重启 Orca 再试' } }
  if (diag === mine) showDiag(next) // closed meanwhile: do not pop up again
}
async function repair(what: 'tunnel' | 'switch'): Promise<void> {
  const mine: NonNullable<typeof diag> = { busy: what === 'tunnel' ? '正在重连隧道，通常要 10 秒左右…' : '正在启动切换程序…', checks: [], note: '' }
  showDiag(mine)
  let error: string | null
  try { error = (await orca.plugin.request('accounts.repair', { what }, { timeoutMs: SLOW_MS })).error } catch { error = '插件后台没有响应，请重启 Orca 再试' }
  if (diag === mine) await diagnose(error ?? (what === 'tunnel' ? '隧道已重连' : '切换程序已启动'))
}

async function ask(op: () => Promise<Snapshot>): Promise<void> {
  try { snap = await op(); failure = '' } catch { failure = '插件后台没有响应，请稍后再试' }
  paint()
}

async function use(n: number): Promise<void> {
  try {
    const r = await orca.plugin.request('accounts.use', { n })
    snap = r.snapshot
    failure = r.error ?? ''
  } catch { failure = '插件后台没有响应，请稍后再试' }
  paint()
}

async function submit(f: HTMLFormElement): Promise<void> {
  const data = new FormData(f)
  const box = f.querySelector<HTMLElement>('.ferr')!
  const controls = f.querySelectorAll<HTMLInputElement>('input, button, select')
  controls.forEach((c) => (c.disabled = true))
  box.hidden = true
  let error: string | null = null
  try {
    const r = await orca.plugin.request('accounts.save', { n: Number(data.get('n')), label: String(data.get('label') ?? ''), key: String(data.get('key') ?? '') })
    error = r.error
  } catch { error = '保存失败，请再试一次' }
  controls.forEach((c) => (c.disabled = false))
  if (error) { box.textContent = error; box.hidden = false; return }
  editing = null
  f.remove()
  togglePop(false)
  await ask(() => orca.plugin.request('accounts.snapshot'))
}

function toggleLog(card: HTMLElement): void {
  const id = card.dataset.log!
  if (!openLogs.delete(id)) openLogs.add(id)
  card.classList.toggle('open', openLogs.has(id))
  card.setAttribute('aria-expanded', String(openLogs.has(id)))
}

function mount(): void {
  const style = document.createElement('style')
  style.textContent = PANEL_CSS
  document.head.appendChild(style)
  document.body.innerHTML = `<div id="app"><header class="hd" id="hd"></header><main id="main"></main><div class="pop" id="pop" hidden></div></div>`

  document.addEventListener('click', (e) => {
    const t = e.target as HTMLElement
    const b = t.closest<HTMLElement>('[data-act]')
    const n = Number(b?.dataset.n)
    switch (b?.dataset.act) {
      case 'refresh': void ask(() => orca.plugin.request('accounts.refresh', undefined, { timeoutMs: SLOW_MS })); return
      case 'config': editing = null; togglePop(!popOpen || !!diag); return
      case 'cancel': togglePop(false); return
      case 'logs': allLogs = !allLogs; paint(); return
      case 'diagnose': void diagnose(); return
      case 'repair':
        if (b.dataset.sure) void repair(b.dataset.what === 'switch' ? 'switch' : 'tunnel')
        else { b.dataset.sure = '1'; b.textContent = '会打断进行中的回复，再点确认' }
        return
      case 'use': void use(n); return
      case 'manage': void orca.shell?.openExternal(PANEL_URL + n); return
      case 'panel': void orca.shell?.openExternal(PANEL_URL); return
      case 'remove': {
        if (b.dataset.sure) {
          const target = Number(b.closest('form')!.querySelector('select')!.value)
          editing = null
          togglePop(false)
          void ask(() => orca.plugin.request('accounts.remove', { n: target }))
        } else { b.dataset.sure = '1'; b.textContent = '再点一次确认移除' }
        return
      }
    }
    const card = t.closest<HTMLElement>('[data-log]')
    if (card) toggleLog(card)
  })
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && popOpen) togglePop(false)
    const t = e.target as HTMLElement
    if ((e.key === 'Enter' || e.key === ' ') && t.dataset.log) { e.preventDefault(); toggleLog(t) }
  })
  const read = (e: Event) => {
    const el = $('wkread'), day = (e.target as HTMLElement).closest<HTMLElement>('[data-day]')?.dataset.day
    if (el && snap) el.textContent = day ? dayText(snap, Number(day)) : weekText(snap)
  }
  document.addEventListener('mouseover', read)
  document.addEventListener('focusin', read)
  document.addEventListener('change', (e) => {
    const sel = e.target as HTMLSelectElement
    const f = sel.closest('form')
    if (sel.name !== 'n' || !f || !snap) return
    editing = Number(sel.value)
    f.outerHTML = form(snap, popOpen)
  })
  document.addEventListener('submit', (e) => { e.preventDefault(); void submit(e.target as HTMLFormElement) })
  orca.plugin.on('accounts.changed', (next) => { snap = next; failure = ''; paint() })
  setInterval(() => { const el = $('when'); if (el && snap && !snap.refreshing) el.textContent = synced(snap); const q = $('qage'), a = main(snap); if (q && a) q.textContent = quotaAge(a) }, 15_000)
  paint()
  addLens(document.querySelector<HTMLElement>('.tools')!)
  void ask(() => orca.plugin.request('accounts.snapshot')).then(pollSpeed)
  setInterval(() => void pollSpeed(), SPEED_MS)
  document.addEventListener('visibilitychange', () => void pollSpeed())
}

mount()

import type { OrcaWorkerApi } from 'orca/worker'
import { spawn } from 'node:child_process'
import { readFile, rename, unlink, writeFile } from 'node:fs/promises'
import { join } from 'node:path'
import { addSample, forecast, forecastText, type ForecastKey, type Sample } from './forecast'
import { drainUsage, GatewayError, MAX_ACCOUNT, readAuth, readUpstream, transport, type AuthFile, type Ping } from './gateway'
import { limitsOf, sendUsage, withoutResets, type Limits } from './native-usage'
import type { AccountView, Check, Snapshot } from './protocol'
import { mergeReadings, parseSignals, parseUsage, suggest, tierOf, windowView, type Readings, type Tier, type Tone, type WindowKey } from './quota'
import type { Link, Report } from './speed'
import { addLogs, dayKey, emptyStats, toLog, week, type Log, type Stats } from './usage'

const TICK_MS = 30_000
const PROFILE_MS = 12 * 3600_000
const MIN_FORCED_MS = 20_000
const LINK_MS = 10_000

type Saved = { accounts: { n: number; label: string }[]; main: number | null }
type Live = {
  auth: AuthFile | null
  loaded: boolean
  error: string | null
  /** Set once the gateway refuses the key: five refusals get this address banned, so never resend it. */
  keyRefused: boolean
  upstream: Readings
  quotaNote: string | null
  quotaAt: number
  quotaRestUntil: number
  tier: Tier | null
  tierAt: number
}

const fresh = (): Live => ({
  auth: null, loaded: false, error: null, keyRefused: false, upstream: {}, quotaNote: null,
  quotaAt: 0, quotaRestUntil: 0, tier: null, tierAt: 0
})

/** One-time hand-over of keys from a setup script; removed as soon as it is read. */
export const importFile = { path: process.env.LOCALAPPDATA ? join(process.env.LOCALAPPDATA, 'claude-vps', 'plugin-import.json') : '' }

/** The local switcher (switch.mjs) reads the selected account from this file on every request. */
export const switcher = {
  path: process.env.LOCALAPPDATA ? join(process.env.LOCALAPPDATA, 'claude-vps', 'active-account') : '',
  alive: async (): Promise<boolean> => {
    try {
      const r = await fetch('http://127.0.0.1:8316/healthz', { signal: AbortSignal.timeout(3000) })
      return ((await r.json()) as { switcher?: boolean }).switcher === true
    } catch { return false }
  },
  /** Null when the switcher is not answering or is too old to measure. */
  speed: async (): Promise<Report | null> => {
    try {
      const r = (await (await fetch('http://127.0.0.1:8316/speed', { signal: AbortSignal.timeout(3000) })).json()) as Report & { meter?: number }
      return r.meter === 1 && Array.isArray(r.active) ? { active: r.active, last: r.last ?? null } : null
    } catch { return null }
  }
}

/** Runs repair.ps1, which reconnects the tunnel or restarts the switcher. Replaced in tests. */
export const repairer = {
  waitMs: 40_000,
  run: (what: 'tunnel' | 'switch'): Promise<boolean> => new Promise((resolve) => {
    const base = process.env.LOCALAPPDATA
    if (!base) return resolve(false)
    const child = spawn(join(process.env.SystemRoot ?? 'C:\\Windows', 'System32', 'WindowsPowerShell', 'v1.0', 'powershell.exe'),
      ['-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', join(base, 'claude-vps', 'repair.ps1'), what], { windowsHide: true, stdio: 'ignore' })
    const timer = setTimeout(() => { child.kill(); resolve(false) }, 30_000)
    child.on('error', () => { clearTimeout(timer); resolve(false) })
    child.on('exit', (code) => { clearTimeout(timer); resolve(code === 0) })
  })
}

/** An answer slower than this means the line is struggling; normal is well under a second. Changed in tests. */
export const line = { slowMs: 3000 }

/** Replaced in tests. */
export const nativeUsage = { send: sendUsage }

const validN = (n: unknown): n is number => typeof n === 'number' && Number.isInteger(n) && n >= 1 && n <= MAX_ACCOUNT
const secretOf = (n: number) => `management-key-${n}`

let timer: ReturnType<typeof setInterval> | undefined

export default function activate(orca: OrcaWorkerApi): void {
  let saved: Saved = { accounts: [], main: null }
  let stats: Stats = emptyStats(Date.now())
  let alerts: Record<string, boolean> = {}
  let samples: Record<string, Sample[]> = {}
  let diagnosing: Promise<Check[]> | null = null
  let repairing = false
  let link: Link = null
  let linkOf = 0
  let linkAt = 0
  let linking = false
  let updatedAt: number | null = null
  let running: Promise<void> | null = null
  let statsDirty = false
  let switchError: string | null = null
  /** Account in the switcher's file: null when it names none, undefined when there is no such file to read. */
  let selected: number | null | undefined
  let picks = 0
  let quotaMs = 5 * 60_000
  let nativeNote: string | null | undefined
  let nativeLast: { n: number; limits: Limits } | undefined
  let nativeQueue: Promise<void> = Promise.resolve()
  const live = new Map<number, Live>()

  const liveOf = (n: number): Live => {
    let l = live.get(n)
    if (!l) live.set(n, (l = fresh()))
    return l
  }

  const ready = (async () => {
    const s = (await orca.storage.get('accounts')) as Saved | null
    if (s && Array.isArray(s.accounts)) {
      saved = { accounts: s.accounts.filter((a) => validN(a?.n)), main: validN(s.main) ? s.main : null }
    }
    const st = (await orca.storage.get('stats')) as Stats | null
    if (st?.total && st.days && Array.isArray(st.logs)) stats = st
    alerts = ((await orca.storage.get('alerts')) as Record<string, boolean> | null) ?? {}
    samples = ((await orca.storage.get('samples')) as Record<string, Sample[]> | null) ?? {}
    await readSelected()
  })()

  /** The switcher's file decides which account is in use; follow it even when something else changed it. */
  async function readSelected(): Promise<void> {
    if (!switcher.path) return
    const before = picks
    let raw = ''
    try { raw = await readFile(switcher.path, 'utf8') } catch (e) {
      if ((e as { code?: string })?.code !== 'ENOENT') return // busy for a moment: keep what we know
    }
    if (before !== picks) return // someone switched while the file was being read
    const n = Number(raw)
    selected = validN(n) ? n : null
  }

  async function readActive(): Promise<void> {
    if (!switcher.path) return
    await readSelected()
    if (selected && selected !== saved.main && saved.accounts.some((a) => a.n === selected)) { saved = { ...saved, main: selected }; await store() }
    switchError = (await switcher.alive()) ? null : '切换程序没有运行，默认的 Claude 暂时用不了。可以先用 claude-vps1 / claude-vps2'
  }

  async function use(n: number): Promise<string | null> {
    const a = saved.accounts.find((x) => x.n === n)
    if (!a) return '没有这个账号'
    if (view(a, Date.now()).state === 'none') return `${a.label || `账号 ${n}`} 还没授权，先点「去授权」`
    try {
      const tmp = `${switcher.path}.tmp`
      await writeFile(tmp, String(n), 'utf8')
      await rename(tmp, switcher.path)
    } catch { return '没能切换账号，请再试一次' }
    picks++
    selected = n
    saved = { ...saved, main: n }
    await store()
    return null
  }

  /** Null when requests go to an account that is not listed: never show another one as in use. */
  const mainN = () => selected !== undefined ? (saved.accounts.some((a) => a.n === selected) ? selected : null) : (saved.accounts.some((a) => a.n === saved.main) ? saved.main : saved.accounts[0]?.n ?? null)

  function selectionNote(): string | null {
    if (selected === undefined || !saved.accounts.length || mainN() !== null) return null
    return selected === null
      ? '还没有选好账号，Claude 暂时用不了。请在下面点「使用这个账号」'
      : `请求还在走账号 ${selected}，但它不在列表里。请在下面选一个账号，或在设置里重新添加它`
  }

  function view(a: { n: number; label: string }, now: number): AccountView {
    const l = liveOf(a.n)
    const signals = parseSignals(l.auth?.quota)
    const r = mergeReadings(l.upstream, signals)
    const quotaAt = l.auth ? Math.max(0, ...[l.upstream, signals].flatMap((x) => [x['5h']?.at ?? 0, x['7d']?.at ?? 0])) || null : null
    const windows = [windowView('5h', r['5h'], now), windowView('7d', r['7d'], now)]
    if (r.Fable) windows.push(windowView('Fable', r.Fable, now))
    const pace = (k: ForecastKey) => forecast(samples[`${a.n}:${k}`] ?? [], k, now)
    let state: AccountView['state'] = 'ok'
    let status = '运行正常'
    let tone: Tone = 'success'
    const bad = (s: AccountView['state'], text: string, t: Tone) => { state = s; status = text; tone = t }
    if (l.keyRefused) bad('error', '管理密钥被拒绝，请在设置里重填', 'danger')
    else if (l.error) bad('error', l.error, 'danger')
    else if (!l.loaded) bad('loading', '正在读取…', 'neutral')
    else if (!l.auth) bad('none', '还没授权 Claude', 'neutral')
    else if (l.auth.disabled) bad('error', '账号已停用', 'danger')
    else if (windows.some((w) => w.key !== 'Fable' && w.pct !== null && w.pct >= 100)) bad('limited', '额度用完，冷却中', 'danger')
    else if (l.auth.unavailable) bad('error', '网关暂时停用了这个账号', 'danger')
    else if (l.quotaNote) bad('error', l.quotaNote, 'warning')
    return {
      n: a.n, label: a.label || `账号 ${a.n}`, email: l.auth?.email ?? '', tier: l.auth ? l.tier : null,
      state, status, tone, main: a.n === mainN(), windows: l.auth ? windows : [],
      quotaAt, quotaStale: quotaAt !== null && now - quotaAt > 2 * quotaMs + 60_000,
      quotaHoldUntil: l.auth && !l.quotaNote && l.quotaRestUntil > now ? l.quotaRestUntil : null,
      forecast: l.auth && state === 'ok' ? forecastText({ '5h': pace('5h'), '7d': pace('7d') }, now) : null
    }
  }

  function snapshot(): Snapshot {
    const now = Date.now()
    const accounts = saved.accounts.map((a) => view(a, now))
    return {
      accounts,
      updatedAt,
      refreshing: running !== null,
      today: stats.days[dayKey(now)] ?? { tokens: 0, cost: 0, requests: 0, unpriced: 0 },
      total: { tokens: stats.total.tokens, since: stats.since },
      logs: stats.logs.slice(0, 30),
      week: week(stats, now),
      maxAccount: MAX_ACCOUNT,
      switchError: switchError ?? selectionNote(),
      suggestion: suggest(accounts)
    }
  }

  async function paintStatusBar(): Promise<void> {
    const all = saved.accounts.map((a) => view(a, Date.now()))
    const cur = all.find((a) => a.main)
    const lost = !cur && all.length > 0
    const get = (k: WindowKey) => cur?.windows.find((w) => w.key === k)
    const w5 = get('5h'), w7 = get('7d'), wf = get('Fable')
    const tooltip = cur
      ? [`${cur.label}${cur.tier ? ` · ${cur.tier.label}` : ''} · ${cur.status}`, w5?.tooltip, w7?.tooltip, cur.forecast?.text, suggest(all)?.text, '点击打开面板并刷新'].filter(Boolean).join('\n').slice(0, 256)
      : lost ? selectionNote() ?? '点击打开面板' : '点击打开 Claude 账号总览并添加账号'
    const failing = lost || cur?.state === 'error'
    // The account name leads the group, so it is not mistaken for another quota plugin's items.
    const named = !!w5 && w5.pct !== null
    const items = [
      { id: 'w5h', text: named ? `${cur!.label} 5h ${w5!.pct}%${w5!.resetShort ? ` · ${w5!.resetShort}` : ''}` : '', tone: w5?.tone ?? 'neutral', icon: 'cloud' as const },
      { id: 'w7d', text: w7 && w7.pct !== null ? `7d ${w7.pct}%` : '', tone: w7 && w7.tone !== 'success' ? w7.tone : 'neutral' },
      { id: 'fable', text: wf && wf.pct !== null ? `Fable ${wf.pct}%` : '', tone: wf?.tone ?? 'neutral' },
      {
        id: 'who',
        text: (!cur ? (lost ? 'Claude 未选账号' : 'Claude 账号未设置') : named && !failing ? cur.tier?.label ?? '' : `${cur.label}${cur.tier ? ` · ${cur.tier.label}` : cur.state === 'none' ? ' · 未授权' : ''}`).slice(0, 64),
        tone: failing ? 'warning' : 'neutral',
        icon: failing ? ('warning' as const) : named ? ('star' as const) : ('cloud' as const)
      }
    ] as const
    await Promise.all(items.map((i) =>
      orca.host.call('statusBar.update', { ...i, tooltip, visible: i.text !== '' }).catch(() => orca.log(`状态栏 ${i.id} 更新失败`))
    ))
  }

  async function paintNative(): Promise<void> {
    const a = saved.accounts.find((x) => x.n === mainN())
    if (!a || !['ok', 'limited'].includes(view(a, Date.now()).state)) return
    const l = liveOf(a.n)
    const limits = limitsOf(mergeReadings(l.upstream, parseSignals(l.auth?.quota)), Date.now())
    if (!limits) return
    // Orca drops a reading that resets earlier than the one it holds, so clear those times before showing another account.
    const cleared = nativeLast && nativeLast.n !== a.n ? await nativeUsage.send(withoutResets(nativeLast.limits)) : null
    const note = cleared ?? await nativeUsage.send(limits)
    if (!note) nativeLast = { n: a.n, limits }
    if (note !== nativeNote) orca.log(note ? `左下角用量没有同步：${note}` : '左下角用量已同步')
    nativeNote = note
  }

  function publish(): void {
    orca.panels.post('accounts.changed', snapshot())
    void paintStatusBar()
    nativeQueue = nativeQueue.then(paintNative).catch(() => {}) // one at a time, so an older account cannot land last
  }

  async function notify(): Promise<void> {
    if ((await orca.settings.get()).notify === false) return
    let changed = false
    const all = saved.accounts.map((a) => view(a, Date.now()))
    const tip = suggest(all)
    for (const v of all) {
      for (const w of v.windows) {
        if (w.pct === null) continue
        const k = `${v.n}:${w.key}`
        const high = w.pct >= 80 && !alerts[k]
        if (!high && !(w.pct < 50 && alerts[k])) continue
        alerts[k] = high
        changed = true
        await orca.host.call('notifications.show', high
          ? { title: `${v.label} ${w.key} 已用 ${w.pct}%`, body: v.main && tip ? `${w.resetLong}。${tip.text}，可在面板里切换` : w.resetLong }
          : { title: `${v.label} ${w.key} 已回落到 ${w.pct}%`, body: '额度已恢复' }
        ).catch(() => orca.log('通知发送失败'))
      }
    }
    if (changed) await orca.storage.set('alerts', alerts)
  }

  async function keepSamples(): Promise<void> {
    let changed = false
    for (const { n } of saved.accounts) {
      const l = liveOf(n), signals = parseSignals(l.auth?.quota), r = mergeReadings(l.upstream, signals)
      for (const k of ['5h', '7d'] as const) {
        const x = r[k], id = `${n}:${k}`, old = samples[id] ?? []
        if (!x?.resetAt) continue
        const next = addSample(old, { at: Math.max(l.upstream[k]?.at ?? 0, signals[k]?.at ?? 0), pct: x.pct, resetAt: x.resetAt }, k)
        if (next !== old) { samples[id] = next; changed = true }
      }
    }
    if (changed) await orca.storage.set('samples', samples)
  }

  async function checkAccount(a: { n: number; label: string }): Promise<Check> {
    const l = liveOf(a.n), name = a.label || `账号 ${a.n}`
    const bad = (text: string, fix?: Check['fix']): Check => ({ name, state: 'bad', text, fix, n: a.n })
    if (l.keyRefused) return bad('管理密钥被拒绝，请在设置里重填') // never resend it
    const key = await orca.secrets.get(secretOf(a.n))
    if (!key) return bad('还没填管理密钥，请在设置里填写')
    const slow = (text: string): Check => ({ name, state: 'slow', text, n: a.n })
    let auth: AuthFile | null
    try { auth = await readAuth(a.n, key) } catch (e) {
      if (e instanceof GatewayError && e.kind === 'key') { l.keyRefused = true; return bad('管理密钥被拒绝，请在设置里重填') }
      if (e instanceof GatewayError && e.kind === 'offline') return slow('线路很慢，没等到网关回应，请稍后再试')
      return bad('网关没有正常回应，请在 VPS 上运行 cliproxy-ctl status 查看')
    }
    if (!auth?.auth_index) return bad('还没授权 Claude', 'login')
    if (auth.disabled) return bad('账号在网关里被停用了')
    const from = Date.now()
    try {
      const { status } = await readUpstream(a.n, key, auth.auth_index, 'profile', 20_000)
      if (status === 401 || status === 403) return bad('登录已失效，请重新授权', 'login')
      if (status === 200 || status === 429) return { name, state: 'ok', text: `网关、代理和登录都正常（${((Date.now() - from) / 1000).toFixed(1)} 秒）`, n: a.n }
      return bad(`Anthropic 返回 ${status || '异常'}，请过几分钟再试`)
    } catch (e) {
      if (e instanceof GatewayError && e.kind === 'offline') return slow('20 秒内没等到 Anthropic 回应，可能是线路慢或这个账号的代理慢，请稍后再试')
      return bad('网关正常，但连不上 Anthropic，多半是这个账号的代理断了')
    }
  }

  /** One missed answer is common on a slow line, so ask again before calling it broken. */
  async function probe(n: number): Promise<{ ping: Ping; slow: boolean }> {
    const from = Date.now()
    let ping = await transport.ping(n)
    if (ping === 'silent') ping = await transport.ping(n)
    return { ping, slow: Date.now() - from >= line.slowMs }
  }

  async function runDiagnosis(): Promise<Check[]> {
    await ready
    await readActive()
    const list = saved.accounts
    const probes = await Promise.all((list.length ? list.map((a) => a.n) : [1]).map(probe))
    const checks: Check[] = [switchError
      ? { name: '切换程序', state: 'bad', text: '没有运行，默认的 Claude 用不了', fix: 'switch' }
      : { name: '切换程序', state: 'ok', text: '正常' }]
    const lost = selectionNote()
    if (lost) checks.push({ name: '当前账号', state: 'bad', text: lost })
    const reached = probes.filter((p) => p.ping === 'ok' || p.ping === 'closed')
    const up = reached.length > 0
    checks.push(up ? reached.every((p) => p.slow) || probes.some((p) => p.ping === 'silent') ? { name: 'SSH 隧道', state: 'slow', text: '已连接，但线路很慢，请稍后再试，不用重连' } : { name: 'SSH 隧道', state: 'ok', text: '已连接' }
      : probes.every((p) => p.ping === 'refused') ? { name: 'SSH 隧道', state: 'bad', text: '没有连上 VPS', fix: 'tunnel' }
      : { name: 'SSH 隧道', state: 'bad', text: '试了两次都没有回应。先等十几秒再检查，还是不行再重连（会打断正在进行的回复）', fix: 'tunnel' })
    return [...checks, ...await Promise.all(list.map((a, i): Promise<Check> | Check => {
      const { ping } = probes[i]
      if (ping === 'ok') return checkAccount(a)
      const name = a.label || `账号 ${a.n}`
      if (up && ping === 'silent') return { name, state: 'slow', text: '线路很慢，没等到网关回应，请稍后再试', n: a.n }
      return up ? { name, state: 'bad', text: '网关没有运行，请在 VPS 上运行 cliproxy-ctl status 查看', n: a.n } : { name, state: 'skip', text: '隧道恢复后才能检查', n: a.n }
    }))]
  }
  const diagnose = () => (diagnosing ??= runDiagnosis().finally(() => { diagnosing = null }))

  async function repair(what: unknown): Promise<string | null> {
    if (what !== 'tunnel' && what !== 'switch') return '不支持这个操作'
    if (repairing) return '正在处理，请稍等'
    repairing = true
    try {
      if (!(await repairer.run(what))) return '没能执行重连脚本 repair.ps1'
      const n = mainN() ?? saved.accounts[0]?.n ?? 1
      for (const end = Date.now() + repairer.waitMs; ;) {
        if (what === 'switch' ? await switcher.alive() : (await transport.ping(n)) === 'ok') { void refresh(true); return null }
        if (Date.now() >= end) return what === 'switch' ? '切换程序没能启动，请看 switch.log' : '隧道没能连上，请检查网络，再看 tunnel.log'
        await new Promise<void>((r) => { setTimeout(r, 1000) })
      }
    } finally { repairing = false }
  }

  /** Times one round trip to the gateway. Only runs while a panel asks for the speed. */
  function checkLink(): void {
    const n = mainN() ?? saved.accounts[0]?.n
    if (!n || linking || (n === linkOf && Date.now() - linkAt < LINK_MS)) return
    if (n !== linkOf) link = null
    linking = true
    linkOf = n
    const from = Date.now()
    transport.ping(n)
      .then((p) => { link = { state: p === 'ok' ? 'ok' : p === 'silent' ? 'silent' : 'down', ms: Date.now() - from } })
      .catch(() => { link = { state: 'down', ms: 0 } })
      .finally(() => { linking = false; linkAt = Date.now() })
  }

  async function refreshAccount(n: number, forced: boolean, quotaMs: number): Promise<void> {
    const l = liveOf(n)
    if (l.keyRefused) return
    const key = await orca.secrets.get(secretOf(n))
    if (!key) { l.error = '还没填管理密钥'; return }
    try {
      const auth = await readAuth(n, key)
      if (auth?.auth_index !== l.auth?.auth_index) Object.assign(l, { upstream: {}, quotaNote: null, quotaAt: 0, quotaRestUntil: 0, tier: null, tierAt: 0 })
      Object.assign(l, { auth, loaded: true, error: null })
      await drainUsage(n, key, (records) => {
        const logs = records.map((r) => toLog(r, n, Date.now())).filter((x): x is Log => x !== null)
        if (logs.length) { stats = addLogs(stats, logs); statsDirty = true }
      })
      const now = Date.now()
      if (!auth?.auth_index || auth.disabled || now < l.quotaRestUntil) return
      if (now - l.quotaAt >= (forced ? MIN_FORCED_MS : quotaMs)) {
        l.quotaAt = now
        const r = await readUpstream(n, key, auth.auth_index, 'usage')
        if (r.status === 200) { l.upstream = parseUsage(r.body, Date.now()); l.quotaNote = null }
        else if (r.status === 429) l.quotaRestUntil = now + 15 * 60_000 // asked too often: keep the last reading
        else if (r.status === 401 || r.status === 403) { l.quotaRestUntil = now + 30 * 60_000; l.quotaNote = '授权可能已失效，请重新授权' }
        else orca.log(`账号 ${n} 额度查询返回 ${r.status}`)
      }
      if (now - l.tierAt >= PROFILE_MS) {
        l.tierAt = now
        const r = await readUpstream(n, key, auth.auth_index, 'profile')
        const tier = r.status === 200 ? tierOf(r.body) : null
        if (tier) l.tier = tier
        else l.tierAt = now - PROFILE_MS + 30 * 60_000
      }
    } catch (e) {
      const g = e instanceof GatewayError ? e : null
      if (g?.kind === 'key') l.keyRefused = true
      l.error = g?.message ?? '读取失败'
      orca.log(`账号 ${n}：${l.error}`)
    }
  }

  function refresh(forced = false): Promise<void> {
    if (running) return running
    running = (async () => {
      await ready
      await takeImport()
      await readActive()
      quotaMs = Math.max(3, Number((await orca.settings.get()).quotaMinutes) || 5) * 60_000
      await Promise.all(saved.accounts.map((a) => refreshAccount(a.n, forced, quotaMs)))
      await keepSamples()
      if (statsDirty) { await orca.storage.set('stats', stats); statsDirty = false }
      if (saved.accounts.some((a) => !liveOf(a.n).error)) updatedAt = Date.now()
      await notify()
    })()
      .catch((e) => orca.log(`刷新失败：${e instanceof Error ? e.name : '未知错误'}`))
      .finally(() => { running = null; publish() })
    if (forced) orca.panels.post('accounts.changed', snapshot())
    return running
  }

  const store = () => orca.storage.set('accounts', saved)

  async function save(input: { n: number; label?: string; key?: string }): Promise<{ error: string | null }> {
    await ready
    const { n } = input
    if (!validN(n)) return { error: `账号编号要在 1 到 ${MAX_ACCOUNT} 之间` }
    const key = (input.key ?? '').trim()
    const known = saved.accounts.find((a) => a.n === n)
    if (!key && !known) return { error: '请填写管理密钥' }
    if (key) {
      if (!/^[\x21-\x7e]{12,256}$/.test(key)) return { error: '管理密钥格式不对' }
      try { await readAuth(n, key) } catch (e) {
        if (!(e instanceof GatewayError) || e.kind === 'key') return { error: '网关不接受这把管理密钥，没有保存' }
      }
      await orca.secrets.set(secretOf(n), key)
      live.set(n, fresh())
    }
    const label = (input.label ?? known?.label ?? '').trim().slice(0, 20)
    saved = { ...saved, accounts: [...saved.accounts.filter((a) => a.n !== n), { n, label }].sort((a, b) => a.n - b.n) }
    await store()
    return { error: null }
  }

  async function takeImport(): Promise<void> {
    if (!importFile.path) return
    let raw: string
    try { raw = await readFile(importFile.path, 'utf8') } catch { return }
    await unlink(importFile.path).catch(() => orca.log('导入文件没能删除'))
    try {
      const data = JSON.parse(raw.replace(/^\uFEFF/, '')) as { main?: number; accounts?: { n: number; label?: string; key?: string }[] }
      for (const a of data.accounts ?? []) {
        const r = await save(a)
        orca.log(`导入账号 ${a.n}：${r.error ?? '成功'}`)
      }
      if (validN(data.main)) { saved = { ...saved, main: data.main }; await store() }
    } catch { orca.log('导入文件格式不对') }
  }

  orca.panels.handle('accounts.snapshot', async () => { await ready; return snapshot() })
  orca.panels.handle('accounts.speed', async () => { await ready; checkLink(); return { report: await switcher.speed(), link } })
  orca.panels.handle('accounts.refresh', async () => { await refresh(true); return snapshot() })
  orca.panels.handle('accounts.use', async ({ n }) => {
    await ready
    const error = await use(n)
    publish()
    return { error, snapshot: snapshot() }
  })
  orca.panels.handle('accounts.diagnose', () => diagnose())
  orca.panels.handle('accounts.repair', async (input) => {
    const error = await repair(input?.what)
    orca.log(`手动重连：${error ?? '成功'}`)
    return { error }
  })
  orca.panels.handle('accounts.save', async (input) => {
    const r = await save(input)
    if (!r.error) { await running; void refresh(true) }
    return r
  })
  orca.panels.handle('accounts.remove', async ({ n }) => {
    await ready
    if (validN(n)) {
      await running
      await orca.secrets.delete(secretOf(n))
      saved = { ...saved, accounts: saved.accounts.filter((a) => a.n !== n) }
      live.delete(n)
      for (const k of ['5h', '7d']) delete samples[`${n}:${k}`]
      await orca.storage.set('samples', samples)
      await store()
      publish()
    }
    return snapshot()
  })
  orca.commands.register('accounts.refresh', async () => { openPanel(orca); await refresh(true) })

  void refresh()
  timer = setInterval(() => void refresh(), TICK_MS)
}

function openPanel(orca: OrcaWorkerApi): void {
  const cli = process.env.ORCA_CLI_COMMAND || (process.env.LOCALAPPDATA ? join(process.env.LOCALAPPDATA, 'Programs', 'orca', 'resources', 'bin', 'orca.exe') : '')
  if (!cli) return
  const child = spawn(cli, ['plugin', 'open', 'local.claude-vps-accounts', '--panel', 'accounts', '--json'], { windowsHide: true, stdio: 'ignore' })
  child.on('error', () => orca.log('没能自动打开面板，请在右侧栏点图标打开'))
}

export function deactivate(): void {
  if (timer) clearInterval(timer)
  timer = undefined
}

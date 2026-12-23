/** What the switcher's /speed reports. Times are "how long ago" in ms; see meter.mjs. */
export type Task = {
  account: number; model: string; phase: 'wait' | 'think' | 'write' | 'tool'; blind: boolean; ms: number
  streamMs: number | null; quietMs: number | null; silentMs: number | null; rate: number
}
export type Report = { active: Task[]; last: { rate: number; agoMs: number } | null }
/** `ms` is one round trip to the gateway on the server; null while the first one is still out. */
export type Link = { state: 'ok' | 'down' | 'silent'; ms: number } | null
export type Level = 'idle' | 'ok' | 'wait' | 'slow' | 'stuck' | 'off'
export type SpeedView = { level: Level; rate: number | null; label: string; text: string; link: string; linkBad: boolean; detail: string }

/** Normal is a first answer in 2-7 s, then something new every 1-2 s, thinking included. */
export const LIMITS = { firstSlow: 30_000, firstStuck: 90_000, quietSlow: 12_000, silentStuck: 45_000, quietStuck: 180_000, toolSlow: 90_000, toolStuck: 240_000, warmUp: 8_000, slowRate: 15, linkSlow: 1500 }

const LABEL: Record<Level, string> = { idle: '空闲', ok: '流畅', wait: '等待回应', slow: '偏慢', stuck: '可能卡住', off: '读不到' }
const WORST: Level[] = ['stuck', 'slow', 'ok', 'wait']
const sec = (ms: number) => (ms < 60_000 ? `${Math.round(ms / 1000)} 秒` : `${Math.floor(ms / 60_000)} 分 ${Math.round((ms % 60_000) / 1000)} 秒`)

export function judge(t: Task): { level: Level; why: string } {
  if (t.streamMs === null && !t.blind) {
    const why = `等了 ${sec(t.ms)}还没开始回复`
    return { level: t.ms >= LIMITS.firstStuck ? 'stuck' : t.ms >= LIMITS.firstSlow ? 'slow' : 'wait', why }
  }
  const silent = t.silentMs ?? 0, quiet = t.blind ? silent : t.quietMs ?? 0
  // A file or command being written sends nothing at all until it is complete (28 s for 3000 tokens), so allow far more.
  if (t.phase === 'tool') {
    if (quiet >= LIMITS.toolSlow) return { level: quiet >= LIMITS.toolStuck ? 'stuck' : 'slow', why: `写文件或命令已经 ${sec(quiet)}没有动静` }
    return { level: 'ok', why: '正在写文件或命令，写完才有速度' }
  }
  // Keep-alive pings still arrive while a long file is being prepared, so no text alone is not yet a hang.
  if (silent >= LIMITS.silentStuck) return { level: 'stuck', why: `${sec(silent)}没有收到任何数据` }
  if (quiet >= LIMITS.quietStuck) return { level: 'stuck', why: `${sec(quiet)}没有新内容` }
  if (quiet >= LIMITS.quietSlow) return { level: 'slow', why: `${sec(quiet)}没有新内容` }
  if (!t.blind && t.streamMs! >= LIMITS.warmUp && t.rate < LIMITS.slowRate) return { level: 'slow', why: `每秒只有 ${t.rate} token` }
  return { level: 'ok', why: t.phase === 'think' ? '正在思考' : '正在输出' }
}

export function speedView(r: Report | null, link: Link, nameOf: (model: string) => string): SpeedView {
  const linkBad = !!link && (link.state !== 'ok' || link.ms >= LIMITS.linkSlow)
  const linkText = !link ? '服务器检测中' : link.state === 'ok' ? `服务器延迟 ${link.ms < 1000 ? `${Math.round(link.ms)} 毫秒` : `${(link.ms / 1000).toFixed(1)} 秒`}` : link.state === 'down' ? '服务器连不上' : '服务器没有回应'
  const base = { link: linkText, linkBad }
  if (!r) return { ...base, level: 'off', rate: null, label: LABEL.off, text: '切换程序没有运行，或者需要重启才能测速', detail: '' }
  if (!r.active.length) {
    return { ...base, level: 'idle', rate: null, label: LABEL.idle, text: r.last ? `没有正在生成的回复 · 上一次 ${r.last.rate} token/秒` : '没有正在生成的回复', detail: '' }
  }
  const seen = r.active.map((t) => ({ t, ...judge(t) }))
  // One stuck task must not hide behind a fast one.
  const level = WORST.find((l) => seen.some((x) => x.level === l))!
  const bad = seen.filter((x) => x.level === level), n = seen.length
  const longest = bad.reduce((a, b) => (b.t.ms > a.t.ms ? b : a))
  const streaming = seen.filter((x) => x.t.streamMs !== null && !(x.t.phase === 'tool' && x.t.rate === 0))
  const text = level === 'ok' ? (streaming.length ? `${n} 个任务在回复` : longest.why) : n === 1 ? longest.why : `${n} 个任务，其中 ${bad.length} 个${level === 'wait' ? '在等待' : LABEL[level]}：${longest.why}`
  return {
    ...base, level, label: LABEL[level], text,
    rate: streaming.length ? streaming.reduce((a, x) => a + x.t.rate, 0) : null,
    detail: seen.map((x) => `${x.t.model ? nameOf(x.t.model) : '账号 ' + x.t.account}：${LABEL[x.level]}，${x.why}${x.t.streamMs !== null ? `，${x.t.rate} token/秒` : ''}，已用 ${sec(x.t.ms)}`).join('\n')
  }
}

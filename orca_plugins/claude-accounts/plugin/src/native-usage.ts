import { readFile } from 'node:fs/promises'
import { join } from 'node:path'
import type { Readings } from './quota'

// Feeds Orca's own Claude usage item (bottom left) through the local endpoint its Claude status line uses.
// Orca keys that item by config folder, so only the folder connected to the switcher is ever reported.
const FOLDER = '.claude-vps2'

type Window = { used_percentage: number; resets_at: string | null }
export type Limits = { five_hour: Window; seven_day: Window }

/** Both windows or nothing: Orca fills a missing one from the previous reading, which may be another account's. */
export function limitsOf(r: Readings, now: number): Limits | null {
  const one = (w: Readings['5h']): Window | null => {
    if (!w || !Number.isFinite(w.pct) || w.pct < 0 || w.pct > 100) return null
    if (!w.resetAt) return w.pct === 0 ? { used_percentage: 0, resets_at: null } : null
    return w.resetAt > now ? { used_percentage: w.pct, resets_at: new Date(w.resetAt).toISOString() } : null
  }
  const five_hour = one(r['5h']), seven_day = one(r['7d'])
  return five_hour && seven_day ? { five_hour, seven_day } : null
}

/** The same numbers with no reset time; Orca accepts any reading after one of these. */
export function withoutResets(l: Limits): Limits {
  return { five_hour: { ...l.five_hour, resets_at: null }, seven_day: { ...l.seven_day, resets_at: null } }
}

export function parseEndpoint(raw: string): { port: number; token: string } | null {
  const get = (k: string) => new RegExp(`^\\s*(?:set\\s+)?"?${k}=([^"\\r\\n]*)"?\\s*$`, 'im').exec(raw)?.[1].trim() ?? ''
  const port = Number(get('ORCA_AGENT_HOOK_PORT')), token = get('ORCA_AGENT_HOOK_TOKEN')
  const ok = get('ORCA_AGENT_HOOK_ENV') === 'production' && get('ORCA_AGENT_HOOK_VERSION') === '1' &&
    Number.isInteger(port) && port > 1023 && port < 65536 && /^[\w.-]{16,128}$/.test(token)
  return ok ? { port, token } : null
}

/** Resolves to null when Orca took the reading, otherwise to a reason that is safe to log. */
export async function sendUsage(limits: Limits): Promise<string | null> {
  // Orca may leave the variable out of a plugin's environment; it ignores readings for a folder it does not use.
  const dir = (process.env.CLAUDE_CONFIG_DIR || join(process.env.USERPROFILE ?? '', FOLDER)).replace(/[\\/]+$/, '')
  if (!dir.toLowerCase().endsWith(FOLDER)) return `默认的 Claude 用的是 ${dir.split(/[\\/]/).pop()}，没有接到切换程序`
  try {
    const at = parseEndpoint(await readFile(join(process.env.APPDATA ?? '', 'orca', 'agent-hooks', 'endpoint.cmd'), 'utf8'))
    if (!at) return 'Orca 状态接口的格式变了'
    const r = await fetch(`http://127.0.0.1:${at.port}/statusline/claude`, {
      method: 'POST', redirect: 'error', signal: AbortSignal.timeout(3000), headers: { 'X-Orca-Agent-Hook-Token': at.token },
      body: new URLSearchParams({ configDir: dir, env: 'production', version: '1', payload: JSON.stringify({ session_id: 'claude-vps-accounts', rate_limits: limits }) })
    })
    return r.status === 204 ? null : `Orca 返回 ${r.status}`
  } catch { return '连不上 Orca 的状态接口' }
}

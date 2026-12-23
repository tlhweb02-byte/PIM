import { request } from 'node:http'

export const MAX_ACCOUNT = 3 // the SSH tunnel forwards 8317-8319
export const portOf = (n: number) => 8316 + n

export type Reply = { status: number; body: unknown }
export type Call = { port: number; method: 'GET' | 'POST'; path: string; key: string; body?: string; timeoutMs: number }

function send(c: Call): Promise<Reply> {
  return new Promise((resolve, reject) => {
    const headers: Record<string, string> = { Authorization: `Bearer ${c.key}`, 'Content-Type': 'application/json' }
    // node:http uses no system proxy and follows no redirect, so the key only reaches this port.
    const req = request(`http://127.0.0.1:${c.port}/v0/management/${c.path}`, { method: c.method, headers, agent: false }, (res) => {
      let raw = ''
      res.setEncoding('utf8')
      res.on('data', (d) => {
        raw += d
        if (raw.length > 8_000_000) req.destroy(new Error('too_large'))
      })
      res.on('error', reject)
      res.on('end', () => {
        let body: unknown = null
        try { body = JSON.parse(raw) } catch {}
        resolve({ status: res.statusCode ?? 0, body })
      })
    })
    const timer = setTimeout(() => req.destroy(new Error('timeout')), c.timeoutMs)
    req.on('close', () => clearTimeout(timer))
    req.on('error', reject)
    req.end(c.body)
  })
}

/** refused: no tunnel on this computer. closed: the tunnel works but no gateway listens behind it. silent: no answer in time. */
export type Ping = 'ok' | 'refused' | 'closed' | 'silent'

/** Whether anything answers on the account's port. Carries no key, so it can never count as a failed login. */
export function pingPort(port: number, timeoutMs = 8000): Promise<Ping> {
  return new Promise((resolve) => {
    const req = request(`http://127.0.0.1:${port}/`, { method: 'GET', headers: {}, agent: false }, () => { resolve('ok'); req.destroy() })
    const timer = setTimeout(() => { resolve('silent'); req.destroy() }, timeoutMs)
    req.on('close', () => clearTimeout(timer))
    req.on('error', (e) => resolve((e as { code?: string }).code === 'ECONNREFUSED' ? 'refused' : 'closed'))
    req.end()
  })
}

/** Tests replace these. */
export const transport = { send, ping: (n: number): Promise<Ping> => pingPort(portOf(n)) }

export class GatewayError extends Error {
  constructor(readonly kind: 'offline' | 'key' | 'http', message: string) { super(message) }
}

async function call(n: number, key: string, method: 'GET' | 'POST', path: string, body?: unknown, timeoutMs = 20_000): Promise<unknown> {
  let r: Reply
  try {
    r = await transport.send({ port: portOf(n), method, path, key, body: body === undefined ? undefined : JSON.stringify(body), timeoutMs })
  } catch (e) {
    const code = (e as { code?: string })?.code
    throw new GatewayError('offline', code === 'ECONNREFUSED' ? 'SSH 隧道未连接' : '网关没有响应')
  }
  if (r.status === 401 || r.status === 403) throw new GatewayError('key', '管理密钥被拒绝')
  if (r.status < 200 || r.status > 299) throw new GatewayError('http', `网关返回 HTTP ${r.status}`)
  return r.body
}

export type AuthFile = {
  auth_index?: string; email?: string; provider?: string; type?: string; disabled?: boolean
  unavailable?: boolean; status?: string; quota?: unknown
}

export async function readAuth(n: number, key: string): Promise<AuthFile | null> {
  const body = (await call(n, key, 'GET', 'auth-files')) as { files?: unknown } | null
  const files = Array.isArray(body?.files) ? (body.files as AuthFile[]) : []
  return files.find((f) => (f?.provider ?? f?.type) === 'claude') ?? null
}

/** Reading removes the records from the gateway, so the caller must keep what it gets. */
export async function drainUsage(n: number, key: string, keep: (records: unknown[]) => void): Promise<void> {
  for (let i = 0; i < 20; i++) {
    const body = await call(n, key, 'GET', 'usage-queue?count=200')
    if (!Array.isArray(body)) return
    keep(body)
    if (body.length < 200) return
  }
}

/** The only two upstream addresses this plugin asks the gateway to read. */
export async function readUpstream(n: number, key: string, authIndex: string, what: 'usage' | 'profile', timeoutMs = 45_000): Promise<Reply> {
  const r = (await call(n, key, 'POST', 'api-call', {
    auth_index: authIndex,
    method: 'GET',
    url: `https://api.anthropic.com/api/oauth/${what}`,
    header: { Authorization: 'Bearer $TOKEN$', 'anthropic-beta': 'oauth-2025-04-20' }
  }, timeoutMs)) as { status_code?: number; body?: unknown } | null
  let body: unknown = r?.body ?? null
  if (typeof body === 'string') { try { body = JSON.parse(body) } catch { body = null } }
  return { status: r?.status_code ?? 0, body }
}

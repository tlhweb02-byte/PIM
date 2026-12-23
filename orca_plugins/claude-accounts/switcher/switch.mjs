// Forwards Claude requests to whichever account is selected. Listens on this computer only.
// The selected number is in the file `active-account`; each account's key stays in ~/.claude-vpsN/settings.json.
import http from 'node:http'
import { readFileSync } from 'node:fs'
import { homedir } from 'node:os'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { report, track } from './meter.mjs'

const PORT = Number(process.env.SWITCH_PORT || 8316)
const ACTIVE = process.env.SWITCH_ACTIVE || join(dirname(fileURLToPath(import.meta.url)), 'active-account')
const HOME = process.env.SWITCH_HOME || homedir()
const BASE = Number(process.env.SWITCH_BASE || 8316) // account N listens on BASE + N
const ACCOUNTS = [1, 2, 3]

function keyOf(n) {
  try { return JSON.parse(readFileSync(join(HOME, `.claude-vps${n}`, 'settings.json'), 'utf8')).env.ANTHROPIC_AUTH_TOKEN || null } catch { return null }
}
function active() {
  try { const n = Number(readFileSync(ACTIVE, 'utf8').trim()); return ACCOUNTS.includes(n) ? n : null } catch { return null }
}
function fail(res, status, message) {
  if (res.headersSent) return res.destroy()
  res.writeHead(status, { 'content-type': 'application/json' })
  res.end(JSON.stringify({ type: 'error', error: { type: 'api_error', message } }))
}

const server = http.createServer((req, res) => {
  const n = active()
  if (req.url === '/healthz') { res.writeHead(200, { 'content-type': 'application/json' }); return res.end(JSON.stringify({ switcher: true, account: n })) }
  if (req.url === '/speed') { res.writeHead(200, { 'content-type': 'application/json' }); return res.end(JSON.stringify(report())) } // counts and times only
  const sent = req.headers['x-api-key'] || (req.headers.authorization || '').replace(/^Bearer /i, '')
  if (!sent || !ACCOUNTS.some((i) => keyOf(i) === sent)) return fail(res, 401, '账号切换程序：密钥不对')
  // Never let a client key reach the management API: failed logins there get this address banned.
  if (req.url !== '/' && !/^\/v1\//.test(req.url)) return fail(res, 404, '账号切换程序：不支持这个地址')
  const key = n && keyOf(n)
  if (!key) return fail(res, 503, '账号切换程序：还没有选好账号，请在「Claude 账号总览」里选一个')

  const { host, connection, authorization, 'x-api-key': _, ...headers } = req.headers
  const meter = req.method === 'POST' && /^\/v1\/messages(\?|$)/.test(req.url) ? track(n) : null
  const up = http.request({ host: '127.0.0.1', port: BASE + n, method: req.method, path: req.url, headers: { ...headers, authorization: `Bearer ${key}` } }, (r) => {
    const { connection: c, 'keep-alive': k, 'transfer-encoding': t, ...out } = r.headers
    res.writeHead(r.statusCode, { ...out, 'x-claude-vps-account': String(n) })
    res.flushHeaders()
    r.on('error', () => res.destroy())
    r.on('aborted', () => { if (!res.destroyed) console.error(`账号 ${n} 的回复中途断开`); res.destroy() })
    meter?.reply(r)
    r.pipe(res)
  })
  up.on('error', (e) => {
    if (!res.destroyed) console.error(`账号 ${n} 的网关连接出错：${e.code || e.message}`) // not when the client itself cancelled
    fail(res, 502, `账号切换程序：连不上账号 ${n} 的网关，隧道可能断开了`)
  })
  res.on('close', () => { meter?.end(); if (!res.writableFinished) up.destroy() })
  req.on('error', () => up.destroy())
  req.pipe(up)
})
server.requestTimeout = 0
server.keepAliveTimeout = 120_000
server.on('error', (e) => { console.error(e.code || e.message); process.exit(1) })
server.listen(PORT, '127.0.0.1')

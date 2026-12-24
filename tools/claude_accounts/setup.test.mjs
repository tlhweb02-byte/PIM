// 安装脚本 orca_plugins/claude-accounts-setup/setup.mjs 的测试，只能在 Windows 上跑：node --test tools/claude_accounts/setup.test.mjs
// 全部在临时文件夹里，端口也另用一组，不碰本机真实的 ~/.claude、claude-vps 和 8316。
import assert from 'node:assert/strict'
import { execFileSync, spawn } from 'node:child_process'
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import http from 'node:http'
import { tmpdir } from 'node:os'
import { dirname, join, resolve } from 'node:path'
import { after, describe, test } from 'node:test'
import { fileURLToPath } from 'node:url'

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '../..')
const SETUP = join(ROOT, 'orca_plugins/claude-accounts-setup/setup.mjs')
const cleanups = []
after(async () => { for (const f of cleanups.reverse()) await f() })
const listen = (handler, port) => new Promise((ok, no) => {
  const s = http.createServer(handler).once('error', no).listen(port, '127.0.0.1', () => ok(s))
  cleanups.push(() => new Promise((r) => { s.close(r); s.closeAllConnections() }))
})

/** 一套独立的环境：base 是切换程序的端口，网关在 base + N */
async function sandbox(base, { gateways = [1, 2], management = 200, plugin = true, missing = '' } = {}) {
  const dir = mkdtempSync(join(tmpdir(), '安装 测试-')) // 路径里带中文和空格
  const p = { dir, vps: join(dir, 'Local', 'claude-vps'), claude: join(dir, '.claude', 'settings.json'), calls: [], imported: null }
  p.form = join(p.vps, '填写密钥.txt')
  p.startup = join(dir, 'Roaming/Microsoft/Windows/Start Menu/Programs/Startup/Claude 账号切换程序.vbs')
  mkdirSync(join(dir, 'bin'))
  writeFileSync(join(dir, 'bin', 'orca.cmd'), '@echo 1.4.320\r\n')
  cleanups.push(() => rmSync(dir, { recursive: true, force: true, maxRetries: 20, retryDelay: 100 }))
  const site = await listen((req, res) => {
    const f = decodeURIComponent(req.url).replace('/files/', '')
    if (f === missing) { res.writeHead(200, { 'content-type': 'text/html' }); return res.end('<html>') } // Streamlit 对不认识的地址也回 200
    res.writeHead(200, { 'content-type': 'text/plain; charset=utf-8' }); res.end(readFileSync(join(ROOT, 'orca_plugins/claude-accounts', f)))
  }, 0)
  for (const n of gateways) await listen((req, res) => {
    const key = (req.headers.authorization ?? '').replace('Bearer ', '')
    p.calls.push(`${n} ${req.url}`)
    const reply = (status, body) => { res.writeHead(status, { 'content-type': 'application/json' }); res.end(JSON.stringify(body)) }
    if (req.url === '/v1/models') return key === `api-key-${n}` ? reply(200, { data: [] }) : reply(401, {})
    if (req.url === '/v0/management/auth-files') return key === `management-${n}` ? reply(management, { files: n === 1 ? [] : [{ provider: 'claude' }] }) : reply(401, {})
    reply(200, {})
  }, base + n)
  const env = { ...process.env, LOCALAPPDATA: join(dir, 'Local'), APPDATA: join(dir, 'Roaming'), USERPROFILE: dir, PATH: join(dir, 'bin') + ';' + process.env.PATH,
    SWITCH_PORT: String(base), SWITCH_BASE: String(base), CA_SITE: `http://127.0.0.1:${site.address().port}`, CA_NO_WINDOW: '1', CA_IMPORT_MS: '3000', ANTHROPIC_API_KEY: '' }
  for (const k of Object.keys(env)) if (k !== 'PATH' && k.toUpperCase() === 'PATH') delete env[k]
  p.run = (what) => new Promise((ok) => {
    const c = spawn(process.execPath, [SETUP, what], { env, cwd: dir, windowsHide: true })
    let out = ''
    c.stdout.on('data', (d) => { out += d }); c.stderr.on('data', (d) => { out += d })
    const file = join(p.vps, 'plugin-import.json') // 扮演插件：读到就删
    const poll = plugin && setInterval(() => { try { p.imported = JSON.parse(readFileSync(file, 'utf8')); rmSync(file) } catch {} }, 100)
    c.on('exit', (code) => { clearInterval(poll); ok({ code, out }) })
  })
  p.fill = (values) => {
    let n = 0
    writeFileSync(p.form, readFileSync(p.form, 'utf8').split('\r\n').map((line) => {
      n = Number(/^\[账号 (\d)\]/.exec(line)?.[1] ?? n)
      const v = values[n]?.[line.split(' = ')[0]]
      return v === undefined ? line : line.split(' = ')[0] + ' = ' + v
    }).join('\r\n'))
  }
  p.json = (f) => JSON.parse(readFileSync(f, 'utf8'))
  cleanups.push(() => { // 只结束自己在测试端口上启动的切换程序
    const line = execFileSync('netstat', ['-ano', '-p', 'tcp'], { encoding: 'utf8' }).split('\n').find((l) => l.includes(`127.0.0.1:${base} `) && l.includes('LISTENING'))
    if (line) process.kill(Number(line.trim().split(/\s+/).at(-1)))
  })
  return p
}
const KEYS = { 1: { 名称: '工作号', 'API 密钥': 'api-key-1', 管理密钥: 'management-1' }, 2: { 'API 密钥': 'api-key-2', 管理密钥: 'management-2' } }
const noKeys = (out) => assert.doesNotMatch(out, /api-key-|management-\d/)

describe('安装脚本', { concurrency: true }, () => {
  test('装好、重复运行、恢复原样', async () => {
    const p = await sandbox(18316)
    mkdirSync(dirname(p.claude))
    writeFileSync(p.claude, '\uFEFF' + JSON.stringify({ model: 'opus', env: { ANTHROPIC_BASE_URL: 'https://old.example.com', ANTHROPIC_AUTH_TOKEN: 'old', KEEP: '1' } }))
    let r = await p.run('prepare')
    assert.equal(r.code, 0, r.out)
    assert.match(r.out, /账号 1（18317）、账号 2（18318）/)
    assert.ok(existsSync(join(p.vps, 'orca-plugin/src/worker.ts')) && existsSync(join(p.vps, 'meter.mjs')))
    assert.match(readFileSync(p.form, 'utf8'), /\[账号 3\] {2}端口 18319，现在连不上/)
    assert.equal(p.json(join(p.vps, 'orca-plugin/orca-plugin.json')).id, 'claude-vps-accounts')

    p.fill(KEYS)
    r = await p.run('apply')
    assert.equal(r.code, 0, r.out)
    assert.match(r.out, /安装完成/); assert.match(r.out, /! 账号 1 的网关还没有登录 Claude/); noKeys(r.out)
    assert.deepEqual(p.imported, { main: 2, accounts: [{ n: 1, label: '工作号', key: 'management-1' }, { n: 2, label: '账号 2', key: 'management-2' }] }) // 先用已登录的账号
    assert.deepEqual(p.json(p.claude), { model: 'opus', env: { ANTHROPIC_BASE_URL: 'http://127.0.0.1:18316', ANTHROPIC_AUTH_TOKEN: 'api-key-2', KEEP: '1' } })
    assert.equal(p.json(join(p.dir, '.claude-vps1/settings.json')).env.ANTHROPIC_BASE_URL, 'http://127.0.0.1:18317')
    assert.ok(!existsSync(join(p.dir, '.claude-vps3')) && !existsSync(p.form) && existsSync(p.startup))
    assert.equal((await (await fetch('http://127.0.0.1:18316/healthz')).json()).account, 2)

    r = await p.run('prepare'); p.fill(KEYS); r = await p.run('apply')
    assert.equal(r.code, 0, r.out); assert.match(r.out, /已经在运行/)
    r = await p.run('undo')
    assert.equal(r.code, 0, r.out)
    assert.deepEqual(p.json(p.claude), { model: 'opus', env: { ANTHROPIC_BASE_URL: 'https://old.example.com', ANTHROPIC_AUTH_TOKEN: 'old', KEEP: '1' } })
    assert.ok(!existsSync(p.startup))
  })

  test('密钥不对时什么都不改，管理密钥不会重发', async () => {
    const p = await sandbox(18326)
    await p.run('prepare')
    let r = await p.run('apply')
    assert.equal(r.code, 1); assert.match(r.out, /还没有填密钥/)
    p.fill({ 1: { 'API 密钥': 'api-key-1', 管理密钥: '$2a$10$abcdefghijklmnop' }, 2: { 'API 密钥': 'api-key-2' } })
    r = await p.run('apply')
    assert.match(r.out, /账号 1 的管理密钥是加密后的.*账号 2 缺管理密钥/); assert.ok(!p.calls.some((c) => c.includes('auth-files')))
    p.fill({ 1: { 管理密钥: 'management-wrong' }, 2: { 管理密钥: 'management-2' } })
    r = await p.run('apply')
    assert.equal(r.code, 1); assert.match(r.out, /账号 1 的管理密钥被拒绝/); assert.doesNotMatch(r.out, /management-wrong/)
    r = await p.run('apply')
    assert.match(r.out, /账号 1 缺管理密钥/)
    assert.equal(p.calls.filter((c) => c === '1 /v0/management/auth-files').length, 1)
    assert.ok(!existsSync(p.claude) && !existsSync(join(p.dir, '.claude-vps1')) && !existsSync(p.startup))
    assert.match(readFileSync(p.form, 'utf8'), /管理密钥 = management-2/) // 填对的还在
  })

  test('插件没装时不改默认的 Claude，也不留下管理密钥', async () => {
    const p = await sandbox(18336, { plugin: false })
    await p.run('prepare'); p.fill(KEYS)
    const r = await p.run('apply')
    assert.equal(r.code, 1); assert.match(r.out, /插件没有来读取账号/); noKeys(r.out)
    assert.ok(!existsSync(join(p.vps, 'plugin-import.json')) && !existsSync(p.claude) && !existsSync(p.startup) && existsSync(p.form))
  })

  test('设置文件坏了就停下，不覆盖', async () => {
    const p = await sandbox(18346)
    mkdirSync(dirname(p.claude)); writeFileSync(p.claude, '{ "model": ')
    await p.run('prepare'); p.fill(KEYS)
    const r = await p.run('apply')
    assert.equal(r.code, 1); assert.match(r.out, /不是正常的 JSON/)
    assert.equal(readFileSync(p.claude, 'utf8'), '{ "model": '); assert.ok(!existsSync(join(p.dir, '.claude-vps1')))
  })

  test('没有网关、下载不全、源码仓库：都不动文件', async () => {
    const [none, broken, repo] = await Promise.all([sandbox(18356, { gateways: [] }), sandbox(18366, { missing: 'plugin/src/worker.ts' }), sandbox(18376)])
    mkdirSync(join(repo.vps, '.git'), { recursive: true })
    const [a, b, c] = await Promise.all([none.run('prepare'), broken.run('prepare'), repo.run('prepare')])
    assert.match(a.out, /都连不上 CLIProxyAPI 网关/); assert.match(b.out, /没能下载 plugin\/src\/worker\.ts/); assert.match(c.out, /是源码仓库/)
    assert.deepEqual([a.code, b.code, c.code], [1, 1, 1])
    assert.ok(!existsSync(none.vps) && !existsSync(broken.vps) && !existsSync(join(repo.vps, 'switch.mjs')))
  })
})

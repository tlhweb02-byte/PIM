// 「Claude 账号总览」安装脚本，由 AI 按 https://rako.im/claude-accounts/install.md 运行，也可以自己运行：
//   node setup.mjs prepare   检查环境，下载插件和切换程序，弹出记事本让用户填密钥
//   node setup.mjs apply     核对密钥，写配置，启动切换程序并设为开机启动，把账号交给插件，最后改默认的 Claude
//   node setup.mjs undo      把默认的 Claude 改回原样，取消开机启动
// 密钥只从记事本读，只发给本机 127.0.0.1 上对应账号的端口，不会打印出来。
import { spawn, spawnSync } from 'node:child_process'
import { copyFileSync, existsSync, mkdirSync, readFileSync, renameSync, rmSync, writeFileSync } from 'node:fs'
import http from 'node:http'
import { homedir } from 'node:os'
import { dirname, join } from 'node:path'

const env = process.env
const SITE = env.CA_SITE || 'https://rako.im/claude-accounts'
const PORT = Number(env.SWITCH_PORT || 8316)
const BASE = Number(env.SWITCH_BASE || 8316) // 账号 N 的网关在 BASE + N
const IMPORT_MS = Number(env.CA_IMPORT_MS || 75_000) // 插件每 30 秒看一次
const ACCOUNTS = [1, 2, 3]
const FILES = [
  'switcher/switch.mjs', 'switcher/meter.mjs',
  'plugin/orca-plugin.json', 'plugin/LICENSE', 'plugin/tsconfig.json',
  ...['forecast', 'gateway', 'glass', 'native-usage', 'node-shim.d', 'panel-style', 'panel-view', 'pricing', 'protocol', 'quota', 'speed', 'usage', 'worker'].map((f) => `plugin/src/${f}.ts`)
]

class Stop extends Error {}
const stop = (text) => { throw new Stop(text) }
const say = (text) => console.log(text)
const wait = (ms) => new Promise((r) => { setTimeout(r, ms) })

if (process.platform !== 'win32' || !env.LOCALAPPDATA || !env.APPDATA) { console.error('没有完成：只支持 Windows'); process.exit(1) }
const DIR = join(env.LOCALAPPDATA, 'claude-vps')
const PLUGIN = join(DIR, 'orca-plugin')
const FORM = join(DIR, '填写密钥.txt')
const IMPORT = join(DIR, 'plugin-import.json')
const ACTIVE = join(DIR, 'active-account')
const LAUNCH = join(DIR, 'start-switch.vbs')
const STARTUP = join(env.APPDATA, 'Microsoft', 'Windows', 'Start Menu', 'Programs', 'Startup', 'Claude 账号切换程序.vbs')
const DEFAULT = join(homedir(), '.claude', 'settings.json')
const BACKUP = DEFAULT + '.bak-claude-accounts'
const accountFile = (n) => join(homedir(), `.claude-vps${n}`, 'settings.json')

/** 返回 { status, body }；连不上时 status 是 0。不走系统代理，不跟随跳转。 */
function get(port, path, key) {
  return new Promise((resolve) => {
    const req = http.get({ host: '127.0.0.1', port, path, agent: false, headers: key ? { authorization: `Bearer ${key}` } : {} }, (res) => {
      let raw = ''
      res.setEncoding('utf8')
      res.on('data', (d) => { raw += d })
      res.on('error', () => resolve({ status: 0, body: null }))
      res.on('end', () => { let body = null; try { body = JSON.parse(raw) } catch {} resolve({ status: res.statusCode, body }) })
    })
    req.setTimeout(15_000, () => req.destroy())
    req.on('error', () => resolve({ status: 0, body: null }))
  })
}
const reachable = async (n) => (await get(BASE + n, '/')).status > 0
const switcherAlive = async () => (await get(PORT, '/healthz')).body?.switcher === true

function atLeast(version, want) {
  const a = (/\d+(?:\.\d+)+/.exec(version)?.[0] ?? '0').split('.').map(Number), b = want.split('.').map(Number)
  for (let i = 0; i < b.length; i++) if ((a[i] ?? 0) !== b[i]) return (a[i] ?? 0) > b[i]
  return true
}

function readJson(file) {
  if (!existsSync(file)) return null
  try {
    const v = JSON.parse(readFileSync(file, 'utf8').replace(/^\uFEFF/, ''))
    if (v && typeof v === 'object' && !Array.isArray(v)) return v
  } catch {}
  return stop(`${file} 不是正常的 JSON，没有改动它。请先修好这个文件`)
}
/** 先写临时文件再换名，读的一方不会看到写了一半的内容 */
function write(file, text, encoding = 'utf8') {
  mkdirSync(dirname(file), { recursive: true })
  writeFileSync(file + '.tmp', text, encoding)
  renameSync(file + '.tmp', file)
}
/** 只改这两项，其他设置原样保留 */
function pointTo(file, port, token) {
  const old = readJson(file) ?? {}
  write(file, JSON.stringify({ ...old, env: { ...old.env, ANTHROPIC_BASE_URL: `http://127.0.0.1:${port}`, ANTHROPIC_AUTH_TOKEN: token } }, null, 2) + '\n')
}

function notOurs() {
  if (existsSync(join(DIR, '.git'))) stop(`${DIR} 是源码仓库，不能用这个脚本覆盖`)
}

// ---------- prepare ----------

function formText(up) {
  const blocks = ACCOUNTS.map((n) => `[账号 ${n}]  端口 ${BASE + n}，${up.includes(n) ? '能连上' : '现在连不上'}\n名称 = \nAPI 密钥 = \n管理密钥 = \n`)
  return `填好后按 Ctrl+S 保存，关掉窗口，再回去告诉 AI「填好了」。
没有的账号留空。密钥只留在这台电脑上，安装成功后这个文件会自动删除。

名称：随便起，比如 工作号
API 密钥：CLIProxyAPI 配置文件里 api-keys 下面的任意一把
管理密钥：网关的 MANAGEMENT_KEY，也就是 remote-management 里的 secret-key。要填原文，$2a$ 开头的是加密后的，不能用

${blocks.join('\n')}`
}

async function prepare() {
  notOurs()
  if (!atLeast(process.versions.node, '22.15')) stop(`Node.js 是 ${process.versions.node}，需要 22.15 以上`)
  const orca = spawnSync('orca --version', { shell: true, encoding: 'utf8', windowsHide: true })
  if (orca.status !== 0) stop('没有找到 orca 命令。请先安装 Orca 桌面版并打开一次')
  if (!atLeast(orca.stdout, '1.4.291')) stop(`Orca 是 ${orca.stdout.trim()}，需要 1.4.291 以上，请先更新`)
  say(`✓ Node.js ${process.versions.node}，Orca ${orca.stdout.trim()}`)

  const up = (await Promise.all(ACCOUNTS.map(async (n) => (await reachable(n)) ? n : 0))).filter(Boolean)
  if (!up.length) stop(`本机的 ${ACCOUNTS.map((n) => BASE + n).join('、')} 端口都连不上 CLIProxyAPI 网关。请先启动网关（在别的机器上就先连好隧道），再运行一次`)
  say(`✓ 能连上的网关：${up.map((n) => `账号 ${n}（${BASE + n}）`).join('、')}`)

  const texts = await Promise.all(FILES.map(async (f) => {
    const r = await fetch(`${SITE}/files/${f}`, { signal: AbortSignal.timeout(30_000) }).catch(() => null)
    if (!r?.ok || /html/.test(r.headers.get('content-type') ?? '')) stop(`没能下载 ${f}（${r?.status ?? '网络不通'}），什么都没有改动，请稍后再试`)
    return [f, await r.text()]
  }))
  let changed = false
  rmSync(PLUGIN, { recursive: true, force: true })
  for (const [f, text] of texts) {
    const to = f.startsWith('plugin/') ? join(PLUGIN, f.slice(7)) : join(DIR, f.slice(9))
    if (f.startsWith('switcher/') && (!existsSync(to) || readFileSync(to, 'utf8') !== text)) changed = true
    write(to, text)
  }
  say(`✓ 插件和切换程序已下载到 ${DIR}`)
  if (changed && await switcherAlive()) say('! 切换程序有更新，但旧的还在运行，重启电脑后换成新的')

  if (!existsSync(FORM)) write(FORM, '\uFEFF' + formText(up).replaceAll('\n', '\r\n'))
  if (!env.CA_NO_WINDOW) spawn('notepad.exe', [FORM], { detached: true, stdio: 'ignore' }).unref()
  say(`✓ 已打开记事本，请用户填写并保存：${FORM}`)
  say(`\n插件文件夹：${PLUGIN}`)
}

// ---------- apply ----------

function readForm() {
  if (!existsSync(FORM)) stop('没有找到填写密钥的文件，请先运行 node setup.mjs prepare')
  const rows = []
  for (const line of readFileSync(FORM, 'utf8').split(/\r?\n/)) {
    const head = /^\s*\[账号\s*(\d)\]/.exec(line)
    if (head) { rows.push({ n: Number(head[1]), label: '', api: '', key: '' }); continue }
    const m = /^\s*(名称|API\s*密钥|管理密钥)\s*[=＝](.*)$/i.exec(line)
    if (m && rows.length) rows.at(-1)[m[1] === '名称' ? 'label' : m[1] === '管理密钥' ? 'key' : 'api'] = m[2].trim().replace(/^["'“]|["'”]$/g, '')
  }
  const filled = rows.filter((r) => ACCOUNTS.includes(r.n) && (r.api || r.key))
  if (!filled.length) stop('记事本里还没有填密钥，或者没有保存')
  const wrong = filled.flatMap((r) => [
    !r.api && `账号 ${r.n} 缺 API 密钥`, !r.key && `账号 ${r.n} 缺管理密钥`,
    r.api && !/^[\x21-\x7e]+$/.test(r.api) && `账号 ${r.n} 的 API 密钥里有空格或中文`,
    /^\$2[aby]\$/.test(r.key) ? `账号 ${r.n} 的管理密钥是加密后的，要填原文` : r.key && !/^[\x21-\x7e]{12,256}$/.test(r.key) && `账号 ${r.n} 的管理密钥格式不对，要 12 位以上，不含空格和中文`
  ].filter(Boolean))
  if (wrong.length) stop(wrong.join('；'))
  return filled
}
/** 被拒绝的管理密钥从记事本里清掉：连续错 5 次网关会封约 30 分钟，再运行时不能又发一遍 */
function clearKey(n) {
  let at = 0
  const lines = readFileSync(FORM, 'utf8').split(/\r?\n/).map((line) => {
    at = Number(/^\s*\[账号\s*(\d)\]/.exec(line)?.[1] ?? at)
    return at === n && /^\s*管理密钥\s*[=＝]/.test(line) ? '管理密钥 = ' : line
  })
  write(FORM, lines.join('\r\n'))
}

/** 返回这个账号的问题；没有问题返回 null */
async function checkAccount(a) {
  const api = await get(BASE + a.n, '/v1/models', a.api)
  if (!api.status) return `账号 ${a.n} 的网关连不上（端口 ${BASE + a.n}）`
  if (api.status === 401 || api.status === 403) return `账号 ${a.n} 的 API 密钥不对`
  if (api.status !== 200) return `账号 ${a.n} 的网关返回 ${api.status}`
  const m = await get(BASE + a.n, '/v0/management/auth-files', a.key)
  if (m.status === 401 || m.status === 403) { clearKey(a.n); return `账号 ${a.n} 的管理密钥被拒绝，已从记事本里清掉，请重新填。连续错 5 次网关会封约 30 分钟` }
  if (m.status === 404) return `账号 ${a.n} 的网关没有开启管理接口，请先在 CLIProxyAPI 里设置 remote-management 的 secret-key`
  if (m.status !== 200) return `账号 ${a.n} 的管理接口返回 ${m.status || '超时'}`
  a.signedIn = (m.body?.files ?? []).some((f) => (f?.provider ?? f?.type) === 'claude')
  return null
}

const launcher = () => '\uFEFF' + [
  "' 启动「Claude 账号总览」的切换程序，不显示窗口。由安装脚本生成",
  `CreateObject("WScript.Shell").Run "cmd /c """"${process.execPath}"" ""${join(DIR, 'switch.mjs')}"" >> ""${join(DIR, 'switch.log')}"" 2>&1""", 0, False`, ''
].join('\r\n')

async function startSwitcher() {
  write(LAUNCH, launcher(), 'utf16le')
  if (await switcherAlive()) return say('✓ 切换程序已经在运行')
  if ((await get(PORT, '/')).status) stop(`端口 ${PORT} 被别的程序占用了，切换程序没法启动`)
  spawnSync('wscript.exe', [LAUNCH], { windowsHide: true })
  for (let i = 0; i < 40; i++) { if (await switcherAlive()) return say(`✓ 切换程序已启动（127.0.0.1:${PORT}）`); await wait(250) }
  stop(`切换程序没能启动，原因在 ${join(DIR, 'switch.log')}`)
}

async function handOver(accounts, main) {
  try {
    write(IMPORT, JSON.stringify({ main, accounts: accounts.map((a) => ({ n: a.n, label: a.label || `账号 ${a.n}`, key: a.key })) }))
    say('… 等插件读取账号，最多一分多钟')
    for (const end = Date.now() + IMPORT_MS; Date.now() < end; await wait(500)) if (!existsSync(IMPORT)) return say('✓ 插件已读取账号，管理密钥存进了 Orca 的加密存储')
  } finally { rmSync(IMPORT, { force: true }) } // 里面有管理密钥，不管成没成都不留
  stop('插件没有来读取账号，多半是还没安装或没有启用。装好插件后再运行一次 node setup.mjs apply')
}

async function apply() {
  notOurs()
  if (!existsSync(join(DIR, 'switch.mjs'))) stop('还没有下载文件，请先运行 node setup.mjs prepare')
  const accounts = readForm()
  readJson(DEFAULT) // 读不了就趁什么都没改时停下
  for (const a of accounts) readJson(accountFile(a.n))
  const wrong = (await Promise.all(accounts.map(checkAccount))).filter(Boolean)
  if (wrong.length) stop(wrong.join('；'))
  say(`✓ 密钥核对通过：${accounts.map((a) => a.label || `账号 ${a.n}`).join('、')}`)
  for (const a of accounts) if (!a.signedIn) say(`! 账号 ${a.n} 的网关还没有登录 Claude，请用 CLIProxyAPI 自带的管理页面登录`)

  for (const a of accounts) pointTo(accountFile(a.n), BASE + a.n, a.api)
  let main = existsSync(ACTIVE) ? Number(readFileSync(ACTIVE, 'utf8')) : 0
  if (!accounts.some((a) => a.n === main)) { main = (accounts.find((a) => a.signedIn) ?? accounts[0]).n; write(ACTIVE, String(main)) }
  await startSwitcher()
  await handOver(accounts, main)

  // 默认的 Claude 最后才改：正在帮忙安装的可能就是它，先确认切换程序真的能转发
  const token = accounts.find((a) => a.n === main).api
  const through = await get(PORT, '/v1/models', token)
  if (through.status !== 200) stop(`切换程序转发不通（${through.status || '超时'}），默认的 Claude 没有改动`)
  const had = readJson(DEFAULT)
  if (had && had.env?.ANTHROPIC_BASE_URL !== `http://127.0.0.1:${PORT}`) copyFileSync(DEFAULT, BACKUP)
  pointTo(DEFAULT, PORT, token)
  say(`✓ 默认的 Claude 已改走切换程序${existsSync(BACKUP) ? `，原来的设置备份在 ${BACKUP}` : ''}`)
  if (had?.env?.ANTHROPIC_API_KEY || env.ANTHROPIC_API_KEY) say('! 发现还设置了 ANTHROPIC_API_KEY，它会让切换程序认错密钥，请用户决定要不要去掉')
  write(STARTUP, launcher(), 'utf16le')
  say('✓ 切换程序已设为开机启动')
  rmSync(FORM, { force: true })
  say('✓ 填写密钥的文件已删除\n\n安装完成。重新打开 Claude 后生效')
}

// ---------- undo ----------

function undo() {
  const now = readJson(DEFAULT)
  if (now?.env?.ANTHROPIC_BASE_URL === `http://127.0.0.1:${PORT}`) {
    const old = readJson(BACKUP)?.env ?? {}
    for (const k of ['ANTHROPIC_BASE_URL', 'ANTHROPIC_AUTH_TOKEN']) { if (k in old) now.env[k] = old[k]; else delete now.env[k] }
    if (!Object.keys(now.env).length) delete now.env
    write(DEFAULT, JSON.stringify(now, null, 2) + '\n')
    say('✓ 默认的 Claude 已改回原来的地址')
  } else say('✓ 默认的 Claude 没有走切换程序，不用改')
  for (const f of [BACKUP, STARTUP, FORM, IMPORT]) rmSync(f, { force: true })
  say('✓ 已取消开机启动。正在运行的切换程序会在重启电脑后停止')
  say(`\n账号配置还留着，不要了可以自己删：${[DIR, ...ACCOUNTS.map((n) => dirname(accountFile(n))).filter((d) => existsSync(d))].join('、')}`)
}

const run = { prepare, apply, undo }[process.argv[2]]
if (!run) { console.error('用法：node setup.mjs prepare | apply | undo'); process.exit(1) }
try { await run() } catch (e) {
  console.error(`没有完成：${e instanceof Stop ? e.message : `${e?.code ?? e?.name ?? '未知错误'} ${e?.path ?? ''}`}`)
  process.exitCode = 1
}

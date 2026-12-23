// 从插件源码（私有仓库 claude-vps，只在站长电脑上）更新本站的「Claude 账号总览」：
//   1. 复制白名单里的文件到 orca_plugins/claude-accounts/，先扫描密钥、邮箱、IP，有就停下
//   2. 用插件自己的界面代码打包能点的演示 assets/claude_accounts/demo.html
//   3. 用同一份演示拍深浅两套截图、吉祥物图标 assets/claude_accounts/*.webp
// 用法（本机，需要装了 Chrome；esbuild、playwright-core 从 --modules 指定的 node_modules 里取）：
//   node tools/claude_accounts/build.mjs --src <claude-vps 目录> --modules <含 node_modules 的目录>
import { execFileSync } from 'node:child_process'
import { existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const arg = (name, fallback) => { const i = process.argv.indexOf('--' + name); return i > 0 ? process.argv[i + 1] : fallback }
const HERE = dirname(fileURLToPath(import.meta.url)), ROOT = resolve(HERE, '../..')
const SRC = resolve(arg('src', join(process.env.LOCALAPPDATA ?? '', 'claude-vps')))
const need = createRequire(join(resolve(arg('modules', '.')), 'package.json'))
const OUT = join(ROOT, 'orca_plugins/claude-accounts'), ASSETS = join(ROOT, 'assets/claude_accounts')

// 只有这些文件会公开；隧道、修复脚本、服务器说明一律不放。README 和测试写给开发者看，也不放
const FILES = [
  ...['orca-plugin.json', 'LICENSE', 'tsconfig.json'].map((f) => ['orca-plugin/' + f, 'plugin/' + f]),
  ...['forecast', 'gateway', 'glass', 'native-usage', 'node-shim.d', 'panel-style', 'panel-view', 'pricing', 'protocol', 'quota', 'speed', 'usage', 'worker'].map((f) => [`orca-plugin/src/${f}.ts`, `plugin/src/${f}.ts`]),
  ['switch.mjs', 'switcher/switch.mjs'], ['meter.mjs', 'switcher/meter.mjs']
]
const PRIVATE = [
  [/\b(?!127\.0\.0\.1\b)(?:\d{1,3}\.){3}\d{1,3}\b/, 'IP 地址'], [/[\w.+-]+@(?!example\.com)[\w-]+\.[a-z]{2,}/i, '邮箱'],
  [/\b(?:sk-|rk_|ghp_|github_pat_|AIza)[\w-]{12,}/, '密钥'], [/-----BEGIN [A-Z ]*PRIVATE KEY/, '私钥'], [/[A-Z]:\\+Users\\+/i, '本机路径']
]
const files = FILES.map(([from, to]) => {
  const text = readFileSync(join(SRC, from), 'utf8').replaceAll('\r\n', '\n')
  for (const [re, what] of PRIVATE) if (re.test(text)) throw new Error(`${from} 里有${what}，没有同步`)
  return [to, text]
})
const git = (...a) => execFileSync('git', ['-C', SRC, ...a], { encoding: 'utf8' }).trim()
if (git('status', '--porcelain', '--', ...FILES.map(([f]) => f))) throw new Error('插件源码有没提交的改动，先提交再同步')
const version = JSON.parse(files.find(([f]) => f === 'plugin/orca-plugin.json')[1]).version
rmSync(OUT, { recursive: true, force: true })
for (const [to, text] of files) { mkdirSync(dirname(join(OUT, to)), { recursive: true }); writeFileSync(join(OUT, to), text) }
writeFileSync(join(OUT, 'SOURCE.json'), JSON.stringify({ repo: 'tlhweb02-byte/claude-vps', commit: git('rev-parse', 'HEAD'), date: git('log', '-1', '--format=%cs', '--', ...FILES.map(([f]) => f)), version }, null, 2) + '\n')

const { build } = need('esbuild')
const js = (await build({
  stdin: { contents: `import './demo'\nimport '@plugin/panel-view'`, resolveDir: HERE, loader: 'ts' },
  alias: { '@plugin': join(OUT, 'plugin/src') }, bundle: true, write: false, tsconfigRaw: '{}', minify: true, format: 'iife', target: 'chrome111', charset: 'utf8', legalComments: 'none'
})).outputFiles[0].text
mkdirSync(ASSETS, { recursive: true })
const page = `<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Claude 账号总览（演示）</title></head><body><script>${js.replaceAll('</script', '<\\/script').trim()}</script></body></html>\n`
writeFileSync(join(ASSETS, 'demo.html'), page)
console.log('演示', (page.length / 1024).toFixed(0), 'KB')

const { chromium } = need('playwright-core')
const br = await chromium.launch({ channel: 'chrome' })
const url = pathToFileURL(join(ASSETS, 'demo.html')).href
const shots = [['panel-dark', 380, 760, 2, 'dark'], ['panel-light', 380, 760, 2, 'light'], ['wide-dark', 900, 700, 1.5, 'dark'], ['wide-light', 900, 700, 1.5, 'light'], ['mascot', 380, 760, 4, 'dark']]
for (const [name, width, height, scale, mode] of shots) {
  const p = await br.newPage({ viewport: { width, height }, deviceScaleFactor: scale, reducedMotion: 'reduce', locale: 'zh-CN', timezoneId: 'Asia/Shanghai' })
  const errors = []
  p.on('pageerror', (e) => errors.push(e.message))
  await p.clock.install({ time: new Date('2026-12-23T15:20:00+08:00') })
  await p.goto(`${url}#shot-${mode}`)
  await p.clock.runFor(1500)
  await p.evaluate(() => document.fonts.ready)
  if (errors.length) throw new Error(errors.join('\n'))
  await p.addStyleTag({ content: '#main { scrollbar-width: none !important }' })
  const png = await (name === 'mascot' ? p.locator('.cat-box').screenshot({ omitBackground: true }) : p.screenshot())
  const webp = await p.evaluate(async (b64) => {
    const img = new Image()
    img.src = 'data:image/png;base64,' + b64
    await img.decode()
    const c = Object.assign(document.createElement('canvas'), { width: img.width, height: img.height })
    c.getContext('2d').drawImage(img, 0, 0)
    return c.toDataURL('image/webp', 0.86).split(',')[1]
  }, png.toString('base64'))
  writeFileSync(join(ASSETS, name + '.webp'), Buffer.from(webp, 'base64'))
  console.log(name, (webp.length * 0.75 / 1024).toFixed(0), 'KB')
  await p.close()
}
await br.close()
if (!existsSync(join(OUT, 'plugin/LICENSE'))) throw new Error('缺 LICENSE')

"""逐屏截图核对：python shots.py <网址> <输出目录>。桌面、手机并行；等图片加载完、动画播完再拍。"""
import asyncio, os, sys
from playwright.async_api import async_playwright
URL, OUT = sys.argv[1], sys.argv[2]
ONLY = sys.argv[3] if len(sys.argv) > 3 else 'dmwr'
os.makedirs(OUT, exist_ok=True)
SETTLE = '''async () => {
  const raf = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  await raf(); await document.fonts.ready;
  const vis = [...document.images].filter(i => { const r = i.getBoundingClientRect(); return r.bottom > 0 && r.top < innerHeight && r.right > 0 && r.left < innerWidth && r.width; });
  await Promise.all(vis.map(i => i.complete ? i.decode().catch(() => {}) : Promise.race([new Promise(r => { i.onload = i.onerror = r; }).then(() => i.decode().catch(() => {})), new Promise(r => setTimeout(() => { console.error('图片未加载 ' + i.src); r(); }, 8000))])));
  await raf();
  await Promise.race([Promise.all(document.getAnimations().map(a => a.finished.catch(() => {}))), new Promise(r => setTimeout(r, 6000))]);
  await new Promise(r => { const t0 = performance.now(); let p = ''; const f = () => { const n = [...document.querySelectorAll('.num')].map(x => x.textContent).join(); if (n === p && performance.now() - t0 > 120 || performance.now() - t0 > 2500) r(); else { p = n; setTimeout(f, 60); } }; f(); });
}'''
async def run(b, tag, vw, vh, **kw):
    ctx = await b.new_context(viewport={'width': vw, 'height': vh}, **kw)
    pg = await ctx.new_page(); errs = []
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('response', lambda r: errs.append(f'{r.status} {r.url}') if r.status >= 400 else None)
    await pg.goto(URL, wait_until='load')
    geo = await pg.evaluate('[...document.querySelectorAll(".sl")].map(s=>[s.id,s.getBoundingClientRect().top+scrollY,s.offsetHeight,s.hasAttribute("data-pin")])')
    n = 0
    for sid, top, h, pin in geo:
        span = max(0, h - vh)
        if pin and span > 40: ys = [('a', top + 1), ('b', top + span * .5), ('c', top + span)]
        else: ys = [(chr(97 + i), top + min(span, i * vh * .85)) for i in range(int(span // (vh * .85)) + (2 if span > 1 else 1))]
        for k, y in ys:
            await pg.evaluate('y => scrollTo(0, y)', y)
            await pg.evaluate(SETTLE)
            await pg.screenshot(path=f'{OUT}/{tag}-{sid}-{k}.png'); n += 1
    over = await pg.evaluate('document.documentElement.scrollWidth - innerWidth')
    left = await pg.evaluate('[...document.querySelectorAll(".rv:not(.on),.up:not(.on),.go:not(.on)")].length')
    print(tag, f'{vw}x{vh}', '截图', n, '错误', errs, '横向溢出', over, '未出现元素', left)
    await ctx.close()
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/chromium')
        jobs = {'d': ((1920, 1200), {}), 'm': ((390, 844), dict(device_scale_factor=2, is_mobile=True, has_touch=True)),
                'w': ((1440, 780), {}), 'r': ((1440, 780), dict(reduced_motion='reduce'))}
        await asyncio.gather(*(run(b, t, *jobs[t][0], **jobs[t][1]) for t in ONLY))
        await b.close()
asyncio.run(main())

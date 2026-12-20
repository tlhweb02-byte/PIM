"""样机核对：滚动经过时屏幕里的图相对手机外框不动，且首屏图盖满屏幕。"""
import asyncio, sys
from playwright.async_api import async_playwright
JS = '''async id => { const s = document.querySelector(id), w = s.querySelector('.ph .win'), c = w.querySelector('.scr'), t = s.getBoundingClientRect().top + scrollY, out = [];
 for (const f of [-.6, -.2, 0, .3, .6]) { scrollTo(0, t + innerHeight * f); await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  const a = w.getBoundingClientRect(), b = c.getBoundingClientRect(); out.push([+(b.top - a.top).toFixed(1), b.bottom >= a.bottom - 1]); } return out; }'''
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/chromium')
        for n, kw in {'桌面': dict(viewport=dict(width=1440, height=780)), '手机': dict(viewport=dict(width=390, height=844), is_mobile=True, has_touch=True)}.items():
            pg = await b.new_page(**kw); await pg.goto(sys.argv[1])
            for i in ('ua-618', 'ua-ip', 'ua-day', 'ugg-d11', 'ugg-51', 'ugg-day'):
                r = await pg.evaluate(JS, '#' + i); assert all(abs(x) < .6 and ok for x, ok in r), (n, i, r)
            print(n, '六个样机都固定在首屏 ✓')
        await b.close()
asyncio.run(main())

"""封面大图清晰度核对：python hero.py <网址> <输出目录>。按真机像素算放大倍数，390 宽 3 倍屏不得放大；图要盖满整屏。"""
import asyncio, os, sys
from playwright.async_api import async_playwright
URL, OUT = sys.argv[1:3]; STRICT = len(sys.argv) < 4
async def one(b, w, h, dpr):
    c = await b.new_context(viewport=dict(width=w, height=h), device_scale_factor=dpr, is_mobile=w < 821, has_touch=w < 821); pg = await c.new_page(); await pg.goto(URL)
    for i in ('ua', 'ugg'):
        await pg.evaluate('i => scrollTo(0, Math.ceil(document.querySelector(i).getBoundingClientRect().top + scrollY))', '#' + i)
        await pg.wait_for_function('i => { const x = document.querySelector(i + " .hero img"); return x.complete && x.naturalWidth && [...document.querySelectorAll(i + " .rv")].every(e => e.classList.contains("on")) }', arg='#' + i, timeout=60000)
        await pg.evaluate('''async i => { await document.querySelector(i + " .hero img").decode(); await Promise.all(document.getAnimations().map(a => a.finished.catch(() => {}))); }''', '#' + i)
        await pg.wait_for_timeout(1700)   # 数字滚动 1.5 秒，没有事件可等
        r = await pg.evaluate('''([i, d]) => { const x = document.querySelector(i + " .hero img"), a = x.getBoundingClientRect(), p = document.querySelector(i + " .pin").getBoundingClientRect();
          const W = x.naturalWidth, fit = getComputedStyle(x).objectFit === "cover" ? Math.max(a.width / W, a.height / x.naturalHeight) : a.width / W;
          return [+(fit * d).toFixed(2), a.top <= p.top + 1 && a.bottom >= p.bottom - 1, document.querySelector(i + " h2").innerText] }''', ['#' + i, dpr])
        print(f'{w}x{h}@{dpr} {i} 放大 {r[0]} 倍 盖满 {r[1]} 标题 {r[2]!r}')
        if STRICT: assert r[1] and (w > 390 or r[0] <= 1.01), r
        await pg.screenshot(path=f'{OUT}/{i}-{w}x{h}.png')
    await c.close()
async def main():
    os.makedirs(OUT, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/chromium')
        await asyncio.gather(*(one(b, *v) for v in ([(390, 844, 3), (390, 660, 3), (360, 740, 3), (430, 932, 3), (768, 1024, 2), (1920, 1080, 1)] if STRICT else [(390, 844, 3)])))
        await b.close()
asyncio.run(main())

"""提前加载核对：停在“改版前后对照”时，后两屏的图应当自己下载完；输出耗时。"""
import asyncio, sys, time
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/chromium')
        pg = await b.new_page(viewport=dict(width=1440, height=780)); bad = []
        pg.on('response', lambda r: bad.append(r.url) if r.status >= 400 and 'favicon' not in r.url else None)
        t = time.time(); await pg.goto(sys.argv[1], wait_until='domcontentloaded')
        done = 'ids => ids.every(i => [...document.querySelectorAll(i + " img")].every(x => x.complete && x.naturalWidth))'
        await pg.wait_for_function(done, arg=['#cover', '#intro'], timeout=90000); print('前两屏就绪 %.1f 秒' % (time.time() - t))
        for at, want in (('#versus', ['#versus']), ('#versus', ['#ua-618', '#ua-ip']), ('#ugg', ['#ugg', '#ugg-d11', '#ugg-51'])):
            t = time.time()
            await pg.evaluate('i => scrollTo(0, document.querySelector(i).getBoundingClientRect().top + scrollY)', at)
            await pg.wait_for_function(done, arg=want, timeout=120000); print(f'停在 {at}，{want} 就绪 %.1f 秒' % (time.time() - t))
        assert not await pg.evaluate(done, ['#kv-2']), '最后几屏不该提前下载'
        assert not bad, bad
        await b.close()
asyncio.run(main())

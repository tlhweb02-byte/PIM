# 逐屏截图核对：每屏滚到“钉住结束”位置（动效落定），指定的屏另截进入中 / 钉住中两张
import asyncio, sys
from playwright.async_api import async_playwright
W, Hh = int(sys.argv[1]), int(sys.argv[2])
OUT = sys.argv[3]
EXTRA = sys.argv[4:]
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/chromium')
        pg = await b.new_page(viewport={'width': W, 'height': Hh})
        errs = []
        pg.on('console', lambda m: m.type == 'error' and errs.append(m.text))
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('http://localhost:8765/')
        await pg.wait_for_timeout(2500)
        geo = await pg.evaluate('[...document.querySelectorAll(".sl")].map(s=>[s.id,s.offsetTop,s.offsetHeight])')
        await pg.screenshot(path=f'{OUT}/cover.png')
        for sid, top, h in geo:
            span = max(0, h - Hh)
            for tag, y in (('a', top - Hh * 0.35), ('b', top + span * 0.5), ('c', top + span)):
                if tag != 'c' and sid not in EXTRA: continue
                await pg.evaluate(f'window.scrollTo(0,{y})')
                await pg.wait_for_timeout(1700)
                await pg.screenshot(path=f'{OUT}/{sid}{tag}.png')
        print('errors', errs)
        await b.close()
asyncio.run(main())

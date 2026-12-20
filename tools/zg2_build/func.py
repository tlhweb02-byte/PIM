"""交互核对：目录打开 / 跳转 / Esc、滚动联动、一屏停稳后没有隐藏内容。"""
import asyncio, sys
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/chromium')
        for name, kw in {'桌面': dict(viewport=dict(width=1440, height=780)), '手机': dict(viewport=dict(width=390, height=844), is_mobile=True, has_touch=True)}.items():
            pg = await b.new_page(**kw); await pg.goto(sys.argv[1])
            await pg.wait_for_selector('.by.on'); print(name, '封面署名出现 ✓')
            top = await pg.evaluate('document.querySelector("#ua-618").getBoundingClientRect().top+scrollY')
            await pg.evaluate('y=>scrollTo(0,y)', top)
            await pg.click('#ua-618 .burger'); assert await pg.evaluate('document.querySelector(".toc").open')
            assert await pg.evaluate('document.querySelector(".toc [aria-current]").hash') == '#ua-618'
            await pg.keyboard.press('Escape'); assert not await pg.evaluate('document.querySelector(".toc").open')
            await pg.click('#ua-618 .burger'); await pg.click('.toc a[href="#kv-2"]')
            await pg.wait_for_function('Math.abs(document.querySelector("#kv-2").getBoundingClientRect().top)<2 && !document.querySelector(".veil.on")')
            tr = []
            for f in (0, .5, 1):
                tr.append(await pg.evaluate('''async f=>{const s=document.querySelector("#versus");const t=s.getBoundingClientRect().top+scrollY;scrollTo(0,t+(s.offsetHeight-innerHeight)*f);
                  await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));return [...s.querySelectorAll(".scr")].map(e=>Math.round(new DOMMatrix(getComputedStyle(e).transform).f))}''', f))
            assert tr[0] == [0, 0] and tr[1][0] < 0 and tr[2][1] < tr[1][1]; print(name, '目录、跳转、Esc ✓ 对照滚动', tr)
            d = await pg.evaluate('''()=>{const w=document.querySelectorAll("#versus .win");return [...w].map(x=>{const a=x.getBoundingClientRect(),s=x.querySelector(".scr"),b=s.getBoundingClientRect();const sh=+s.style.getPropertyValue("--sh")*b.width/+s.style.getPropertyValue("--sw");return Math.round(b.top+sh-a.bottom)})}''')
            print(name, '到底时与页尾的误差 px', d); assert all(abs(x) <= 6 for x in d), d
        await b.close()
asyncio.run(main())

"""交互核对：目录打开 / 跳转 / Esc、滚动联动、一屏停稳后没有隐藏内容。"""
import asyncio, sys
from playwright.async_api import async_playwright
STILL = """async () => { await document.fonts.ready; const bad = [];
  for (const id of ['cover', 'end']) { const s = document.getElementById(id), box = s.querySelector('.stage'), els = [...box.querySelectorAll('.mark, .mark g, .mark path, .by, .qr')].filter(e => !e.closest('defs, mask')), pos = [];
    const t = s.getBoundingClientRect().top + scrollY;
    for (const f of [-.5, -.2, 0, .3, .6]) { scrollTo(0, t + innerHeight * f); await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
      const b = box.getBoundingClientRect(); pos.push(els.map(e => { const a = e.getBoundingClientRect(); return [a.left - b.left, a.top - b.top, a.width].map(v => v.toFixed(1)).join() + getComputedStyle(e).opacity; }).join('|')); }
    if (els.length < 10) bad.push(id + ' 没查到元素'); if (new Set(pos).size > 1) bad.push(id + ' 有元素在动'); if (els.some(e => getComputedStyle(e).opacity !== '1')) bad.push(id + ' 有隐藏元素');
    if (s.getAnimations({ subtree: true }).length) bad.push(id + ' 还有动画'); if (s.hasAttribute('data-pin')) bad.push(id + ' 还钉住'); }
  scrollTo(0, 0); return bad; }"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/chromium')
        for name, kw in {'桌面': dict(viewport=dict(width=1440, height=780)), '手机': dict(viewport=dict(width=390, height=844), is_mobile=True, has_touch=True)}.items():
            pg = await b.new_page(**kw); await pg.goto(sys.argv[1])
            r = await pg.evaluate(STILL); assert r == [], r; print(name, '封面、封底完全静止 ✓')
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

"""交互核对：目录、跳转、Esc；改版对照两页同时到底；封面封底静止；六个样机固定首屏；手机大图不放大。"""
import asyncio, sys
from playwright.async_api import async_playwright
RAF = 'await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));'
STILL = """async () => { await document.fonts.ready; const bad = [];
  for (const id of ['cover', 'end']) { const s = document.getElementById(id), box = s.querySelector('.stage'), els = [...box.querySelectorAll('*')].filter(e => e.tagName !== 'BR'), pos = [];
    const t = s.getBoundingClientRect().top + scrollY;
    for (const f of [-.5, -.2, 0, .3, .6]) { scrollTo(0, t + innerHeight * f); %s
      const b = box.getBoundingClientRect(); pos.push(els.map(e => { const a = e.getBoundingClientRect(); return [a.left - b.left, a.top - b.top, a.width].map(v => v.toFixed(1)).join() + getComputedStyle(e).opacity; }).join('|')); }
    if (els.length < 10) bad.push(id + ' 没查到元素'); if (new Set(pos).size > 1) bad.push(id + ' 有元素在动'); if (els.some(e => getComputedStyle(e).opacity !== '1')) bad.push(id + ' 有隐藏元素');
    if (s.getAnimations({ subtree: true }).length) bad.push(id + ' 还有动画'); if (s.hasAttribute('data-pin')) bad.push(id + ' 还钉住'); }
  scrollTo(0, 0); return bad; }""" % RAF
PHONE = """async () => { const bad = [], hs = [...document.querySelectorAll('.k-home')]; if (hs.length !== 6) bad.push('样机数量 ' + hs.length);
  for (const s of hs) { const i = s.querySelector('.ph img'); if (s.querySelectorAll('.ph img').length !== 1 || s.hasAttribute('data-pin')) bad.push(s.id); i.loading = 'eager'; await i.decode();
    const t = s.getBoundingClientRect().top + scrollY; scrollTo(0, t); %s const a = i.getBoundingClientRect(), p = s.querySelector('.pp').getBoundingClientRect();
    if (a.top < p.top || a.bottom > p.bottom + 1) bad.push(s.id + ' 样机超出底板'); } return bad; }""" % RAF
OUTSIDE = """async () => { const bad = [];      // 有文字的元素不能跑出屏幕左右两侧（横滑分栏、对照长图除外）
  for (const s of document.querySelectorAll('.sl')) { scrollTo(0, s.getBoundingClientRect().top + scrollY); %s
    for (const e of s.querySelectorAll('*')) { if (e.closest('.cols,.win') || ![...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) continue;
      const a = e.getBoundingClientRect(); if (!a.width || a.left < -1 || a.right > innerWidth + 1) bad.push(s.id + ' ' + e.textContent.trim().slice(0, 12)); } }
  for (const s of document.querySelectorAll('.sl')) { const f = s.querySelector('.ft'); f.scrollIntoView({ block: 'end' }); await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
    if (s.classList.contains('k-vs')) continue; const b = f.getBoundingClientRect();              // 页脚不能压到文字（对照页的长图本来就从页脚下面穿过）
    for (const e of s.querySelectorAll('*')) { if (f.contains(e) || e.closest('.cols') || ![...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) continue;
      const a = e.getBoundingClientRect(); if (a.width && a.bottom > b.top + 2 && a.top < b.bottom - 2) bad.push(s.id + ' 页脚压字：' + e.textContent.trim().slice(0, 12)); } }
  for (const i of document.querySelectorAll('.qr')) { const a = i.getBoundingClientRect(); if (a.left < 0 || a.right > innerWidth) bad.push('二维码'); } return bad; }""" % RAF
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/chromium')
        for name, dpr, kw in (('桌面', 1, dict(viewport=dict(width=1440, height=780))), ('手机', 3, dict(viewport=dict(width=390, height=844), device_scale_factor=3, is_mobile=True, has_touch=True))):
            pg = await b.new_page(**kw); errs = []
            pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('response', lambda r: errs.append(r.url) if r.status >= 400 and 'favicon' not in r.url else None)
            await pg.goto(sys.argv[1])
            r = await pg.evaluate(STILL); assert r == [], r; r = await pg.evaluate(PHONE); assert r == [], r; r = await pg.evaluate(OUTSIDE); assert r == [], r; print(name, '封面封底静止 ✓ 六个样机固定首屏 ✓ 文字都在屏幕内 ✓')
            await pg.evaluate('document.querySelector("#ua-618").scrollIntoView()'); await pg.click('#ua-618 .pg')
            assert await pg.evaluate('document.querySelector(".toc").open') and await pg.evaluate('document.querySelector(".toc [aria-current]").hash') == '#ua-618'
            await pg.keyboard.press('Escape'); assert not await pg.evaluate('document.querySelector(".toc").open')
            await pg.click('#ua-618 .pg'); await pg.click('.toc a[href="#kv-2"]')
            await pg.wait_for_function('Math.abs(document.querySelector("#kv-2").getBoundingClientRect().top)<2 && !document.querySelector(".veil.on")')
            tr = await pg.evaluate('''async () => { const s = document.querySelector("#versus"), t = s.getBoundingClientRect().top + scrollY, o = []; for (const f of [0, .5, 1]) { scrollTo(0, t + (s.offsetHeight - innerHeight) * f); %s
              o.push([...s.querySelectorAll(".scr")].map(e => Math.round(new DOMMatrix(getComputedStyle(e).transform).f))); }
              const d = [...s.querySelectorAll(".win")].map(w => { const a = w.getBoundingClientRect(), c = w.querySelector(".scr"), b = c.getBoundingClientRect(); return Math.round(b.top + +c.style.getPropertyValue("--sh") * b.width / +c.style.getPropertyValue("--sw") - a.bottom); });
              return [o, d]; }''' % RAF)
            print(name, '目录、跳转、Esc ✓ 对照滚动', tr[0], '到底误差 px', tr[1]); assert tr[0][0] == [0, 0] and tr[0][1][0] < 0 and tr[0][2][1] < tr[0][1][1] and all(abs(x) <= 6 for x in tr[1]), tr
            z = await pg.evaluate('''async d => { const o = {}; for (const i of document.querySelectorAll(".k-over .photo img,.k-cover img,.k-home .ph img,.k-kv img")) { i.loading = "eager"; await i.decode(); const w = i.offsetWidth, h = i.offsetHeight; o[i.src.split("/").pop().split(".")[0]] = +(Math.max(w / i.naturalWidth, h / i.naturalHeight) * d).toFixed(2); } return o; }''', dpr)
            print(name, '放大倍数', z); big = {k: v for k, v in z.items() if v > 1.12 and k not in ('kv-lego', 'kv-versace')}; assert not big, big   # 这两张 Figma 原图只有 584 宽
            assert not errs, errs; await pg.close()
        await b.close()
asyncio.run(main())

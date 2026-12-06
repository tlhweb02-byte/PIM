# 把含位图的图层组截成 WebP（2 倍），手机屏长图整张截取；输出 build/units.json
import json, os, io, asyncio
from PIL import Image
from playwright.async_api import async_playwright

CLASSIFY = r'''
() => {
  const units = []; let k = 0;
  const hasText = el => [...el.querySelectorAll('p,div')].some(x => [...x.childNodes].some(n => n.nodeType===3 && n.textContent.trim()))
                        || [...el.childNodes].some(n => n.nodeType===3 && n.textContent.trim());
  function walk(el, n) {
    for (const c of [...el.children]) {
      const imgs = c.tagName==='IMG' ? [c] : [...c.querySelectorAll('img')];
      if (!imgs.length) continue;
      if (imgs.every(i => i.getAttribute('src').endsWith('.svg'))) continue;
      const name = c.dataset.name || '';
      if (name === '首页楼层展示' || hasText(c)) { walk(c, n); continue; }
      const id = `s${n}-${++k}`;
      c.dataset.unit = id;
      const u = {id, n, node: c.dataset.nodeId, name, type: name==='首页画面 · 剪贴组' ? 'screen' : 'img'};
      if (u.type === 'screen') {
        const layer = [...c.children].find(x => x.querySelector('img') || x.tagName==='IMG');
        layer.dataset.layer = id;
        u.layer = {left: layer.style.left, top: layer.style.top, width: layer.style.width, height: layer.style.height};
      }
      units.push(u);
    }
  }
  for (const st of document.querySelectorAll('.stage')) { k = 0; walk(st, st.dataset.n); }
  return units;
}'''

async def main():
    os.makedirs('build/img', exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/chromium')
        pg = await b.new_page(viewport={'width':1920,'height':1200}, device_scale_factor=2)
        await pg.goto('file://' + os.path.abspath('build/full.html'))
        await pg.wait_for_load_state('networkidle')
        units = await pg.evaluate(CLASSIFY)
        await pg.add_style_tag(content='''
          body.cap *{visibility:hidden!important} body.cap .stage{background:transparent!important}
          body.cap .on, body.cap .on *{visibility:visible!important}
          body.cap .open{overflow:visible!important}''')
        for u in units:
            sel = f'[data-layer="{u["id"]}"]' if u['type']=='screen' else f'[data-unit="{u["id"]}"]'
            await pg.evaluate('''([sel, scr]) => {
               document.body.classList.add('cap');
               document.querySelectorAll('.on,.open').forEach(e=>e.classList.remove('on','open'));
               const el = document.querySelector(sel); el.classList.add('on');
               if (scr) { let a = el.parentElement; while (a) { a.classList.add('open'); a = a.parentElement; } }
            }''', [sel, u['type']=='screen'])
            png = await pg.locator(sel).screenshot(omit_background=True, animations='disabled')
            im = Image.open(io.BytesIO(png))
            alpha = im.mode == 'RGBA' and im.getchannel('A').getextrema()[0] < 255
            if not alpha: im = im.convert('RGB')
            out = f'build/img/{u["id"]}.webp'
            im.save(out, 'WEBP', quality=80, method=6)
            u.update(w=im.width, h=im.height, alpha=alpha, kb=os.path.getsize(out)//1024)
            print(u['id'], u['name'], u['type'], im.size, 'alpha' if alpha else '', u['kb'], 'KB')
        json.dump(units, open('build/units.json','w'), ensure_ascii=False, indent=1)
        await b.close()
asyncio.run(main())

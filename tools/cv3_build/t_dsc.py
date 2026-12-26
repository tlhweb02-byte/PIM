# DESCENTE 板块：python -X utf8 t_dsc.py <d|m|nojs>   看大图、横移、悬停、索引和底栏跳转；截图存到 shots/dsc/
import sys
from playwright.sync_api import sync_playwright
from lib import serve
w=sys.argv[1];M=w=='m';U=serve();er=[]
with sync_playwright() as p:
    b=p.chromium.launch(channel='msedge');c=b.new_context(viewport=dict(width=390,height=844) if M else dict(width=1440,height=900),is_mobile=M,has_touch=M,device_scale_factor=2 if M else 1,java_script_enabled=w!='nojs')
    g=c.new_page();g.on('pageerror',lambda e:er.append(str(e)));g.goto(U);g.wait_for_load_state('load');g.wait_for_timeout(800)
    if w=='nojs':
        g.screenshot(path='shots/dsc/x_nojs.png',full_page=False)
        for s in ('.ds-top','.ds-ski','.ds-at','.ds-end'): g.locator(s).scroll_into_view_if_needed();g.wait_for_timeout(700);g.locator(s).screenshot(path=f'shots/dsc/x_nojs{s}.png')
        print('nojs 图',g.locator('.ds-at img').count());b.close();sys.exit()
    ev=g.evaluate;at=lambda i:ev("i=>Math.round((document.getElementById(i).classList.contains('brand')?document.getElementById(i).parentElement:document.getElementById(i)).getBoundingClientRect().top)",i)
    ev("document.querySelector('#dock a[href=\"#cv\"]').click()");g.wait_for_timeout(2500);g.screenshot(path=f'shots/dsc/x_{w}_cv.png');print('简介',ev("document.querySelector('.jobs li p').textContent.slice(0,24)"))
    ev("document.querySelector('#dock a[href=\"#index\"]').click()");g.wait_for_timeout(3500);g.screenshot(path=f'shots/dsc/x_{w}_index.png')
    e=g.locator('.icard.k-sport');e.tap() if M else e.click();g.wait_for_timeout(3200);print('索引卡 → sport',at('sport'),'底栏选中',ev("document.querySelector('#dock a.on').textContent"));g.screenshot(path=f'shots/dsc/x_{w}_cover.png')
    ev("location.hash='#arena'");g.wait_for_timeout(1500);print('#arena 旧链接 →',at('arena'),'底栏',ev("document.querySelector('#dock a.on').textContent"))
    for q,n in (('dsc_v',3),('dsc_p',5),('dsc_s',6),('dsc_at',9),('dsc_c',8),('dsc_k',5)):
        l=g.locator(f'[data-lb="{q}"]').nth(1);l.scroll_into_view_if_needed();g.wait_for_timeout(1500);y=ev('scrollY');l.tap() if M else l.click();g.wait_for_timeout(900)
        r=ev(r"()=>{const d=document.querySelector('dialog[open]'),i=d&&[...d.querySelectorAll('img')].find(x=>x.getAttribute('src'));return [!!d,(d?.innerText.match(/\d+ \/ \d+/)||[])[0],i&&i.naturalWidth,i&&i.currentSrc.split('/').pop().split('?')[0]]}")
        if q in('dsc_p','dsc_at'): g.screenshot(path=f'shots/dsc/x_{w}_lb_{q}.png')
        g.keyboard.press('Escape');g.wait_for_timeout(700);print('大图',q,r,'对' if r[1]==f'2 / {n}' else '不对','关闭后开着',ev("!!document.querySelector('dialog[open]')"),'位置变化',ev('scrollY')-y)
    if not M:
        for s in ('.ds-ski .tp-pages','.ds-end .tp-row>:first-child .tp-pages','.ds-end .tp-row>:last-child .tp-pages'):
            t=ev("s=>document.querySelector(s).getBoundingClientRect().top+scrollY",s);o=[]
            for k in (.95,.5,.1): ev("y=>scrollTo({top:y,behavior:'instant'})",t-900*k);g.wait_for_timeout(1300);o.append(ev("s=>{const e=document.querySelector(s);return [Math.round(e.scrollLeft),e.scrollWidth-e.clientWidth]}",s))
            print('横移',s,o)
        for s in ('.ds-top .ds-p:nth-child(5) .tp-pg','.ds-ski .ds-p:nth-child(5) .tp-pg','.ds-ap .tp-pg','.ds-end .ds-p.g .tp-pg'):
            l=g.locator(s).first;l.scroll_into_view_if_needed();g.wait_for_timeout(1200);l.hover();g.wait_for_timeout(5400);print('悬停',s,'图底边离框底',l.evaluate("e=>[Math.round(e.querySelector('img').getBoundingClientRect().bottom-e.getBoundingClientRect().bottom),getComputedStyle(e.querySelector('img')).translate]"));g.mouse.move(5,5)
    print(w,'报错',er);b.close()

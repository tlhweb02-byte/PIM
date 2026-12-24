# 手机交互：python t_touch.py <light|dark>。横滑联动、页码、看大图开合、底栏跳转
import sys
from playwright.sync_api import sync_playwright
from lib import serve
U=serve();th=sys.argv[1]
with sync_playwright() as p:
    b=p.chromium.launch(channel='msedge');er=[]
    c=b.new_context(viewport=dict(width=390,height=844),is_mobile=True,has_touch=True,device_scale_factor=2)
    c.add_init_script(f"try{{localStorage.setItem('rako_theme','{th}')}}catch(e){{}}")
    pg=c.new_page();pg.on('pageerror',lambda e:er.append(str(e)));pg.on('requestfailed',lambda r:er.append(r.url));pg.on('console',lambda m:er.append(m.text) if m.type=='error' else None)
    pg.goto(U);pg.wait_for_timeout(900)
    pg.evaluate("document.querySelector('#dock a[href=\"#nike\"]').click()");pg.wait_for_timeout(1900)
    print('nav',pg.evaluate("[Math.round(document.querySelector('#nike').parentElement.getBoundingClientRect().top),document.querySelector('#dock .on')?.textContent]"))
    st="""()=>[...document.querySelectorAll('.nk-row,.nkp-row,.nk-tps,.tp-pages')].map(r=>({c:r.className,sw:r.scrollWidth,cw:r.clientWidth,x:Math.round(r.scrollLeft),snap:getComputedStyle(r).scrollSnapType,dots:r.parentElement.querySelectorAll('.swipe i').length,on:[...r.querySelectorAll('.on')].length}))"""
    print(pg.evaluate(st))
    for s in ('.nk-row','.nkp-row','.nk-tps','#tumi .tp-pages','.ugr .tp-pages'):
        for f in (.5,1):
            pg.evaluate("([s,f])=>{const r=document.querySelector(s);scrollTo({top:r.getBoundingClientRect().top+scrollY-160,behavior:'instant'});r.scrollTo({left:(r.scrollWidth-r.clientWidth)*f,behavior:'smooth'})}",[s,f]);pg.wait_for_timeout(1400)
            print(s,f,pg.evaluate("""s=>{const r=document.querySelector(s),W=innerWidth,q=r.getBoundingClientRect(),sw=r.parentElement.querySelector('.swipe')||r.nextElementSibling;const pt=document.querySelector('.nk-days,.nk-node .on');return {x:Math.round(r.scrollLeft),vis:[...r.children].filter(e=>{const t=e.getBoundingClientRect();return t.left<W-20&&t.right>20}).length,swipe:sw&&sw.className+' '+(sw.getAttribute('aria-label')||sw.textContent).slice(0,20),em:sw&&sw.querySelector('em')?getComputedStyle(sw.querySelector('em')).transform:''}}""",s))
            pg.screenshot(path=f"shots/t{th[0]}_{s[1:].replace(' ','').replace('.','')}{int(f*2)}.png")
    # 楼层看大图
    pg.evaluate("scrollTo({top:document.querySelector('.nk-fl li:nth-child(4) figure').getBoundingClientRect().top+scrollY-200,behavior:'instant'})");pg.wait_for_timeout(1500)
    y=pg.evaluate('scrollY');pg.tap('.nk-fl li:nth-child(4) figure button');pg.wait_for_timeout(1000)
    print('lb',pg.evaluate("[document.querySelector('#lb').open,document.querySelector('.cnt').textContent,document.querySelector('.lbs img').getBoundingClientRect().toJSON()]"));pg.screenshot(path=f'shots/t{th[0]}_lb.png')
    pg.keyboard.press('Escape');pg.wait_for_timeout(800);print('closed',pg.evaluate("document.querySelector('#lb').open"),pg.evaluate('scrollY')-y)
    # 点击区
    print('小于44的点击区',pg.evaluate("[...document.querySelectorAll('.chapter:has(#nike) :is(button,a)')].map(e=>[e.className+e.textContent.slice(0,8),e.getBoundingClientRect()]).filter(x=>x[1].width&&(x[1].height<43.5||x[1].width<43.5)).map(x=>x[0]+' '+Math.round(x[1].width)+'x'+Math.round(x[1].height)).slice(0,6)"),'小于12的字',pg.evaluate("[...new Set([...document.querySelectorAll('.chapter:has(#nike) *')].filter(e=>[...e.childNodes].some(n=>n.nodeType==3&&n.textContent.trim())&&e.getBoundingClientRect().width&&parseFloat(getComputedStyle(e).fontSize)<11.9).map(e=>e.parentElement.className+'|'+e.textContent.slice(0,10)+'|'+getComputedStyle(e).fontSize))].slice(0,8)"))
    print(th,'errs',er[:5]);b.close()

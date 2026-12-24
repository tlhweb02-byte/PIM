# 截某个元素附近的整屏：python -X utf8 shot3.py <输出前缀> <d|l|w|m|s> <light|dark> <选择器[@偏移屏数]> ...
import sys
from playwright.sync_api import sync_playwright
from lib import serve
out,mode,theme=sys.argv[1:4];U=serve()
V=dict(d=(1920,1200),l=(1440,900),w=(2560,1080),n=(960,900),h=(1440,780),m=(390,844),s=(360,640))[mode];T=mode in 'ms'
with sync_playwright() as p:
    b=p.chromium.launch(channel='msedge');c=b.new_context(viewport=dict(width=V[0],height=V[1]),is_mobile=T,has_touch=T,device_scale_factor=2 if T else 1)
    c.add_init_script(f"try{{localStorage.setItem('rako_theme','{theme}')}}catch(e){{}}")
    pg=c.new_page();er=[];pg.on('pageerror',lambda e:er.append(str(e)));pg.goto(U);pg.wait_for_timeout(700)
    for k,a in enumerate(sys.argv[4:]):
        s,_,o=a.partition('@')
        y=pg.evaluate("([s,o])=>{const e=document.querySelector(s),r=e.getBoundingClientRect();(e.closest('.chapter')||e).querySelectorAll('img').forEach(x=>x.loading='eager');return r.top+scrollY+o*innerHeight}",[s,float(o or 0)])
        for q in (.5,.2,0): pg.evaluate("(y)=>scrollTo({top:y,behavior:'instant'})",y-V[1]*q);pg.wait_for_timeout(260)
        pg.wait_for_timeout(1500);pg.screenshot(path=f'{out}_{k}.png')
    print('页面报错',er);b.close()

# python shot.py <模式 d|l|w|n|m|s> <浅深 light|dark> <输出前缀> [calm]：本地起服务，逐个滚动位置截图，汇报报错和溢出
import sys,functools,threading,http.server
from pathlib import Path
from playwright.sync_api import sync_playwright
mode,theme,pre=sys.argv[1:4];calm='calm' in sys.argv
from lib import serve
U=serve()
V=dict(d=(1920,1200),l=(1440,780),m=(390,844),w=(2560,1080),n=(960,900),s=(360,640))[mode]
with sync_playwright() as p:
    b=p.chromium.launch(channel='msedge')
    c=b.new_context(viewport=dict(width=V[0],height=V[1]),is_mobile=mode in 'ms',has_touch=mode in 'ms',device_scale_factor=2 if mode in 'ms' else 1,reduced_motion='reduce' if calm else 'no-preference')
    c.add_init_script(f"try{{localStorage.setItem('rako_theme','{theme}')}}catch(e){{}}")
    pg=c.new_page();errs=[]
    pg.on('console',lambda m:errs.append(m.text) if m.type in('error','warning') else None);pg.on('pageerror',lambda e:errs.append('ERR '+str(e)));pg.on('requestfailed',lambda r:errs.append('FAIL '+r.url));pg.on('response',lambda r:errs.append(f'{r.status} {r.url}') if r.status>=400 else None)
    pg.goto(U);pg.wait_for_timeout(1800);pg.screenshot(path=f'shots/{pre}_00cover.png')
    J="""(t)=>{const e=document.querySelector(t[0]);const r=e.getBoundingClientRect();const st=e.querySelector('.nk-stage')||e;const run=t[2]==='pin'?r.height-st.offsetHeight:0;const off=t[2]==='pin'?Math.min(0,innerHeight-st.offsetHeight):(t[3]||0);scrollTo({top:r.top+scrollY-off+run*t[1],behavior:'instant'})}"""
    pg.evaluate("document.querySelectorAll('.chapter .nk-top img,#nike img,.nk-guide img,.gal img').forEach(i=>i.loading='eager')")
    only=[a[5:] for a in sys.argv if a.startswith("only=")];pts=[("01index",('#index',0,'')),('02cover',('.chapter:has(#nike)',0,'')),('03gal',('.chapter:has(#nike) .sec',0,'',60))]
    if mode not in 'ms': pts+=[(f'1{i}phase',('.nk-guide',q,'pin')) for i,q in enumerate((.1,.5,.9))]+[('20nodes',('.nk-nodes',0,'',0)),('21nodes',('.nk-nodes',0,'',-V[1]*.18))]+[(f'3{i}show',('.nk-show',q,'pin')) for i,q in enumerate((0,.5,1))]+[(f'4{i}floor',('.nk-floors',(i+.5)/7,'pin')) for i in range(7)]+[('50rules',('.nk-rules',0,'',0)),('51next',('#arena',0,'',300))]
    else: pts+=[('04gal',('.nk-guide',0,'',300)),('10phase',('.nk-guide',0,'',0)),('11phase',('.nk-ph li:nth-child(2)',0,'',60)),('20nodes',('.nk-nodes',0,'',0)),('30show',('.nk-show',0,'',0)),('40floor',('.nk-floors',0,'',0)),('41floor',('.nk-fl li:nth-child(3)',0,'',60)),('42floor',('.nk-fl li:nth-child(6)',0,'',60)),('50rules',('.nk-rules',0,'',0)),('51rules',('.nk-rules li:nth-child(2)',0,'',60))]
    if only:pts=[x for x in pts if any(x[0].startswith(k) for k in only[0].split(","))]
    for n,t in pts:
        pg.evaluate(J,list(t));pg.wait_for_timeout(1500);pg.screenshot(path=f'shots/{pre}_{n}.png')
    print(pre,'overflow',pg.evaluate("document.documentElement.scrollWidth-innerWidth"),'errs',errs[:8])
    print(pg.evaluate("""()=>{const W=innerWidth,out=[];document.querySelectorAll('.chapter:has(#nike) *').forEach(e=>{if(e.closest('.nk-row,.nkp-row,.nk-ruler,.dm,.brand-bg'))return;const r=e.getBoundingClientRect();if(r.width&&(r.right>W+1||r.left<-1))out.push(e.tagName+'.'+e.className+' '+Math.round(r.left)+'~'+Math.round(r.right))});return out.slice(0,8)}"""))
    b.close()

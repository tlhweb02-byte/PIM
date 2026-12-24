# 桌面交互：滚动推进、点阶段/楼层、看大图开合、导航跳转、减少动态效果、滚动帧率
import sys
from playwright.sync_api import sync_playwright
from lib import serve
U=serve();w=sys.argv[1]
with sync_playwright() as p:
    b=p.chromium.launch(channel='msedge');er=[]
    def new(**k):
        c=b.new_context(**k);pg=c.new_page();pg.set_default_timeout(8000);pg.on('requestfailed',lambda r:er.append(r.url));pg.on('pageerror',lambda e:er.append(str(e)));pg.on('console',lambda m:er.append(m.text) if m.type=='error' else None);return pg
    on="[...document.querySelectorAll('%s')].findIndex(e=>e.classList.contains('on'))"
    if w=='click':
        pg=new(viewport=dict(width=1440,height=900));pg.goto(U);pg.wait_for_timeout(600)
        for a in ('nike','ugg','lux','ai','arena','nike'):
            pg.mouse.move(700,890) ;pg.evaluate(f"document.querySelector('#dock a[href=\"#{a}\"]').click()");pg.wait_for_timeout(1700)
            print('nav',a,pg.evaluate(f"[Math.round(document.querySelector('#{a}').parentElement.getBoundingClientRect().top),document.querySelector('#dock .on').textContent]"))
        pg.evaluate("scrollTo({top:document.querySelector('.nk-guide').getBoundingClientRect().top+scrollY,behavior:'instant'})");pg.wait_for_timeout(900)
        for k in (2,0,1):
            pg.click(f'.nk-ph li:nth-child({k+1}) button');pg.wait_for_timeout(1300);print('phase',k,pg.evaluate(on%'.nk-ph li'))
        pg.evaluate("scrollTo({top:document.querySelector('.nk-floors').getBoundingClientRect().top+scrollY,behavior:'instant'})");pg.wait_for_timeout(900)
        for k in (4,1,6,3):
            pg.click(f'.nk-fl li:nth-child({k+1})>button');pg.wait_for_timeout(1700)
            print('floor',k,pg.evaluate(on%'.nk-fl li'),pg.evaluate("""()=>{const s=document.querySelector('.spot').getBoundingClientRect(),n=document.querySelector('.nk-dev .nks').getBoundingClientRect(),t=document.querySelector('.nk-pt').getBoundingClientRect(),f=[...document.querySelectorAll('.nk-fl figure')].filter(x=>getComputedStyle(x).visibility=='visible');return {spotIn:s.top>=n.top-1&&s.bottom<=n.bottom+1,ptMid:Math.round(t.top+t.height/2-(s.top+s.bottom)/2),figs:f.length,figBox:f.map(x=>{const r=x.getBoundingClientRect();return [Math.round(r.left),Math.round(r.top),Math.round(r.right),Math.round(r.bottom)]})}}"""))
        y0=pg.evaluate('scrollY');pg.click('.nk-fl .on figure button');pg.wait_for_timeout(900);print('lb',pg.evaluate("[document.querySelector('#lb').open,document.querySelector('.cnt').textContent,document.querySelector('.lbs img').getAttribute('src')]"));pg.screenshot(path='shots/a_lb.png')
        pg.keyboard.press('ArrowRight');pg.wait_for_timeout(700);print(pg.evaluate("document.querySelector('.cnt').textContent"));pg.keyboard.press('Escape');pg.wait_for_timeout(700);print('closed',pg.evaluate("document.querySelector('#lb').open"),pg.evaluate('scrollY')-y0, pg.evaluate("document.querySelectorAll('.nk-fl img[style*=hidden]').length"))
    if w in ('new1','new2'):
        # 新加的内容：配饰三栏入口、横移图带、五列页面联动横移、比例墙和模板看大图
        pg=new(viewport=dict(width=1440,height=900));pg.goto(U);pg.wait_for_timeout(700)
        GO="([s,o])=>{const e=document.querySelector(s);e.closest('.chapter').querySelectorAll('img').forEach(i=>i.loading='eager');scrollTo({top:e.getBoundingClientRect().top+scrollY+o,behavior:'instant'})}"
        def lb(sel,name):
            y=pg.evaluate('scrollY');q=pg.evaluate("s=>{const r=document.querySelector(s).getBoundingClientRect(),c=(a,b,m)=>(Math.max(a,8)+Math.min(b,m-8))/2;return [c(r.left,r.right,innerWidth),c(r.top,r.bottom,innerHeight-80)]}",sel);pg.mouse.click(*q);pg.wait_for_timeout(900);o=pg.evaluate("[document.querySelector('#lb').open,document.querySelector('.cnt').textContent]");pg.screenshot(path=f'shots/nw_{name}.png');pg.keyboard.press('ArrowRight');pg.wait_for_timeout(600);r=pg.evaluate("document.querySelector('.cnt').textContent");pg.keyboard.press('Escape');pg.wait_for_timeout(900);print('大图',name,o,'→',r,'关闭',not pg.evaluate("document.querySelector('#lb').open"),'位置变化',pg.evaluate('scrollY')-y,'残留隐藏',pg.evaluate("[...document.querySelectorAll('img')].filter(i=>i.style.visibility=='hidden').length"))
        for k,a in enumerate(('tumi','rayban','oakley') if w=='new1' else ()):
            pg.evaluate("document.querySelector('.lx').parentElement.scrollIntoView({behavior:'instant'})");pg.wait_for_timeout(700);pg.click(f'.lx-i.{a} .lx-go',position=dict(x=200,y=300));pg.wait_for_timeout(1700);print('配饰入口',a,pg.evaluate(f"[Math.round(document.querySelector('#{a}').getBoundingClientRect().top),document.querySelector('#dock .on').textContent]"))
        if w=='new1':
          pg.evaluate(GO,['.lx-s',-200]);pg.mouse.move(720,30);pg.wait_for_timeout(900);x=pg.evaluate("document.querySelector('.lx-s .strip').scrollLeft");pg.wait_for_timeout(1500);print('图带自动横移',round(pg.evaluate("document.querySelector('.lx-s .strip').scrollLeft")-x));lb('.lx-s .strip li:nth-child(3) .plain','strip')
        for s in ('#tumi','#oakley','.ugr') if w=='new1' else ():
            L=[]
            for o in (-700,-300,100):pg.evaluate(GO,[s,o]);pg.wait_for_timeout(700);L.append(pg.evaluate("s=>{const e=document.querySelector(s),p=(e.matches('[data-pan]')?e:e.querySelector('[data-pan]')||e.closest('section').querySelector('[data-pan]'));return [Math.round(p.scrollLeft),p.scrollWidth-p.clientWidth]}",s))
            print('五列横移',s,L)
        if w=='new1':
          pg.evaluate("document.querySelector('.index a[href=\"#lux\"]').scrollIntoView({block:'center',behavior:'instant'})");pg.wait_for_timeout(1500);pg.click('.index a[href="#lux"]');pg.wait_for_timeout(2400);print('索引→配饰',round(pg.evaluate("document.querySelector('#lux').getBoundingClientRect().top")));print(w,'errs',er[:5]);b.close();sys.exit()
        pg.evaluate(GO,['#tumi',-60]);pg.wait_for_timeout(1500);lb('#tumi .tp-pg:nth-child(3)','page');lb('#tumi .tp-l','long')
        pg.evaluate("()=>{const d=HTMLImageElement.prototype.decode;HTMLImageElement.prototype.decode=function(){return /c31_\\d\\.webp/.test(this.src)&&!this.isConnected?new Promise(r=>setTimeout(r,1200)).then(()=>d.call(this)):d.call(this)}}")
        B="(()=>{const b=document.querySelector('.lbs img'),r=b.getBoundingClientRect();return [b.naturalWidth,(b.getAttribute('src')||'').split('/').pop().split('?')[0],[r.left,r.top,r.width,r.height].map(Math.round).join(' ')]})()"
        pg.click('#tumi .tp-l:nth-child(2)');pg.wait_for_timeout(700);a=pg.evaluate(B);pg.wait_for_timeout(1300);z=pg.evaluate(B);print('长图先小后大',a,'→',z,'位置大小不变',a[2]==z[2]);pg.keyboard.press('Escape');pg.wait_for_timeout(700)
        pg.click('#tumi .tp-l:nth-child(3)');pg.wait_for_timeout(450);pg.keyboard.press('Escape');pg.wait_for_timeout(1500);print('没换完就关掉',pg.evaluate("[document.querySelector('#lb').open,document.querySelector('.lbs img').getAttribute('src'),[...document.images].filter(i=>i.style.visibility=='hidden').length]"))
        pg.evaluate(GO,['.cf',0]);pg.wait_for_timeout(1500);lb('.cf .tp-l','campaign')
        pg.evaluate(GO,['.nk-ra',0]);pg.wait_for_timeout(2600);print('比例墙裁切',pg.evaluate("[...document.querySelectorAll('.ra button')].map(e=>getComputedStyle(e).clipPath)")[0:2]);lb('.ra li:nth-child(4) button','ra')
        pg.evaluate(GO,['.nk-tpl',0]);pg.wait_for_timeout(1500);lb('.nk-tp:nth-child(2) button','tpl')
        pg.evaluate(GO,['.nk-lay',0]);pg.wait_for_timeout(2500);pg.mouse.move(500,300);pg.wait_for_timeout(900);print('暗场光圈',pg.evaluate("[getComputedStyle(document.querySelector('.nk-lay')).getPropertyValue('--mx'),getComputedStyle(document.querySelector('.nk-lay'),'::after').opacity,getComputedStyle(document.querySelector('.nk-lay picture'),'::after').opacity]"));pg.screenshot(path='shots/nw_lay.png')
    if w=='wheel':
        pg=new(viewport=dict(width=1440,height=900));pg.goto(U+'#nike');pg.wait_for_timeout(1500);pg.mouse.move(700,450)
        pg.evaluate("""()=>{window.F=[];let l=performance.now();const t=n=>{F.push(n-l);l=n;requestAnimationFrame(t)};requestAnimationFrame(t);window.S=[];setInterval(()=>S.push([Math.round(scrollY),document.querySelector('.nk-days i b').textContent,%s,%s]),700)}"""%(on%'.nk-ph li',on%'.nk-fl li'))
        end=pg.evaluate("document.querySelector('#ugg').parentElement.getBoundingClientRect().top+scrollY");n=0
        while pg.evaluate('scrollY')<end-50 and n<170: pg.mouse.wheel(0,120);pg.wait_for_timeout(45);n+=1
        F=sorted(pg.evaluate('F'));print('frames',len(F),'median',round(F[len(F)//2],1),'p95',round(F[int(len(F)*.95)],1),'max',round(F[-1],1));print(pg.evaluate('S'))
        print('未出现',pg.evaluate("[...document.querySelectorAll('.chapter:has(#nike) :is(.rv,.wipe,.clip)')].filter(e=>!e.classList.contains('in')).map(e=>e.className+e.textContent.slice(0,12))"))
    if w=='calm':
        pg=new(viewport=dict(width=1440,height=900),reduced_motion='reduce');pg.goto(U+'#nike');pg.wait_for_timeout(1000)
        for s,q in (('.nk-guide',.5),('.nk-show',.5),('.nk-floors',.5)):
            pg.evaluate("([s,q])=>{const e=document.querySelector(s),r=e.getBoundingClientRect(),h=e.querySelector('.nk-stage').offsetHeight;scrollTo({top:r.top+scrollY+(r.height-h)*q,behavior:'instant'})}",[s,q]);pg.wait_for_timeout(500);pg.screenshot(path=f'shots/c_{s[4:]}.png')
        pg.click('.nk-fl li:nth-child(2)>button');pg.wait_for_timeout(300);print('calm floor',pg.evaluate(on%'.nk-fl li'))
    if w=='nojs':
        c=b.new_context(viewport=dict(width=1440,height=900),java_script_enabled=False);pg=c.new_page();pg.goto(U);pg.wait_for_timeout(500);pg.locator('.nk-guide').scroll_into_view_if_needed();pg.wait_for_timeout(900);pg.locator('.nk-guide').screenshot(path='shots/n_guide.png');pg.evaluate("document.querySelectorAll('.nk-floors img').forEach(i=>i.loading='eager')") if 0 else None;pg.locator('.nk-fl li:nth-child(7)').scroll_into_view_if_needed();pg.wait_for_timeout(600);pg.locator('.nk-floors').screenshot(path='shots/n_floors.png');pg.locator('.nk-show').screenshot(path='shots/n_show.png')
    print(w,'errs',er[:5]);b.close()

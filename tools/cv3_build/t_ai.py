# AI 章节交互检查：python t_ai.py <click|wheel|calm|nojs|touch|font|size>
import sys
from playwright.sync_api import sync_playwright
from lib import serve
U=serve();w=sys.argv[1];er=[]
ON="s=>[...document.querySelectorAll(s)].findIndex(e=>e.classList.contains('on'))"
GO="([s,q])=>{const e=document.querySelector(s),r=e.getBoundingClientRect(),h=(e.querySelector('.nk-stage')||e).offsetHeight;scrollTo({top:r.top+scrollY+(r.height-h)*q,behavior:'instant'})}"
with sync_playwright() as p:
    b=p.chromium.launch(channel='msedge')
    def new(**k):
        c=b.new_context(**k);pg=c.new_page();pg.set_default_timeout(8000);pg.on('requestfailed',lambda r:er.append(r.url));pg.on('pageerror',lambda e:er.append(str(e)));pg.on('console',lambda m:er.append(m.text) if m.type=='error' else None);return pg
    D=dict(viewport=dict(width=1440,height=900))
    if w=='click1':
        pg=new(**D);pg.goto(U);pg.wait_for_timeout(700)
        top="document.querySelector('.chapter.ai').getBoundingClientRect().top"
        pg.evaluate("document.querySelector('#dock a[href=\"#ai\"]').click()");pg.wait_for_timeout(1900)
        print('底栏 AI',round(pg.evaluate(top)),pg.evaluate("document.querySelector('#dock .on').textContent"))
        pg.evaluate("document.querySelector('.icard.k-ai').scrollIntoView({block:'center',behavior:'instant'})");pg.wait_for_timeout(1500);pg.click('.icard.k-ai');pg.wait_for_timeout(1900);print('索引入口',round(pg.evaluate(top)))
        for k in (1,3,0):
            pg.evaluate(GO,['.ai-over',0]);pg.wait_for_timeout(1300);pg.click(f'.ai-four a:nth-child({k+1})',position=dict(x=60,y=60));pg.wait_for_timeout(2300);print('卡片→插件',k+1,'当前',pg.evaluate(ON,'.ai-art')+1)
        for k in (2,0,3,1):
            pg.click(f'.ai-nav li:nth-child({k+1}) button');pg.wait_for_timeout(1500);print('标签',k+1,'当前',pg.evaluate(ON,'.ai-art')+1,'可见',pg.evaluate("[...document.querySelectorAll('.ai-art')].filter(e=>getComputedStyle(e).visibility=='visible').length"),end=' | ')
        pg.wait_for_timeout(900);pg.click('.m2 .tb button:nth-of-type(3)');pg.wait_for_timeout(700);print('\n商品卡',pg.evaluate("[document.querySelector('.gd .on b').textContent,document.querySelectorAll('.gd .on').length]"))
        y=pg.evaluate('scrollY');pg.click('.ai-art.on .pn');pg.wait_for_timeout(900);print('大图',pg.evaluate("[document.querySelector('#lb').open,document.querySelector('.cnt').textContent]"));pg.screenshot(path='shots/ta_lb.png');pg.keyboard.press('Escape');pg.wait_for_timeout(700);print('关闭',pg.evaluate("document.querySelector('#lb').open"),pg.evaluate('scrollY')-y)
    if w=='click2':
        pg=new(**D);pg.goto(U);pg.wait_for_timeout(700);pg.evaluate("document.querySelectorAll('.ai img').forEach(i=>i.loading='eager')")
        pg.evaluate(GO,['.ai-flow',.1]);pg.wait_for_timeout(1500)
        for k in (3,5,1):pg.click(f'.ai-fl li:nth-child({k+1})>button');pg.wait_for_timeout(1500);print('步骤',k+1,'当前',pg.evaluate(ON,'.ai-fl li')+1,end=' | ')
        pg.click('.ai-fl .on .sc');pg.wait_for_timeout(1000);print('\n步骤大图',pg.evaluate("[document.querySelector('#lb').open,document.querySelector('.cnt').textContent]"));pg.screenshot(path='shots/ta_lb2.png');pg.keyboard.press('ArrowRight');pg.wait_for_timeout(700);print(pg.evaluate("document.querySelector('.cnt').textContent"));pg.keyboard.press('Escape');pg.wait_for_timeout(700)
        pg.evaluate("document.querySelector('.cmp').scrollIntoView({block:'center',behavior:'instant'})");pg.wait_for_timeout(5000);X="getComputedStyle(document.querySelector('.cmp')).getPropertyValue('--x')"
        print('演示后',pg.evaluate(X),end=' ');r=pg.evaluate("document.querySelector('.cmp').getBoundingClientRect().toJSON()")
        pg.mouse.move(r['x']+r['width']*.5,r['y']+90);pg.mouse.down();pg.mouse.move(r['x']+r['width']*.2,r['y']+90,steps=6);pg.mouse.up();print('拖到',pg.evaluate(X),end=' ');pg.mouse.move(r['x']+r['width']*.8,r['y']+90);print('松开后不跟',pg.evaluate(X),end=' ')
        pg.focus('.cmp input');pg.keyboard.press('ArrowRight');print('方向键',pg.evaluate(X))
        pg.click('.b5 a');pg.wait_for_timeout(2300);print('网页工具',round(pg.evaluate("document.querySelector('#more').getBoundingClientRect().top")))
    if w=='wheel':
        pg=new(**D);pg.goto(U+'#ai');pg.wait_for_timeout(1300);pg.mouse.move(700,450)
        pg.evaluate("""()=>{window.F=[];let l=performance.now();const t=n=>{F.push(n-l);l=n;requestAnimationFrame(t)};requestAnimationFrame(t);const on=%s;window.S=[];setInterval(()=>{const k=on('.ai-art')+'/'+on('.ai-fl li');if(S[S.length-1]!==k)S.push(k)},60)}"""%ON)
        end=pg.evaluate("document.querySelector('#sport').getBoundingClientRect().top+scrollY");n=0
        while pg.evaluate('scrollY')<end-50 and n<230: pg.mouse.wheel(0,120);pg.wait_for_timeout(45);n+=1
        F=sorted(pg.evaluate('F'));print('帧',len(F),'中位',round(F[len(F)//2],1),'p95',round(F[int(len(F)*.95)],1),'最长',round(F[-1],1));print('插件/步骤',pg.evaluate('S'))
        print('未出现',pg.evaluate("[...document.querySelectorAll('.ai :is(.rv,.wipe,.clip)')].filter(e=>!e.classList.contains('in')).map(e=>e.className+e.textContent.slice(0,12))"),'滚到',pg.evaluate('scrollY'),end)
    if w=='calm':
        pg=new(**D,reduced_motion='reduce');pg.goto(U+'#ai');pg.wait_for_timeout(1000)
        for i,(s,q) in enumerate((('.ai-plug',.1),('.ai-plug',.6),('.ai-flow',.7),('.ai-more',0))):pg.evaluate(GO,[s,q]);pg.wait_for_timeout(700);pg.screenshot(path=f'shots/tc_{i}.png')
        pg.evaluate(GO,['.ai-plug',.1]);pg.click('.ai-nav li:nth-child(4) button');pg.wait_for_timeout(400);print('减少动态：标签 4 →',pg.evaluate(ON,'.ai-art')+1,'持续动画',pg.evaluate("document.getAnimations().filter(a=>a.effect.target&&a.effect.target.closest&&a.effect.target.closest('.ai')&&a.playState=='running').length"))
    if w=='nojs':
        c=b.new_context(**D,java_script_enabled=False);pg=c.new_page();pg.goto(U);pg.wait_for_timeout(400)
        for i,s in enumerate(('.ai-plug','.ai-flow','.ai-more')):
            for q in ('article,.ai-fl li,.ai-ben :is(.b1,.b2,.b3,.b4,.b5)',):
                L=pg.locator(f'{s} :is({q})')
                for k in range(L.count()):L.nth(k).scroll_into_view_if_needed();pg.wait_for_timeout(120)
            pg.locator(s).screenshot(path=f'shots/tn_{i}.png')
    if w=='touch':
        pg=new(viewport=dict(width=390,height=844),is_mobile=True,has_touch=True,device_scale_factor=2);pg.goto(U);pg.wait_for_timeout(700)
        pg.evaluate("document.querySelector('#dock a[href=\"#ai\"]').click()");pg.wait_for_timeout(1900);print('底栏',round(pg.evaluate("document.querySelector('.chapter.ai').getBoundingClientRect().top")),pg.evaluate("document.querySelector('#dock .on')?.textContent"))
        print(pg.evaluate("""()=>[...document.querySelectorAll('.ai-four,.ai-fl')].map(r=>({c:r.className,sw:r.scrollWidth,cw:r.clientWidth,snap:getComputedStyle(r).scrollSnapType,dots:r.parentElement.querySelectorAll('.swipe i').length}))"""))
        for s in ('.ai-four','.ai-fl'):
            for f in (.42,1):
                pg.evaluate("([s,f])=>{const r=document.querySelector(s);scrollTo({top:r.getBoundingClientRect().top+scrollY-140,behavior:'instant'});r.scrollTo({left:(r.scrollWidth-r.clientWidth)*f,behavior:'smooth'})}",[s,f]);pg.wait_for_timeout(1300);pg.screenshot(path=f'shots/tt_{s[4:]}{int(f*2)}.png')
        pg.evaluate("s=>{const e=document.querySelector(s);scrollTo({top:e.getBoundingClientRect().top+scrollY-120,behavior:'instant'})}",'.ai-four');pg.evaluate("document.querySelector('.ai-four').scrollTo({left:0,behavior:'instant'})");pg.wait_for_timeout(900);pg.tap('.ai-four a:nth-child(1)',position=dict(x=80,y=90));pg.wait_for_timeout(2300);print('卡片→表格转稿',round(pg.evaluate("document.querySelector('#ai-p1').getBoundingClientRect().top")))
        pg.evaluate("document.querySelector('.ai-fl').scrollTo({left:0,behavior:'instant'});document.querySelector('.ai-fl').scrollIntoView({block:'center',behavior:'instant'})");pg.wait_for_timeout(1300);pg.tap('.ai-fl li:nth-child(1) .sc',position=dict(x=200,y=150));pg.wait_for_timeout(1000);print('大图',pg.evaluate("[document.querySelector('#lb').open,document.querySelector('.cnt').textContent]"));pg.screenshot(path='shots/tt_lb.png');pg.keyboard.press('Escape');pg.wait_for_timeout(800)
        print('小于44的点击区',pg.evaluate("[...document.querySelectorAll('.ai :is(button,a),.icard.k-ai')].map(e=>[e.className+e.textContent.slice(0,8),e.getBoundingClientRect(),getComputedStyle(e).pointerEvents]).filter(x=>x[1].width&&x[2]!='none'&&(x[1].height<43.5||x[1].width<43.5)).map(x=>x[0]+' '+Math.round(x[1].width)+'x'+Math.round(x[1].height)).slice(0,6)"),'小于12的字',pg.evaluate("[...new Set([...document.querySelectorAll('.ai *,.aigo *')].filter(e=>[...e.childNodes].some(n=>n.nodeType==3&&n.textContent.trim())&&e.getBoundingClientRect().width&&parseFloat(getComputedStyle(e).fontSize)<11.9).map(e=>e.parentElement.className+'|'+e.textContent.slice(0,10)+'|'+getComputedStyle(e).fontSize))].slice(0,8)"))
    if w=='font':  # 实际用到的字体：网页字体之外的都列出来（本机装了苹方、鸿蒙之类时先排除）
        pg=new(**D);pg.goto(U);pg.wait_for_timeout(800);pg.evaluate("document.querySelectorAll('.ai *,.icard.k-ai *,.hpop *,#more *').forEach(e=>{const f=getComputedStyle(e).fontFamily;if(/PingFang|HarmonyOS|MiSans|SF Pro/.test(f))e.style.fontFamily=f.replace(/\"?(PingFang SC|HarmonyOS Sans SC|MiSans|SF Pro[^,\"]*)\"?,\\s*/g,'')});document.querySelectorAll('.ai-art,.ai-fl figure').forEach(e=>e.style.visibility='visible')");pg.wait_for_timeout(1800)
        cs=pg.context.new_cdp_session(pg);cs.send('DOM.enable');cs.send('CSS.enable');root=cs.send('DOM.getDocument',dict(depth=0))['root']['nodeId'];bad=set();n=0
        for q in ('.ai :is(b,p,span,h2,h3,h4,em,strong,small,li,dt,dd,s,button,a)','.icard.k-ai :is(i,b,small)','.hpop p','#more :is(p,h2,h3,b)'):
            for i in cs.send('DOM.querySelectorAll',dict(nodeId=root,selector=q))['nodeIds']:
                n+=1
                for f in cs.send('CSS.getPlatformFontsForNode',dict(nodeId=i))['fonts']:
                    if not f['isCustomFont']:bad.add((q[:12],f['familyName'],cs.send('DOM.getOuterHTML',dict(nodeId=i))['outerHTML'][:70]))
        print('元素',n,'用到系统字体的',len(bad),list(bad)[:12])
    print(w,'errs',er[:5]);b.close()

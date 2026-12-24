# 手机横滑区：python t_rows.py <1|2>。每一组的圆点数、页码、吸附；说明与样机联动；主题标签、步骤图看大图
import sys
from playwright.sync_api import sync_playwright
from lib import serve
U=serve();w=sys.argv[1];er=[]
R=dict([('1',['.goal2 .bento','.goal4 .g4','.new-g .side .hots','.new-g .side.r .hots','.ai-two']),('2',['#ai-p1 .duo','#ai-p2 .duo','#ai-p3 .duo','#ai-p4 .duo','.ai-ben .duo','.ai-ben .b3 ~ .duo'])])[w]
with sync_playwright() as p:
    b=p.chromium.launch(channel='msedge');c=b.new_context(viewport=dict(width=390,height=844),is_mobile=True,has_touch=True);pg=c.new_page();pg.set_default_timeout(8000);pg.on('pageerror',lambda e:er.append(str(e)));pg.on('console',lambda m:er.append(m.text) if m.type=='error' else None);pg.goto(U);pg.wait_for_timeout(800)
    for s in R if len(sys.argv)<3 else ():
        pg.evaluate("s=>{const e=document.querySelector(s),r=e.getBoundingClientRect();scrollTo({top:r.top+scrollY-(innerHeight-r.height)/2,behavior:'instant'})}",s);pg.wait_for_timeout(300)
        n=pg.evaluate("s=>document.querySelector(s).children.length",s);o=[]
        for i in range(n):
            pg.evaluate("([s,i])=>{const e=document.querySelector(s);e.scrollTo({left:e.children[i].offsetLeft-e.children[0].offsetLeft,behavior:'smooth'})}",[s,i]);pg.wait_for_timeout(1100)
            o.append(pg.evaluate("""s=>{const e=document.querySelector(s),t=e.nextElementSibling,m=[...document.querySelectorAll('.scr img')].map(x=>Math.round(new DOMMatrix(getComputedStyle(x).transform).f));return [t.querySelector('b').textContent,Math.round(new DOMMatrix(getComputedStyle(t.querySelector('em')).transform).e/12)].concat(s.includes('hots')?[document.querySelector('.hot.on b')?.textContent,m]:[])}""",s))
        d=pg.evaluate("s=>{const e=document.querySelector(s);return [e.nextElementSibling.querySelectorAll('i').length,e.scrollHeight-e.clientHeight,getComputedStyle(e).scrollSnapType]}",s)
        print(s,'张数',n,'圆点',d[0],'纵向多余',d[1],d[2],o, '正常' if d[0]==n and [x[0] for x in o]==[f'{i+1} / {n}' for i in range(n)] else '不对')
    if w=='1':
        pg.evaluate("document.querySelector('.goal2 .bento').scrollTo({left:9999,behavior:'instant'});document.querySelector('.goal2 .bento').scrollIntoView({block:'center',behavior:'instant'})");pg.wait_for_timeout(700)
        for k in (3,1):pg.tap(f'.goal2 .tabs button[data-th="{k}"]');pg.wait_for_timeout(900);print('主题标签',k,pg.evaluate("[...document.querySelectorAll('.acc figure')].findIndex(e=>e.classList.contains('on'))"),end=' ')
        pg.tap('.goal2 .acc figure:nth-child(5)');pg.wait_for_timeout(900);print('点图片',pg.evaluate("[...document.querySelectorAll('.acc figure')].findIndex(e=>e.classList.contains('on'))"))
        pg.evaluate("const g=document.querySelector('.goal4 .g4');g.scrollTo({left:g.children[1].offsetLeft-g.children[0].offsetLeft,behavior:'instant'});g.scrollIntoView({block:'center',behavior:'instant'})");pg.wait_for_timeout(900);y=pg.evaluate('scrollY')
        pg.tap('.goal4 .shotx:nth-child(4)');pg.wait_for_timeout(900);print('步骤大图',pg.evaluate("[document.querySelector('#lb').open,document.querySelector('.cnt').textContent]"));pg.keyboard.press('Escape');pg.wait_for_timeout(700);print('关闭',not pg.evaluate("document.querySelector('#lb').open"),'位置变化',pg.evaluate('scrollY')-y,'横滑位置还在第 2 张',pg.evaluate("document.querySelector('.goal4 .swipe b').textContent"))
    print(w,'errs',er[:5]);b.close()

# AI 章节截图：python shot_ai.py <d|l|w|n|m|s> <light|dark> <前缀> [calm] [only=a,b]
import sys
from playwright.sync_api import sync_playwright
from lib import serve
mode,theme,pre=sys.argv[1:4];calm='calm' in sys.argv;only=[a[5:].split(',') for a in sys.argv if a.startswith('only=')]
U=serve();V=dict(d=(1920,1200),l=(1440,780),m=(390,844),w=(2560,1080),n=(960,900),s=(360,640))[mode];T=mode in 'ms'
with sync_playwright() as p:
    b=p.chromium.launch(channel='msedge')
    c=b.new_context(viewport=dict(width=V[0],height=V[1]),is_mobile=T,has_touch=T,device_scale_factor=2 if T else 1,reduced_motion='reduce' if calm else 'no-preference')
    c.add_init_script(f"try{{localStorage.setItem('rako_theme','{theme}')}}catch(e){{}}")
    pg=c.new_page();errs=[]
    pg.on('console',lambda m:errs.append(m.text) if m.type in('error','warning') else None);pg.on('pageerror',lambda e:errs.append('ERR '+str(e)));pg.on('requestfailed',lambda r:errs.append('FAIL '+r.url));pg.on('response',lambda r:errs.append(f'{r.status} {r.url}') if r.status>=400 else None)
    pg.goto(U);pg.wait_for_timeout(900)
    pg.evaluate("document.querySelectorAll('.ai img,.aigo img').forEach(i=>i.loading='eager')")
    J="""(t)=>{const e=document.querySelector(t[0]);const r=e.getBoundingClientRect();const st=e.querySelector('.nk-stage')||e;const pin=t[2]==='pin',run=pin?r.height-st.offsetHeight:0;const off=pin?Math.min(0,innerHeight-st.offsetHeight):(t[3]||0);scrollTo({top:r.top+scrollY-off+run*t[1],behavior:'instant'})}"""
    if not T: pts=[('0idx',('.aigo',0,'',V[1]*.7)),('1cover',('.chapter.ai',0,'')),('2over',('.ai-over',0,'',0)),('2same',('.ai-same',0,'',V[1]*.7))]+[(f'3p{i}',('.ai-plug',(i+.6)/4,'pin')) for i in range(4)]+[('4desk',('.ai-desk',0,'',0)),('4note',('.ai-two',0,'',60))]+[(f'5f{i}',('.ai-flow',(i+.6)/6,'pin')) for i in range(6)]+[('6more',('.ai-more',0,'',0)),('6b1',('.b1',0,'',60)),('6b3',('.b3',0,'',60)),('6b5',('.b5',0,'',V[1]*.45)),('7end',('#end',0,'',V[1]*.5))]
    else: pts=[('0idx',('.aigo',0,'',400)),('1cover',('.chapter.ai',0,'')),('2over',('.ai-over',0,'',0)),('2same',('.ai-same',0,'',420))]+[x for i in range(4) for x in ((f'3p{i}a',(f'#ai-p{i+1}',0,'',30)),(f'3p{i}b',(f'#ai-p{i+1} .ai-dk',0,'',200)))]+[('4desk',('.ai-desk',0,'',0)),('4b',('.ai-tool.nt',0,'',120)),('5f',('.ai-flow',0,'',0)),('6b1',('.ai-ben',0,'',200)),('6b2',('.b2',0,'',60)),('6b3',('.b3',0,'',60)),('6b5',('.b5',0,'',60)),('7end',('#end',0,'',400))]
    if only:pts=[x for x in pts if any(x[0].startswith(k) for k in only[0])]
    for n,t in pts:
        pg.evaluate(J,list(t));pg.wait_for_timeout(2600 if n[0] in '36' else 1700);pg.screenshot(path=f'shots/{pre}_{n}.png')
    print(pre,'overflow',pg.evaluate("document.documentElement.scrollWidth-innerWidth"),'errs',errs[:8])
    print(pg.evaluate("""()=>{const W=innerWidth,out=[];document.querySelectorAll('.ai *').forEach(e=>{if(e.closest('.ai-four,.ai-fl,.brand-bg,.ai-pans,.win'))return;const r=e.getBoundingClientRect();if(r.width&&(r.right>W+1||r.left<-1))out.push(e.tagName+'.'+e.className+' '+Math.round(r.left)+'~'+Math.round(r.right))});
      // 文字被裁：内容比自己高或宽
      document.querySelectorAll('.ai :is(h3,h4,p,span,b,small,li,button)').forEach(e=>{if(e.closest('.ai-pans')||!e.offsetWidth)return;if((e.scrollWidth>e.clientWidth+2||e.scrollHeight>e.clientHeight+3)&&getComputedStyle(e).display!='inline')out.push('CUT '+e.className+'|'+e.textContent.slice(0,12)+' '+e.scrollWidth+'/'+e.clientWidth+' '+e.scrollHeight+'/'+e.clientHeight)});return out.slice(0,14)}"""))
    b.close()

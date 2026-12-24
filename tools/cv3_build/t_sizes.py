# 逐尺寸通查：python -X utf8 t_sizes.py <宽x高> <light|dark> [m]  溢出、报错、图片、没出现的元素、压字；手机另查点击区和字号
import sys
from playwright.sync_api import sync_playwright
from lib import serve
U=serve();W,H=map(int,sys.argv[1].split('x'));th=sys.argv[2];T='m' in sys.argv[3:];er=[]
with sync_playwright() as p:
    b=p.chromium.launch(channel='msedge');c=b.new_context(viewport=dict(width=W,height=H),is_mobile=T,has_touch=T,device_scale_factor=2 if T else 1)
    c.add_init_script(f"try{{localStorage.setItem('rako_theme','{th}')}}catch(e){{}}")
    pg=c.new_page();pg.on('pageerror',lambda e:er.append(str(e)));pg.on('requestfailed',lambda r:er.append(r.url));pg.on('response',lambda r:er.append(f'{r.status} {r.url}') if r.status>=400 else None);pg.on('console',lambda m:er.append(m.text) if m.type=='error' else None)
    pg.goto(U);pg.wait_for_timeout(700);y=0;E=pg.evaluate('document.documentElement.scrollHeight')
    while y<E: y+=H*.7;pg.evaluate("y=>scrollTo({top:y,behavior:'instant'})",y);pg.wait_for_timeout(140)
    pg.wait_for_timeout(1600)
    R=pg.evaluate("""(T)=>{const V=innerWidth,vis=e=>{const r=e.getBoundingClientRect(),c=getComputedStyle(e);return r.width>1&&r.height>1&&c.visibility=='visible'};
    const txt=e=>[...e.childNodes].some(n=>n.nodeType==3&&n.textContent.trim());const nm=e=>(e.closest('section')?.className||'').slice(0,24)+' › '+(e.className||e.tagName).toString().slice(0,18)+' “'+e.textContent.trim().slice(0,14)+'”';
    const own=e=>[...e.childNodes].filter(n=>n.nodeType==3&&n.textContent.trim()).flatMap(n=>{const g=document.createRange();g.selectNodeContents(n);return [...g.getClientRects()]}).filter(r=>r.width>3&&r.height>3);const seen=e=>{for(;e&&e!==document.body;e=e.parentElement)if(+getComputedStyle(e).opacity<.05)return false;return true};
    const out={横向溢出:document.documentElement.scrollWidth-V,屏数:+(document.documentElement.scrollHeight/innerHeight).toFixed(1)};
    out.没出现=[...document.querySelectorAll('.rv,.wipe,.clip,.arrow,.sig')].filter(e=>!e.classList.contains('in')&&vis(e)).map(nm).slice(0,6);
    out.图没好=[...document.querySelectorAll('img')].filter(i=>vis(i)&&(!i.complete||!i.naturalWidth)&&!i.closest('dialog')).map(i=>i.getAttribute('src')).slice(0,5);
    // 被裁掉的文字：文字超出自己最近的裁切容器（横滑列表、跑马灯除外）
    const cut=[];document.querySelectorAll('main *,.chapter *').forEach(e=>{if(!txt(e)||!vis(e)||!seen(e)||e.closest('.mqs,.strip,.swipe,[aria-hidden=true],.nk-fl figure,.ai-art:not(.on)'))return;const g=document.createRange();g.selectNodeContents(e);const r=g.getBoundingClientRect();if(!r.width)return;let q=e;while(q&&q!==document.body){const s=getComputedStyle(q);if(/auto|scroll/.test(s.overflowX))return;if(s.overflow=='hidden'||s.overflowY=='hidden'||s.overflowY=='clip'){const z=q.getBoundingClientRect();if(r.bottom>z.bottom+2||r.right>z.right+2||r.left<z.left-2||r.top<z.top-2){cut.push(nm(e)+' '+[Math.round(r.top-z.top),Math.round(z.bottom-r.bottom),Math.round(r.left-z.left),Math.round(z.right-r.right)]);}break}q=q.parentElement}});out.被裁文字=[...new Set(cut)].slice(0,10);
    // 同一版块里两段文字互相压住
    const L=[...document.querySelectorAll('main *,.chapter *')].filter(e=>txt(e)&&vis(e)&&!e.closest('.mqs,.strip,.swipe,[aria-hidden=true],.nk-fl figure,.ai-art:not(.on),svg,.ph,.balls,.bento .wall')).map(e=>{return [e,own(e)]});const hit=[];
    for(let i=0;i<L.length;i++)for(let j=i+1;j<Math.min(L.length,i+40);j++){const [a,A]=L[i],[z,Z]=L[j];if(a.contains(z)||z.contains(a))continue;if(A.some(r=>Z.some(q=>Math.min(r.right,q.right)-Math.max(r.left,q.left)>4&&Math.min(r.bottom,q.bottom)-Math.max(r.top,q.top)>Math.min(r.height,q.height)*.45)))hit.push(nm(a)+' × '+nm(z))}out.压字=hit.slice(0,8);
    if(T){out.点击区小于44=[...document.querySelectorAll('button,a')].filter(e=>vis(e)&&getComputedStyle(e).pointerEvents!='none'&&!e.closest('dialog,[inert],[aria-hidden=true]')).map(e=>[e,e.getBoundingClientRect()]).filter(([e,r])=>r.width<43.5||r.height<43.5).map(([e,r])=>nm(e)+' '+Math.round(r.width)+'x'+Math.round(r.height)).slice(0,8);
      out.字号小于12=[...new Set([...document.querySelectorAll('body *')].filter(e=>txt(e)&&vis(e)&&!e.closest('script,style')&&parseFloat(getComputedStyle(e).fontSize)<11.9).map(e=>nm(e)+' '+getComputedStyle(e).fontSize))].slice(0,8)}
    return out}""",T)
    print(f'{W}x{H} {th}',' | '.join(f'{k} {v}' for k,v in R.items()),'| 报错',er[:4]);b.close()

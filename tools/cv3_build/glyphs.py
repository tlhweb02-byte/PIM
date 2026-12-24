# 收集页面每个字实际用到的字体和字重：python -X utf8 glyphs.py <输出.json>
import sys,json
from concurrent.futures import ThreadPoolExecutor
from playwright.sync_api import sync_playwright
from lib import serve
U=serve();JS="""()=>{const o={},add=(s,c)=>{if(!s||!s.trim())return;const f=c.fontFamily.split(',').map(x=>x.trim().replace(/"/g,'')).filter(x=>x.startsWith('LH '))[0]||'-',f2=c.fontFamily.includes('LH Cover')?'LH Cover':'';const k=f+'|'+c.fontWeight+'|'+f2;o[k]=(o[k]||'')+s};
const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n;while(n=w.nextNode()){const p=n.parentElement;if(!p||p.closest('script,style,noscript,template'))continue;add(n.nodeValue,getComputedStyle(p))}
document.querySelectorAll('body *').forEach(e=>{for(const q of['::before','::after']){const c=getComputedStyle(e,q),t=c.content;if(t&&t[0]=='"')add(t.slice(1,-1),c)}});
const v=document.querySelector('#veil b');if(v)add([...document.querySelectorAll('[data-title]')].map(e=>e.dataset.title).join(''),getComputedStyle(v));
for(const k in o)o[k]=[...new Set(o[k])].filter(c=>c>' ').sort().join('');return o}"""
def one(k):
    with sync_playwright() as p:
        b=p.chromium.launch(channel='msedge');c=b.new_context(**k);pg=c.new_page();pg.goto(U);pg.wait_for_timeout(1200);r=pg.evaluate(JS);b.close();return r
with ThreadPoolExecutor(2) as ex: R=list(ex.map(one,[dict(viewport=dict(width=1440,height=900)),dict(viewport=dict(width=390,height=844),is_mobile=True,has_touch=True)]))
O={}
for r in R:
    for k,v in r.items():O[k]=''.join(sorted(set(O.get(k,'')+v)))
open(sys.argv[1],'w',encoding='utf-8').write(json.dumps(O,ensure_ascii=False,indent=1))
for k,v in sorted(O.items()):print(k,len(v))

# 各章节高度（屏数）：python -X utf8 t_len.py
import sys
from playwright.sync_api import sync_playwright
from lib import serve
U=serve()
JS="""()=>{const H=innerHeight,out=[];const top=document.querySelector('main')||document.body;
const T=e=>Math.round(e.getBoundingClientRect().height/H*10)/10;
document.querySelectorAll('.chapter,body>section,main>section').forEach(e=>{const id=(e.querySelector('.brand')||e).id||e.id;const parts=[...e.children].map(c=>[c.tagName.toLowerCase()+'.'+(c.className||'').toString().slice(0,40),T(c)]);out.push([id||e.className.slice(0,30),T(e),e.classList.contains('chapter')?parts:''])});
return {total:Math.round(document.documentElement.scrollHeight/H*10)/10,px:document.documentElement.scrollHeight,out}}"""
with sync_playwright() as p:
    b=p.chromium.launch(channel='msedge')
    for n,k in (('desktop',dict(viewport=dict(width=1440,height=900))),('phone',dict(viewport=dict(width=390,height=844),is_mobile=True,has_touch=True,device_scale_factor=2))):
        c=b.new_context(**k);pg=c.new_page();pg.goto(U);pg.wait_for_timeout(1500)
        r=pg.evaluate(JS);print('=====',n,'总',r['total'],'屏',r['px'],'px')
        for i,h,parts in r['out']:
            print(f'{h:6} 屏  {i}')
            if n=='desktop' and i in('lux','sport','arena','ugg','nike','ai') and parts:
                for q,z in parts:print('            ',z,q)
    b.close()

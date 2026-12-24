# 手机各版块高度（屏）：python -X utf8 t_len_m.py
from playwright.sync_api import sync_playwright
from lib import serve
U=serve()
with sync_playwright() as p:
    b=p.chromium.launch(channel='msedge');c=b.new_context(viewport=dict(width=390,height=844),is_mobile=True,has_touch=True,device_scale_factor=1);pg=c.new_page();pg.goto(U);pg.wait_for_timeout(900)
    for l in pg.evaluate("""()=>{const T=e=>(e.getBoundingClientRect().height/innerHeight).toFixed(2);const out=['总 '+(document.documentElement.scrollHeight/innerHeight).toFixed(1)];
    document.querySelectorAll('.chapter').forEach(c=>{out.push('■ '+((c.querySelector('.brand')||c).id||c.id)+' '+T(c));[...c.children].forEach(s=>{const k=[...s.children].filter(e=>e.getBoundingClientRect().height>120).map(e=>((e.className||e.tagName)+'').slice(0,16)+' '+T(e)).slice(0,9);out.push('   '+T(s)+'  '+(s.className||s.tagName)+'   ['+k.join(' ; ')+']')})});return out}"""):print(l)
    b.close()

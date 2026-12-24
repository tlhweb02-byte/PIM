# 查元素实际样式：python -X utf8 probe.py <d|l|w|n|h|m|s> <选择器>... 输出字号/行数/宽高
import sys
from playwright.sync_api import sync_playwright
from lib import serve
U=serve();V=dict(d=(1920,1200),l=(1440,900),w=(2560,1080),n=(960,900),h=(1440,780),m=(390,844),s=(360,640))[sys.argv[1]];T=sys.argv[1] in 'ms'
with sync_playwright() as p:
    b=p.chromium.launch(channel='msedge');c=b.new_context(viewport=dict(width=V[0],height=V[1]),is_mobile=T,has_touch=T);pg=c.new_page();pg.goto(U);pg.wait_for_timeout(900)
    for s in sys.argv[2:]:
        for r in pg.evaluate("""s=>[...document.querySelectorAll(s)].slice(0,8).map(e=>{const c=getComputedStyle(e),r=e.getBoundingClientRect(),g=document.createRange();g.selectNodeContents(e);const l=new Set([...g.getClientRects()].map(q=>Math.round(q.bottom/6)));return [e.className||e.tagName,'fs '+c.fontSize,'ff '+c.fontFamily.slice(0,26),'行 '+l.size,'x '+Math.round(r.left),'w '+Math.round(r.width),'h '+Math.round(r.height)].join(' | ')})""",s): print(s,'→',r)
    b.close()

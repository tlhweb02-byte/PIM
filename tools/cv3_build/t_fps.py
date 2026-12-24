# 流畅度：在几个版块里匀速往下滚，记每一帧的间隔；另测玻璃拖动。单独跑，不要和别的检查同时跑。python -X utf8 t_fps.py [CPU 降速倍数] [m]
import sys
from playwright.sync_api import sync_playwright
from lib import serve
S = float(sys.argv[1]) if len(sys.argv) > 1 else 1; T = "m" in sys.argv; U = serve(); W, H = (390, 844) if T else (1440, 900)
REC = "()=>{window.F=[];let t=0;const f=(n)=>{if(t)F.push(n-t);t=n;window.R=requestAnimationFrame(f)};window.R=requestAnimationFrame(f)}"
END = "()=>{cancelAnimationFrame(R);const a=F.slice(2).sort((x,y)=>x-y);return {n:a.length,avg:+(a.reduce((x,y)=>x+y,0)/a.length).toFixed(1),p95:+a[Math.floor(a.length*.95)].toFixed(1),max:+a[a.length-1].toFixed(0),slow:a.filter(x=>x>34).length}}"
SCR = "([a,b,ms])=>new Promise(ok=>{const t0=performance.now(),f=(n)=>{const p=Math.min(1,(n-t0)/ms);scrollTo({top:a+(b-a)*p,behavior:'instant'});p<1?requestAnimationFrame(f):ok()};requestAnimationFrame(f)})"
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge"); c = b.new_context(viewport=dict(width=W, height=H), is_mobile=T, has_touch=T, device_scale_factor=3 if T else 1); pg = c.new_page(); pg.goto(U); pg.wait_for_timeout(1500); cd = c.new_cdp_session(pg)
    print("手机" if T else "电脑", "CPU 降速", S)
    for s in (".kt-hero", ".kt-spec", ".kt-wall", ".kt-doc", ".nk-tpl", ".goal2"):
        a, h = pg.evaluate("(s)=>{const r=document.querySelector(s).getBoundingClientRect();return [r.top+scrollY,r.height]}", s); pg.evaluate("(y)=>scrollTo({top:y,behavior:'instant'})", a - H * 1.2); pg.wait_for_timeout(900)
        cd.send("Emulation.setCPUThrottlingRate", dict(rate=S)); pg.evaluate(REC); pg.evaluate(SCR, [a - H * .95, a + h - H * .4, 2200]); print(f"  滚过 {s:9}", pg.evaluate(END)); cd.send("Emulation.setCPUThrottlingRate", dict(rate=1))
    pg.evaluate("()=>{const e=document.querySelector('.kt-stage');scrollTo({top:e.getBoundingClientRect().top+scrollY-60,behavior:'instant'})}"); pg.wait_for_timeout(700); cd.send("Emulation.setCPUThrottlingRate", dict(rate=S)); pg.evaluate(REC)
    x, y = pg.evaluate("()=>{const r=document.querySelector('.kt-lens').getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}")
    pg.evaluate("""([x,y,w])=>new Promise(ok=>{const e=document.querySelector('.kt-lens'),o=(t,px,py)=>e.dispatchEvent(new PointerEvent(t,{pointerId:1,clientX:px,clientY:py,bubbles:true,button:0}));e.setPointerCapture=()=>{};o('pointerdown',x,y);const t0=performance.now(),f=(n)=>{const q=(n-t0)/2200;o('pointermove',x+Math.sin(q*9)*w,y+Math.sin(q*13)*w*.25);q<1?requestAnimationFrame(f):(o('pointerup',x,y),ok())};requestAnimationFrame(f)})""", [x, y, W * .22]); print("  拖动玻璃   ", pg.evaluate(END)); b.close()

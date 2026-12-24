# 点开楼层墙的图：原图慢 1.5 秒才到，换图前后大图的位置和大小要一样。python -X utf8 out/t_kitlb.py
import sys, time, threading, http.server
from playwright.sync_api import sync_playwright
import lib
class S(lib.H):
    def do_GET(s):
        if "/img/kt_f_" in s.path and "-s.webp" not in s.path: time.sleep(1.5)
        try: super().do_GET()
        except OSError: pass
v = http.server.ThreadingHTTPServer(("127.0.0.1", 0), S); threading.Thread(target=v.serve_forever, daemon=True).start(); U = f"http://127.0.0.1:{v.server_port}/cv3"
M = "()=>{const b=document.querySelector('#lb img'),r=b.getBoundingClientRect();return [b.src.split('/').pop().split('?')[0],Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height),b.naturalWidth]}"
with sync_playwright() as p:
    br = p.chromium.launch(channel="msedge")
    for W, H, T in ((1920, 1200, 0), (1440, 900, 0), (1366, 700, 0), (390, 844, 1)):
        c = br.new_context(viewport=dict(width=W, height=H), is_mobile=bool(T), has_touch=bool(T), device_scale_factor=2); pg = c.new_page(); er = []; pg.on("pageerror", lambda e: er.append(str(e))); pg.goto(U); pg.wait_for_timeout(700)
        pg.evaluate("()=>{const e=document.querySelector('.kt-bs');scrollTo({top:e.getBoundingClientRect().top+scrollY-80,behavior:'instant'})}"); pg.wait_for_timeout(1600)
        for i in (0, 1, 2) if not T else (0,):
            q = pg.locator(".kt-f").nth(i); q.scroll_into_view_if_needed(); pg.wait_for_timeout(300); q.click(); pg.wait_for_timeout(900); a = pg.evaluate(M); pg.wait_for_timeout(1500); b = pg.evaluate(M)
            print(W, H, "第", i + 1, "张", "换图前", a, "换图后", b, "一样" if a[1:5] == b[1:5] and a[0] != b[0] else "变了"); pg.screenshot(path=f"out/k1/lb_{W}_{i}.png") if i == 0 else 0; pg.keyboard.press("Escape"); pg.wait_for_timeout(600)
        print("   报错", er); c.close()
    br.close()

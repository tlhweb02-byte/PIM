"""封面：python -X utf8 t_cover.py <fly|drag|fps|calm|nojs>，或 edge <宽x高> [dark]   截图存 shots/
fly  入场动画停在几个时刻各截一张，拼成一张；drag 拖贴纸再松手；edge 鼠标到四角时贴纸有没有碰到标题、出界（右半边拼成一张图，看互相有没有盖住）；fps 入场时的帧率（单独跑）；calm 减少动态效果；nojs 没有脚本"""
import sys, io
from PIL import Image
from playwright.sync_api import sync_playwright
from lib import serve
w = sys.argv[1]; U = serve(); er = []
BOX = """()=>{const r=e=>{const b=e.getBoundingClientRect();return[b.left,b.top,b.right,b.bottom].map(v=>+v.toFixed(1))},o={};
document.querySelectorAll('.chip img').forEach(i=>o[i.alt]=r(i));for(const[k,s]of[['头像','#memo img'],['手','.hand'],['hello','.hello'],['标题','.cover-t .wipe img'],['签名','.cover-t .sig'],['标签','.tags'],['顶栏','.cover-top'],['底栏','.cover-bot']])o[k]=r(document.querySelector(s));return o}"""
def hit(a, b, gap=0): return min(a[2], b[2]) - max(a[0], b[0]) > -gap and min(a[3], b[3]) - max(a[1], b[1]) > -gap
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge")
    def page(W=1920, H=911, **k):
        c = b.new_context(viewport=dict(width=W, height=H), **k); g = c.new_page(); g.on("pageerror", lambda e: er.append(str(e))); return g
    if w == "fly":
        for W, H, k in ((1920, 911, {}), (390, 844, dict(is_mobile=True, has_touch=True, device_scale_factor=2))):
            g = page(W, H, **k); g.goto(U); g.wait_for_load_state("load"); g.wait_for_timeout(300); T = []
            for t in (150, 450, 650, 850, 1100, 1700):
                g.evaluate("t=>document.querySelector('.cover').getAnimations({subtree:true}).forEach(a=>{a.pause();a.currentTime=t})", t); g.wait_for_timeout(60)
                T.append(Image.open(io.BytesIO(g.screenshot())).convert("RGB"))
            n = 2 if W > H else 6; s = 960 / T[0].width if W > H else 330 / T[0].width; T = [i.resize((round(i.width * s), round(i.height * s))) for i in T]; x, y = T[0].size
            m = Image.new("RGB", (x * n, y * (6 // n))); [m.paste(i, (x * (k % n), y * (k // n))) for k, i in enumerate(T)]; m.save(f"shots/cover_fly_{W}.png")
    elif w == "drag":
        for W, H, k in ((1920, 911, {}), (1440, 900, {})):
            g = page(W, H, **k); g.goto(U); g.wait_for_load_state("load"); g.wait_for_timeout(2200)
            for a in ("Nike", "Claude", "UGG", "Figma", "TUMI", "Ray-Ban", "Oakley"):
                q = f'.chip img[alt="{a}"]'; r = g.evaluate("q=>{const b=document.querySelector(q).getBoundingClientRect();return[b.left+b.width/2,b.top+b.height/2]}", q)
                at = g.evaluate("([x,y])=>{const e=document.elementFromPoint(x,y);return e.alt||e.className}", r)
                g.mouse.move(*r); g.mouse.down(); g.mouse.move(r[0] - 60, r[1] + 40, steps=4); mid = g.evaluate("q=>document.querySelector(q).parentNode.style.translate", q); g.mouse.up(); g.wait_for_timeout(1100)
                e = g.evaluate("q=>{const c=document.querySelector(q).parentNode;return[c.style.translate,getComputedStyle(c).translate]}", q)
                print(W, a, "中心点到的是", at, "拖动时", mid, "松手后", e)
    elif w == "edge":
        W, H = map(int, sys.argv[2].split("x")); th = "dark" if "dark" in sys.argv else "light"; g = page(W, H); g.add_init_script(f"try{{localStorage.setItem('rako_theme','{th}')}}catch(e){{}}")
        g.goto(U); g.wait_for_load_state("load"); g.wait_for_timeout(1900); bad = set(); T = []
        for x, y in ((2, 2), (W - 2, 2), (2, H - 60), (W - 2, H - 60)):
            g.mouse.move(x, y); g.wait_for_timeout(700); T.append(Image.open(io.BytesIO(g.screenshot(clip=dict(x=W * .44, y=0, width=W * .5, height=H)))).convert("RGB"))
            for _ in range(4):
                o = g.evaluate(BOX); g.wait_for_timeout(330)
                for k in ("UGG", "Claude", "Ray-Ban", "TUMI", "Figma", "Nike", "Oakley", "hello", "手"):
                    bad |= {(k, "离得不到 6 像素", t) for t in ("标题", "签名", "标签", "底栏", "顶栏") if hit(o[k], o[t], 6)} | ({(k, "出界")} if o[k][0] < 0 or o[k][2] > W else set())
        x, y = T[0].size; m = Image.new("RGB", (x * 4, y)); [m.paste(i, (x * k, 0)) for k, i in enumerate(T)]; m.resize((1960, round(y * 1960 / x / 4))).save(f"shots/cover_edge_{W}x{H}_{th}.png")
        print(W, H, th, "有问题的：", sorted(bad, key=str) or "没有")
    elif w == "fps":
        for W, H in ((1920, 911), (2560, 1440)):
            g = page(W, H); g.add_init_script("window._t=[];const f=t=>{_t.push(t);requestAnimationFrame(f)};requestAnimationFrame(f)"); g.goto(U); g.wait_for_timeout(5200)
            t = g.evaluate("_t"); d = [b - a for a, b in zip(t, t[1:])]; e = [x for a, x in zip(t, d) if a < 2200]; z = [x for a, x in zip(t, d) if a >= 2200]
            for n, v in (("前 2.2 秒", e), ("之后", z)): print(W, H, n, "帧数", len(v), "平均", round(1000 / (sum(v) / len(v)), 1), "帧/秒，超过 25 毫秒的", sum(x > 25 for x in v), "最长", round(max(v)))
    else:
        g = page(java_script_enabled=w != "nojs", reduced_motion="reduce" if w == "calm" else None); g.goto(U); g.wait_for_load_state("load"); g.wait_for_timeout(500); g.screenshot(path=f"shots/cover_{w}.png")
        if w == "calm": print("还在跑的动画", g.evaluate("document.querySelector('.cover').getAnimations({subtree:true}).length"))
    print(w, "报错", er); b.close()

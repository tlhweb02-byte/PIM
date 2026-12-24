# UI Kit 开场的玻璃：起点、虚线圈里两个位置 × 三种材质，截出来对比。python -X utf8 t_kit.py <输出前缀> <d|m> [缩放]
import sys
from playwright.sync_api import sync_playwright
from lib import serve
out, mode = sys.argv[1:3]; dpr = float(sys.argv[3]) if len(sys.argv) > 3 else (3 if mode == "m" else 1); U = serve(); T = mode == "m"
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge"); c = b.new_context(viewport=dict(width=390, height=844) if T else dict(width=1920, height=1200), is_mobile=T, has_touch=T, device_scale_factor=dpr, reduced_motion="reduce")
    pg = c.new_page(); er = []; pg.on("pageerror", lambda e: er.append(str(e))); pg.on("console", lambda m: er.append(m.text) if m.type in ("error", "warning") else None); pg.goto(U); pg.wait_for_timeout(600)
    pg.evaluate("()=>{document.querySelectorAll('.kt img').forEach(i=>i.loading='eager');document.querySelector('.kt-hero').scrollIntoView({behavior:'instant'})}"); pg.wait_for_selector(".kt-lens.gl", timeout=8000); pg.wait_for_timeout(1500)
    print("渲染器", pg.evaluate("()=>{const g=document.createElement('canvas').getContext('webgl2'),e=g.getExtension('WEBGL_debug_renderer_info');return e?g.getParameter(e.UNMASKED_RENDERER_WEBGL):'-'}"))
    for where, v in (("home", 0), ("goal", 100)):
        pg.evaluate("(v)=>{const i=document.querySelector('.kt-lens input');i.value=v;i.dispatchEvent(new Event('input',{bubbles:true}))}", v)
        if where == "home": pg.evaluate("()=>document.querySelector('.kt-lens').classList.remove('used')")
        for k in range(3):
            pg.evaluate("(k)=>document.querySelectorAll('.kt-mat button')[k].click()", k); pg.wait_for_timeout(250)
            r = pg.evaluate("()=>{const r=document.querySelector('.kt-lens').getBoundingClientRect();return [r.x,r.y,r.width]}"); m = r[2] * .22
            pg.screenshot(path=f"{out}_{where}{k}.png", clip=dict(x=max(0, r[0] - m), y=max(0, r[1] - m), width=r[2] + 2 * m, height=r[2] + 2 * m))
    print("报错", er); b.close()
from PIL import Image
im = [[Image.open(f"{out}_{w}{k}.png").convert("RGB") for k in range(3)] for w in ("home", "goal")]; W = max(i.width for r in im for i in r); H = max(i.height for r in im for i in r); s = min(1, 620 / W)
o = Image.new("RGB", (int(W * s) * 3 + 20, int(H * s) * 2 + 10), (90, 90, 90))
for y, r in enumerate(im):
    for x, i in enumerate(r): o.paste(i.resize((int(i.width * s), int(i.height * s)), Image.LANCZOS), (x * (int(W * s) + 10), y * (int(H * s) + 10)))
o.save(out + "_all.png"); print(o.size)

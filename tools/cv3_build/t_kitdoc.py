# UI Kit：十条说明逐条点开、京东状态、三档蒙层、三个品牌色，各截一张拼在一起。python -X utf8 t_kitdoc.py <输出前缀>
import sys
from playwright.sync_api import sync_playwright
from lib import serve
from PIL import Image
out = sys.argv[1]; U = serve(); er = []
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge"); pg = b.new_context(viewport=dict(width=1440, height=900), reduced_motion="reduce").new_page(); pg.on("pageerror", lambda e: er.append(str(e))); pg.goto(U); pg.wait_for_timeout(500)
    pg.evaluate("()=>{document.querySelectorAll('.kt img').forEach(i=>i.loading='eager');document.querySelector('.kt-hero').scrollIntoView({behavior:'instant'})}"); pg.wait_for_selector(".kt-lens.gl", timeout=8000)
    go = lambda s: (pg.evaluate("(s)=>{const e=document.querySelector(s),r=e.getBoundingClientRect();scrollTo({top:r.top+scrollY-70,behavior:'instant'})}", s), pg.wait_for_timeout(500))
    go(".kt-dg"); A = []
    for k in range(10):
        pg.evaluate("(k)=>document.querySelectorAll('.kt-dl button')[k].click()", k); pg.wait_for_timeout(120); pg.screenshot(path=f"{out}_n{k}.png", clip=dict(x=60, y=60, width=1320, height=600)); A.append(f"{out}_n{k}.png")
    go(".kt-g"); B = []
    for k, (h, jd, m, d) in enumerate(((0, 1, 0, 1), (4, 1, 2, 2), (12, 1, 1, 0), (9, 0, 1, 0))):
        pg.evaluate("([h,jd,m,d])=>{const i=document.querySelector('.kt-grip input');i.value=h;i.dispatchEvent(new Event('input',{bubbles:true}));document.querySelectorAll('.kt-pf button')[jd].click();document.querySelectorAll('.kt-mf button')[m].click();document.querySelectorAll('.kt-dots button')[d].click()}", [h, jd, m, d]); pg.wait_for_timeout(300)
        pg.screenshot(path=f"{out}_s{k}.png", clip=dict(x=60, y=55, width=1320, height=660)); B.append(f"{out}_s{k}.png")
    print("报错", er); b.close()
def sheet(fs, cols, w, name):
    im = [Image.open(f).convert("RGB") for f in fs]; h = im[0].height * w // im[0].width; o = Image.new("RGB", (cols * (w + 8), -(-len(im) // cols) * (h + 8)), (90, 90, 90))
    for k, i in enumerate(im): o.paste(i.resize((w, h), Image.LANCZOS), (k % cols * (w + 8), k // cols * (h + 8)))
    o.save(name)
sheet(A, 3, 660, out + "_docs.png"); sheet(B, 2, 940, out + "_spec.png")

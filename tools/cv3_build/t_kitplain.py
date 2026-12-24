# UI Kit 四屏在两种情况下的样子：没有脚本、没有 WebGL。python -X utf8 t_kitplain.py <nojs|nogl> <输出前缀> [m]
import sys
from playwright.sync_api import sync_playwright
from lib import serve
from PIL import Image
k, out = sys.argv[1:3]; T = len(sys.argv) > 3; U = serve()
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", args=["--disable-3d-apis"] if k == "nogl" else []); c = b.new_context(viewport=dict(width=390, height=844) if T else dict(width=1440, height=900), java_script_enabled=k != "nojs", is_mobile=T, has_touch=T, device_scale_factor=1)
    pg = c.new_page(); er = []; pg.on("pageerror", lambda e: er.append(str(e))); pg.goto(U); pg.wait_for_timeout(600)
    fs = []
    for i, s in enumerate((".kt-hero", ".kt-spec", ".kt-wall", ".kt-doc")):
        l = pg.locator(s); l.scroll_into_view_if_needed(); pg.wait_for_timeout(2600 if k != "nojs" else 700)
        f = f"{out}_{k}{'m' if T else ''}{i}.png"; l.screenshot(path=f); fs.append(f)
    if k == "nogl": print("玻璃用了 WebGL 吗", pg.evaluate("()=>document.querySelector('.kt-lens').classList.contains('gl')"), "兜底磨砂", pg.evaluate("()=>getComputedStyle(document.querySelector('.kt-lens'),':before').backdropFilter"))
    print(k, "报错", er); b.close()
im = [Image.open(f).convert("RGB") for f in fs]; w = 300 if T else 940; im = [i.resize((w, i.height * w // i.width), Image.LANCZOS) for i in im]
if T: o = Image.new("RGB", (4 * (w + 8), max(i.height for i in im)), (90, 90, 90)); [o.paste(i, (n * (w + 8), 0)) for n, i in enumerate(im)]
else:
    L = im[0].height + im[1].height + 8, im[2].height + im[3].height + 8; o = Image.new("RGB", (2 * w + 8, max(L)), (90, 90, 90)); o.paste(im[0], (0, 0)); o.paste(im[1], (0, im[0].height + 8)); o.paste(im[2], (w + 8, 0)); o.paste(im[3], (w + 8, im[2].height + 8))
o.save(f"{out}_{k}{'m' if T else ''}.png"); print(o.size)

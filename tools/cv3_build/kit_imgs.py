# NIKE UI Kit 那一段的素材：把从 Figma 导出的原图裁好、转成 webp 放进 img/，标题字和图标去掉底色放进 src/svg/。只读原图，不改动
# 用法：python -I -X utf8 kit_imgs.py <dl/kit 目录> <img 目录> <src/svg 目录>
import re, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
KIT, IMG, SVG = map(Path, sys.argv[1:4])


def save(im, name, w=None, q=84):
    if im.mode != "RGB":
        a = im.convert("RGBA"); bg = Image.new("RGB", im.size, (255, 255, 255)); bg.paste(a, mask=a.getchannel("A")); im = bg
    if w and im.width > w: im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    f = IMG / f"{name}.webp"; im.save(f, "WEBP", quality=q, method=6)
    return f"{name:14} {im.width}x{im.height} {f.stat().st_size // 1024}KB"


def run(name, box, w):
    return save(Image.open(KIT / "run_raw.png").convert("RGB").crop(box), name, w, 82)


def runner(name, w):  # 尺寸那张卡：最高一档 645 高时按 2:3 整张用
    return save(Image.open(KIT / "raw/runner.jpg").convert("RGB"), name, w, 82)


def mask(k):  # 渐进蒙层：左半深色、右半浅色，一张图里都有
    return save(Image.open(KIT / f"mask_{k}.png"), f"kt_mask_{k}", 1500, 84)


def floor(a):  # 整块楼层：墙上用 560 宽的，点开看 726（京东的 750）宽的原尺寸
    out, src = a; im = Image.open(KIT / f"fl/{src}.png"); im.load()
    return save(im, f"kt_f_{out}", None, 88) + "\n" + save(im, f"kt_f_{out}-s", 560, 84)


def doc(k):  # 组件说明：整卡左边那张示意图
    im = Image.open(KIT / f"fl/card{k:02}.png").convert("RGB"); return save(im.crop((88, 88, 88 + 912, 88 + 624)), f"kt_doc{k:02}", None, 88)


def icon(name, src, w=192):  # 天猫、京东图标：原图四角透明，转 webp 保留透明
    im = Image.open(KIT / src).convert("RGBA"); im = im.resize((w, w), Image.LANCZOS); f = IMG / f"{name}.webp"; im.save(f, "WEBP", quality=90, method=6)
    return f"{name:14} {w}x{w} {f.stat().st_size // 1024}KB"


# 每个品牌三块，都挑没有灰色占位图的；第一块都是热销榜（645 高），同一套骨架换三套皮肤
FLOORS = [("nk1", "nk_hot"), ("nk2", "nk_sport_e"), ("nk3", "nk_cal_tm"), ("kd1", "kd_hot"), ("kd2", "kd_new"), ("kd3", "kd_zone"), ("jd1", "jd_hot"), ("jd2", "jd_color"), ("jd3", "jd_sale")]
jobs = [(run, ("kt_run", (0, 152, 4096, 1867), 2580)), (run, ("kt_run_m", (1000, 0, 2800, 2000), 1080)), (runner, ("kt_runner", 900)), (icon, ("kt_tmall", "dock1_a.png")), (icon, ("kt_jd", "dock1_b.png"))]
jobs += [(mask, (k,)) for k in "hml"] + [(floor, (f,)) for f in FLOORS] + [(doc, (k,)) for k in range(1, 11)]
with ThreadPoolExecutor(8) as ex:
    for r in ex.map(lambda j: j[0](*j[1]), jobs): print(r)


def paths(name, src, keep, box=None):  # 只留需要的形状，去掉导出时带的底色矩形和分组
    t = (KIT / src).read_text(encoding="utf-8"); vb = box or re.search(r'viewBox="([^"]+)"', t)[1]
    body = "".join(re.sub(r'\s+id="[^"]*"', "", x) for x in re.findall(r"<(?:path|rect)\b[^>]*/>", t) if keep(x)); assert body, name
    w, h = vb.split()[2:]; f = SVG / f"{name}.svg"
    f.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="{vb}" fill="none">{body}</svg>', encoding="utf-8", newline="\n"); print(f"{name:14} {vb}  {f.stat().st_size}B")


paths("kt_title", "title.svg", lambda x: x.startswith("<path"))
paths("kt_new", "new.svg", lambda x: "3CCD49" in x or x.startswith("<path"))
for n in ("nike", "jordan", "kids", "acg"): paths(f"kt_{n}", f"ic_{n}.svg", lambda x: True)

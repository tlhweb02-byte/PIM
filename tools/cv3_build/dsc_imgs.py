# DESCENTE 板块的图：从切好的原图（和 Figma 第 36～42 屏同一批）转成 webp。python -X utf8 dsc_imgs.py <切图目录> <输出 img 目录>
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image
S, O = Path(sys.argv[1]), Path(sys.argv[2])
J = [("cover", "hero_dsc", 2400, 80, None), ("cover", "hero_dsc_m", 1000, 80, "m")]
J += [(f"mood{i}", f"dsc_v{i}", w, 82, None) for i, w in ((1, 1700), (2, 1000), (3, 1000))]
J += [(f"col{i}", f"dsc_p{i}", 624, 82, None) for i in range(1, 6)]
J += [(f"ski{i}", f"dsc_s{i}", 750, 84, None) for i in range(2, 7)]
J += [(n, f"dsc_{n}", 750, 84, None) for n in ("sb1", "sb2", "sb4", "red1", "red2", "red3")]
J += [(f"at{i}", f"dsc_a{i}", 624, 82, None) for i in (1, 2)]
J += [(f"p_{n}", f"dsc_{n}", 9999, 88, None) for n in ("hot", "share", "two", "three", "tab", "mall", "cat")]
J += [(f"ban{i}", f"dsc_b{i}", 640, 82, None) for i in range(1, 6)]
J += [(f"gift{i}", f"dsc_g{i}", 750, 84, None) for i in range(1, 4)]
J += [(f"cat{i}", f"dsc_c{i}", 624, 82, None) for i in range(1, 6)]
def one(a):
    n, o, w, q, m = a; im = Image.open(S / f"{n}.jpg").convert("RGB")
    if m: im = im.crop((1370, 330, 2370, 1625))  # 手机封面：裁掉上面的天空，人往上提，不被文字压住
    if im.width > w: im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    f = O / f"{o}.webp"; im.save(f, "WEBP", quality=q, method=6); return o, im.size, f.stat().st_size // 1024
with ThreadPoolExecutor(6) as ex: R = list(ex.map(one, J))
for r in R: print(*r, "KB")
print(len(R), "张，共", sum(r[2] for r in R), "KB")

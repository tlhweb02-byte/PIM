# 页面上显示得小、原图却很大的，另做一份刚好够用的小图 img/<名字>-s.webp（按 1440～2560 电脑屏、平板、手机里最清楚的一档算，再留一点悬停放大的余量）。
# build.py 看到有 -s 的就换上；能点开的长图（c 开头）点开看的仍是原图。只读上一版成品，不改动：python -X utf8 thumbs.py base img
import sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

SRC, OUT = Path(sys.argv[1]) / "img", Path(sys.argv[2])
WIDTH = {
    **{f"c{p}_{i}": 240 for p in (31, 37, 42) for i in (1, 2, 3)},  # 配饰的长图，一张只显示约 110 像素宽
    **{f"c35_{i}": 512 for i in (1, 2, 3)}, **{f"c17_{i}": 540 for i in (1, 2, 3)},
    **{f"o{p}_{i}": 160 for p in (17, 31, 37, 42) for i in (1, 2, 3)},  # 设计要点前面的小圆图
}


def one(a):
    n, w = a
    im = Image.open(SRC / f"{n}.webp"); im.load()
    assert im.width > w * 1.3, (n, im.size)
    im = im.convert("RGBA" if "A" in im.getbands() else "RGB").resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    f = OUT / f"{n}-s.webp"; im.save(f, "WEBP", quality=84, method=6)
    return n, (SRC / f"{n}.webp").stat().st_size, f.stat().st_size


with ThreadPoolExecutor(8) as ex:
    r = list(ex.map(one, WIDTH.items()))
print(len(r), "张小图，", sum(a for _, a, _ in r) // 1024, "KB →", sum(b for *_, b in r) // 1024, "KB")
bad = [x for x in r if x[2] > x[1] * .8]
assert not bad, bad

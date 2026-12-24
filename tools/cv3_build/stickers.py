"""封面的七张贴纸：python -I -X utf8 stickers.py <src/stickers.json> <输出目录 src/svg>
轮廓来自设计稿（Figma、UGG、TUMI、Ray-Ban、Oakley、Nike）和 simple-icons（Claude，CC0 1.0），都是矢量，放大不糊。
旋转角度直接写进图里，不用 CSS 转：贴纸一直在上下浮动，用 CSS 转的话普通屏幕上文字边缘会发虚。
build.py 从 viewBox 读宽高来算位置，改角度、留白后重跑这里再重新生成就行。"""
import json, math, re, sys
from pathlib import Path

D = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")); OUT = Path(sys.argv[2])
n2 = lambda v: f"{v:.2f}".rstrip("0").rstrip(".").replace("-0.", "-.").removeprefix("0") or "0"


def pts(d):  # 路径上的点（曲线取样），只用来量边界；这些轮廓只有 M L H V C Z 和相对写法 m l h v c z
    x = y = sx = sy = 0; out = []
    for c, a in re.findall(r"([MLHVCZmlhvcz])([^MLHVCZmlhvcz]*)", d):
        v = [float(t) for t in re.findall(r"-?(?:\d+\.?\d*|\.\d+)(?:e-?\d+)?", a)]; r = c.islower(); k = c.upper()
        if k == "Z": x, y = sx, sy; continue
        step = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6}[k]; assert v and len(v) % step == 0, (c, a[:60])
        for i in range(0, len(v), step):
            q = v[i:i + step]; ox, oy = (x, y) if r else (0, 0)
            if k == "H": x = q[0] + ox
            elif k == "V": y = q[0] + oy
            elif k == "C":
                p = [(x, y)] + [(q[j] + ox, q[j + 1] + oy) for j in (0, 2, 4)]
                for t in (.2, .4, .6, .8):
                    w = ((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3); out.append(tuple(sum(a * b[e] for a, b in zip(w, p)) for e in (0, 1)))
                x, y = p[3]
            else:
                x, y = q[0] + ox, q[1] + oy
                if k == "M" and i == 0: sx, sy = x, y
            out.append((x, y))
    return out


def box(ds): p = [q for d in ds for q in pts(d)]; return min(a for a, _ in p), min(b for _, b in p), max(a for a, _ in p), max(b for _, b in p)


def mark(k, h, cx, cy, fill):  # 一组轮廓：缩放到高 h，中心放在 (cx, cy)
    g = D[k]; ds = [p[1] for p in g]; x0, y0, x1, y1 = box(ds); s = h / (y1 - y0)
    body = "".join(f'<path{" fill-rule=" + chr(34) + "evenodd" + chr(34) if r == "EVENODD" else ""} fill="{f or fill}" d="{d}"/>' for r, d, f in ((*p, None)[:3] for p in g))
    return f'<g transform="translate({n2(cx - (x0 + x1) / 2 * s)} {n2(cy - (y0 + y1) / 2 * s)}) scale({s:.5f})">{body}</g>', (x1 - x0) * s


def save(name, w, h, rot, body, edge):  # edge：原位的外轮廓点，用来算转过以后的边界
    a = math.radians(rot); c, s = math.cos(a), math.sin(a); p = [((x - w / 2) * c - (y - h / 2) * s, (x - w / 2) * s + (y - h / 2) * c) for x, y in edge]
    x0, x1, y0, y1 = min(q[0] for q in p) - .5, max(q[0] for q in p) + .5, min(q[1] for q in p) - .5, max(q[1] for q in p) + .5
    W, H = x1 - x0, y1 - y0
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{n2(W)}" height="{n2(H)}" viewBox="0 0 {n2(W)} {n2(H)}"><g transform="translate({n2(-x0)} {n2(-y0)}) rotate({rot}) translate({n2(-w / 2)} {n2(-h / 2)})">{body}</g></svg>\n'
    (OUT / f"chip_{name}.svg").write_text(svg, encoding="utf-8", newline="\n"); print(name, f"{W:.0f}×{H:.0f}", len(svg), "字节")


def corners(w, h, r):  # 圆角矩形的外轮廓
    o = []
    for cx, cy, a0 in ((w - r, r, -90), (w - r, h - r, 0), (r, h - r, 90), (r, r, 180)): o += [(cx + r * math.cos(math.radians(a0 + t)), cy + r * math.sin(math.radians(a0 + t))) for t in range(0, 91, 15)]
    return o


def card(name, w, h, r, rot, fill, body, line=""):  # line：贴着边的一道细线
    line = line and f'<rect x=".75" y=".75" width="{w - 1.5}" height="{h - 1.5}" rx="{r - .75}" fill="none" stroke="{line}" stroke-width="1.5"/>'
    save(name, w, h, rot, f'<rect width="{w}" height="{h}" rx="{r}" fill="{fill}"/>' + line + body, corners(w, h, r))


def bare(name, h, rot, fill):  # 没有底的标志
    k = D[name]; x0, y0, x1, y1 = box([p[1] for p in k]); s = h / (y1 - y0); w = (x1 - x0) * s
    b, _ = mark(name, h, w / 2, h / 2, fill); save(name, w, h, rot, b, [((x - x0) * s, (y - y0) * s) for p in k for x, y in pts(p[1])])


def row(ks, h, cx, cy, gap):  # 几个标志横排、整体居中；ks: (名字, 高, 中心比行中线低多少, 颜色)
    ws = [mark(k, hh, 0, 0, f)[1] for k, hh, _, f in ks]; x = cx - (sum(ws) + gap * (len(ws) - 1)) / 2; o = ""
    for (k, hh, dy, f), w in zip(ks, ws): o += mark(k, hh, x + w / 2, cy + dy, f)[0]; x += w + gap
    return o


bare("figma", 132, 0, None)  # 设计稿里的标志自带约 -8°
bare("claude", 132, 0, "#d97757")
bare("nike", 112, 0, "#111")
bare("oakley", 48, -28, "#111")
card("ugg", 248, 104, 14, -7, "#b4a28b", row([("ugg_shoe", 28, 11, "#fff"), ("ugg", 62, 0, "#fff")], 104, 124, 52, 12))
card("tumi", 256, 92, 14, 5, "#2c2e33", row([("tumi_case", 31, 4, "#cfd3da"), ("tumi", 41, 0, "#fff")], 92, 128, 46, 16), "rgba(255,255,255,.2)")  # 设计稿是半透明浅灰底，在这里的白背景上看不见，改成深灰底
card("rb", 344, 100, 14, -4, "#fff", mark("rb", 62, 172, 53, "#e65581")[0] + mark("rb_glass", 10.4, 172, 50, "#111")[0])

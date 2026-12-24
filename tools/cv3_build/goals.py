"""第三版去掉了「目标一」，剩下三个目标顺成一、二、三：标题是转成轮廓的 svg，这里只换序号那个字，其余轮廓不动。
<装了 fontTools 的 python> -I -X utf8 goals.py <cv2 的 svg 目录> <Glow Sans SC Extended 目录> <输出目录>
目标二 → 一：t_goal1 和 t_goal2 的「目标X」同字重同字号，整段换成 t_goal1 的；目标四 → 三：换成 t_goal3 的并平移到原位；目标三 → 二：t_goal3 的「三」换成字体里的「二」。"""
import re, sys
from pathlib import Path
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.svgLib.path import parse_path
from fontTools.ttLib import TTFont
SVG, GLOW, OUT = map(Path, sys.argv[1:4]); OUT.mkdir(parents=True, exist_ok=True)
rd = lambda k: (SVG / f"t_goal{k}.svg").read_text(encoding="utf-8")
PAT = re.compile(r'(<path id="stroke0_\w+" d=")([^"]+)(")')
def goal(s): m = PAT.findall(s); assert len(m) == 1, len(m); return m[0][1]
def subs(d): return [x for x in re.split(r"(?=M)", d) if x.strip()]
def box(d): p = BoundsPen(None); parse_path(d, p); return p.bounds
def shift(d, dx, dy):
    q = SVGPathPen(None, ntos=lambda v: f"{v:.4f}".rstrip("0").rstrip(".")); parse_path(d, TransformPen(q, (1, 0, 0, 1, dx, dy))); return q.getCommands()
def glyph(f, ch, k, dx, dy):  # 字体坐标 y 轴朝上，svg 朝下
    gs = f.getGlyphSet(); q = SVGPathPen(gs, ntos=lambda v: f"{v:.4f}".rstrip("0").rstrip(".")); gs[f.getBestCmap()[ord(ch)]].draw(TransformPen(q, (k, 0, 0, -k, dx, dy))); return q.getCommands()
def gbox(f, ch): gs = f.getGlyphSet(); p = BoundsPen(gs); gs[f.getBestCmap()[ord(ch)]].draw(p); return p.bounds
g1, g2, g3, g4 = (rd(k) for k in (1, 2, 3, 4)); d1, d2, d3, d4 = map(goal, (g1, g2, g3, g4))
n = [len(subs(d)) for d in (d1, d2, d3, d4)]; assert n == [10, 11, 12, 13], n
near = lambda a, b, tol: all(abs(x - y) < tol for x, y in zip(a, b))

# 目标二 → 目标一
a, b = box(subs(d1)[0]), box(subs(d2)[0]); assert near(a, b, .1), (a, b)
o1 = shift(d1, b[0] - a[0], b[1] - a[1])
# 目标四 → 目标三
a, b = box(subs(d3)[0]), box(subs(d4)[0]); assert abs((a[2] - a[0]) - (b[2] - b[0])) < .1, (a, b)
o3 = shift(d3, b[0] - a[0], b[1] - a[1])
# 目标三 → 目标二：先用「三」把字号和基线对出来，再放「二」
f = TTFont(GLOW / "GlowSansSC-Extended-ExtraBold.otf"); three = box("".join(subs(d3)[-3:])); q = gbox(f, "三")
k = (three[2] - three[0]) / (q[2] - q[0]); ky = (three[3] - three[1]) / (q[3] - q[1]); assert abs(k / ky - 1) < .004, (k, ky)
dx, dy = three[0] - k * q[0], three[3] + k * q[1]
test = box(glyph(f, "三", k, dx, dy)); assert near(test, three, .25), (test, three)
o2 = "".join(subs(d3)[:-3]) + glyph(f, "二", k, dx, dy)
for name, s, d in (("t_goal2", g2, o1), ("t_goal3", g3, o2), ("t_goal4", g4, o3)):
    t, c = PAT.subn(lambda m: m[1] + d + m[3], s); assert c == 1
    (OUT / f"{name}.svg").write_text(t, encoding="utf-8", newline="\n"); print(name, "序号部分的范围", [round(v, 2) for v in box(d)], "原", [round(v, 2) for v in box(goal(s))])
print("字号约", round(k * f["head"].unitsPerEm, 2))

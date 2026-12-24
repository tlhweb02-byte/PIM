"""Nike、AI 提效两章新字的字体补充子集。
用法：python -I -X utf8 font.py <cv 目录> <src 目录> <Glow Sans SC Extended 目录> <NotoSansSC-VF.ttf>
只收原子集里没有的字；输出 src/font/nk-*.woff2 和对应的 unicode-range（.txt）。"""
import json, re, sys
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools import subset
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.ttLib import newTable
CV, SRC, GLOW, NOTO = map(Path, sys.argv[1:5]); O = SRC / "font"; O.mkdir(exist_ok=True)
html = (SRC / "nike.html").read_text(encoding="utf-8"); floors = json.loads((SRC / "floors.json").read_text(encoding="utf-8"))
flat = lambda s: {c for c in re.sub(r"<[^>]+>", "", s) if ord(c) > 0x7e}
ai = (SRC / "ai.html").read_text(encoding="utf-8"); bp = Path(__file__).with_name("build.py").read_text(encoding="utf-8")
steps = re.findall(r'\(\d, "(.{2})", "(.+?)", ', bp); assert len(steps) == 6  # 工作台六步的文字写在 build.py 里
# 各字重用到的字（和 nike.css、cv.css 的字重对应）：400 全部；500 品牌页小字和三条规则；700 标题、阶段名、节点名、楼层名
text = {400: flat(html) | flat("".join(x[3] + x[4] for x in floors) + "运动鞋服") | flat(ai) | flat("".join(a + b for a, b in steps) + "一组网页工具，打开网页就能用除了作品集，这里还有"),
        500: flat("".join("".join(t) for t in re.findall(r'<p class="rv">(.*?)</p>|<div><span>(.*?)</span>|<li class="rv".*?<p>(.*?)</p>', html))),
        700: flat("".join(re.findall(r"<b>(.*?)</b>", html)) + "".join(x[3] for x in floors)) | flat("".join("".join(t) for t in re.findall(r"<(?:b|strong)\b[^>]*>(.*?)</(?:b|strong)>|<h[234][^>]*>(.*?)</h[234]>|<dt>(.*?)</dt>|<a href=.#more.>(.*?)<|class=\"(?:hd|on)\">(.*?)</(?:p|button)>", ai)) + "".join(a for a, _ in steps) + "¥小时分钟")}
heads = {c for t in re.findall(r'<h3 class="nk-h[^>]*>(.*?)</h3>', html) for c in re.sub(r"<[^>]+>", "", t) if ord(c) > 32}
have = lambda n: set(map(chr, TTFont(CV / "font" / n).getBestCmap()))
def to_glyf(f):  # CFF 轮廓转成 TrueType，和原来的 ext 子集一致，压缩后更小
    order, gs, g = f.getGlyphOrder(), f.getGlyphSet(), {}
    for n in order:
        p = TTGlyphPen(None); gs[n].draw(Cu2QuPen(p, 1.0, reverse_direction=True)); g[n] = p.glyph()
    del f["CFF "]
    if "VORG" in f: del f["VORG"]
    f["loca"] = newTable("loca"); t = f["glyf"] = newTable("glyf"); t.glyphOrder = order; t.glyphs = g
    f["maxp"].tableVersion = 0x00010000
    for k in ("maxZones", "maxTwilightPoints", "maxStorage", "maxFunctionDefs", "maxInstructionDefs", "maxStackElements", "maxSizeOfInstructions", "maxComponentElements"): setattr(f["maxp"], k, 1 if k == "maxZones" else 0)
    f["post"].formatType = 3.0; f.sfntVersion = "\x00\x01\x00\x00"
    for n in order: t[n].recalcBounds(t); f["hmtx"][n] = (f["hmtx"][n][0], getattr(t[n], "xMin", 0) or 0)
def save(f, chars, fam, name):
    o = subset.Options(); o.layout_features = []; o.hinting = False; o.notdef_outline = True; o.name_IDs = [1, 2]; o.drop_tables += ["vhea", "vmtx", "BASE", "GPOS", "GSUB", "GDEF", "DSIG", "VVAR", "STAT", "avar", "MVAR", "HVAR"]
    s = subset.Subsetter(o); s.populate(unicodes=map(ord, chars)); s.subset(f)
    miss = [c for c in chars if ord(c) not in f.getBestCmap()]; assert not miss, miss
    if "CFF " in f: to_glyf(f)
    f["name"].names = []; f["name"].setName(fam, 1, 3, 1, 0x409); f["name"].setName("Regular", 2, 3, 1, 0x409); f["name"].setName(fam, 4, 3, 1, 0x409)
    f.flavor = "woff2"; f.save(O / f"{name}.woff2")
    (O / f"{name}.txt").write_text(",".join(f"U+{ord(c):X}" for c in sorted(chars)), encoding="utf-8")
    print(name, len(chars), "字", (O / f"{name}.woff2").stat().st_size, "B", "".join(sorted(chars)))
for f in O.glob("nk-*"): f.unlink()
for w, style, need in ((600, "Medium", set("NikeAI提效")), (800, "ExtraBold", heads), (900, "Heavy", set("Nike01234567AI提效"))):
    new = need - have(f"ext-{w}.woff2")
    if new: save(TTFont(GLOW / f"GlowSansSC-Extended-{style}.otf"), new, "LH Ext", f"nk-ext-{w}")
for w in (400, 500, 700):
    new = text[w] - have(f"han-{w}.woff2")
    if not new: continue
    f = TTFont(NOTO); o = subset.Options(); o.layout_features = []; o.hinting = False; s = subset.Subsetter(o); s.populate(unicodes=map(ord, new)); s.subset(f)  # 先取子集再定字重，快很多
    save(instantiateVariableFont(f, {"wght": w}), new, "LH Han", f"nk-han-{w}")

"""第三版的字体子集：按页面实际用字重做，每个字重一个文件（原来的基础子集 + nk-* 补充子集合并，去掉不再出现的字，补上新字）。
先跑 glyphs.py 收集用字，再跑：
python -I -X utf8 font.py <原字体目录> <glyphs.json> <输出目录> <Glow Sans SC Extended 目录> <NotoSansSC-VF.ttf> <页面和脚本文件...>
字形来源和原子集逐点核对过，完全一致。"""
import json, re, sys
from pathlib import Path
from fontTools import subset
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable
from fontTools.varLib.instancer import instantiateVariableFont
OLD, USED, OUT, GLOW, NOTO = map(Path, sys.argv[1:6]); OUT.mkdir(parents=True, exist_ok=True)
O = json.loads(USED.read_text(encoding="utf-8")); files = [Path(p).read_text(encoding="utf-8") for p in sys.argv[6:]]
cjk = lambda s: {c for c in s if ord(c) >= 0x2e80}
# 脚本里的文字、写在 data-* 里的文字（跳转遮罩等）不在普通文本里，单独算上
js = "".join(re.sub(r"/\*.*?\*/|(?<![:\w])//[^\n]*", "", x, flags=re.S) for x in files[1:])  # 去掉注释，只留会显示的字符串
extra = cjk(js) | cjk("".join(re.findall(r'data-[a-z]+="([^"]*)"', files[0])))
have = lambda *n: set().union(*(set(map(chr, TTFont(OLD / f"{x}.woff2").getBestCmap())) for x in n if (OLD / f"{x}.woff2").exists()))
def used(ok): return {c for k, v in O.items() for f, w, cov in [k.split("|")] if ok(f, int(w), cov) for c in v}
def to_glyf(f):  # CFF 轮廓转成 TrueType，和原来的子集一致，压缩后更小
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
def save(name, fam, chars, src, wght=None):
    f = TTFont(src); there = set(map(chr, f.getBestCmap())); miss = {c for c in chars if c not in there}; chars = chars - miss
    o = subset.Options(); o.layout_features = ["kern", "ccmp", "locl"] if wght else []; o.hinting = False; o.notdef_outline = True; o.name_IDs = [1, 2]
    o.drop_tables += ["vhea", "vmtx", "BASE", "GDEF", "DSIG", "VVAR"] + ([] if wght else ["GPOS", "GSUB"])
    s = subset.Subsetter(o); s.populate(unicodes=map(ord, chars)); s.subset(f)
    if wght: f = instantiateVariableFont(f, {"wght": wght})
    if "CFF " in f: to_glyf(f)
    old = TTFont(OLD / f"{name}.woff2")
    for t, ks in (("hhea", ("ascent", "descent", "lineGap")), ("OS/2", ("sTypoAscender", "sTypoDescender", "sTypoLineGap", "usWinAscent", "usWinDescent", "fsSelection", "usWeightClass"))):
        for k in ks: setattr(f[t], k, getattr(old[t], k))  # 行高数据沿用原文件，混排时基线不变
    f["name"].names = []; f["name"].setName(fam, 1, 3, 1, 0x409); f["name"].setName("Regular", 2, 3, 1, 0x409); f["name"].setName(fam, 4, 3, 1, 0x409)
    f.flavor = "woff2"; f.save(OUT / f"{name}.woff2")
    print(name, "原", sum((OLD / f"{p}{name}.woff2").stat().st_size for p in ("", "nk-") if (OLD / f"{p}{name}.woff2").exists()), "→", (OUT / f"{name}.woff2").stat().st_size, "B，", len(chars), "字，新增", "".join(sorted(chars - have(name, "nk-" + name)))[:80], ("源字体没有 " + "".join(sorted(miss))) if miss else "")
LAT = lambda n: {c for c in have(n) if ord(c) < 0x2e80}
ext = {600: used(lambda f, w, c: f == "LH Ext" and w < 700), 800: used(lambda f, w, c: f == "LH Ext" and 700 <= w < 850), 900: used(lambda f, w, c: f == "LH Ext" and w >= 850)}
for w, st in ((600, "Medium"), (800, "ExtraBold"), (900, "Heavy")): save(f"ext-{w}", "LH Ext", ext[w] | LAT(f"ext-{w}"), GLOW / f"GlowSansSC-Extended-{st}.otf")
sel = {400: lambda w: w < 500, 500: lambda w: 500 <= w < 600, 700: lambda w: w >= 600}
for w, ok in sel.items():
    # 黑体排在各套特色字体后面兜底：特色字体已经有的字不用再收
    need = used(lambda f, x, c: ok(x) and f not in ("LH Ext", "LH Wide")) | (used(lambda f, x, c: ok(x) and f == "LH Wide") - have("wide-700", "wide-900")) | (extra if w == 400 else cjk(js))
    save(f"han-{w}", "LH Han", {c for c in need if ord(c) >= 0x2e80 or c in have(f"han-{w}", f"nk-han-{w}")} | LAT(f"han-{w}"), NOTO, w)
save("han-cover", "LH Cover", have("han-cover") | cjk("".join(used(lambda f, w, c: c == "LH Cover"))), NOTO, 400)

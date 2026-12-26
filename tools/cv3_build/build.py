"""生成 /cv3：/cv2 的精简版，顺序是 Nike → AI 提效 → UGG → 专业运动（DESCENTE、Arena 合成一章）→ 高端配饰（TUMI、Ray-Ban、Oakley 合成一章）。Arena、UGG、AI 收短，Nike 加两段，再用 NIKE UI Kit 的四屏换掉「贯穿所有楼层的三件事」。
去掉了用户在设计稿里移走的四处：UGG 的「目标一」、AI 大赛、扫码体验、结尾的培训。
用法：python -X utf8 build.py <cv2 目录> <源文件目录 src> <新增图片目录 img> <输出目录>
文字、数字、图片都用 cut() 从 /cv2 的页面里原样截取再重新排版，不手抄；/cv2 改版后截不到会直接报错。
输出目录会整个重建。字体（src/font/*.woff2）按实际用字由 glyphs.py + font.py 生成。"""
import hashlib, re, shutil, sys
from pathlib import Path
CV, SRC, IMG, OUT = map(Path, sys.argv[1:5])
rd = lambda p: Path(p).read_text(encoding="utf-8")
clean = lambda s: re.sub(r"\?v=\w{8}", "", s).replace("/cv2/", "/cv3/")
def put(s, old, new, n=1):  # 原文必须正好出现 n 次，免得 /cv2 改版后悄悄插错位置
    assert s.count(old) == n, f"找到 {s.count(old)} 处，应为 {n} 处：{old[:90]}"
    return s.replace(old, new)
def cut(s, a, b, k=0):  # 从第 k 个 a 开始，截到其后第一个 b（两头都含）
    i = -1
    for _ in range(k + 1): i = s.index(a, i + 1)
    return s[i:s.index(b, i) + len(b)]
def inner(s, a, b, k=0): return cut(s, a, b, k)[len(a):-len(b)]
def secs(s): return re.findall(r"<section\b.*?</section>", s, re.S)
def pick(s, key):  # 含 key 的那一个版块
    r = [x for x in secs(s) if key in x[:x.index(">") + 1]]; assert len(r) == 1, (key, len(r)); return r[0]
still = lambda s: s.replace(' class="rv"', "").replace(' rv"', '"')  # 去掉单独的出现动画，跟着整张卡片一起出现
btns = lambda s, cls: re.findall(rf'<button class="{cls}".*?</button>', s, re.S)
def one(s, pat): r = re.findall(pat, s, re.S); assert len(r) == 1, (pat, len(r)); return r[0]
src = lambda n: rd(SRC / n)
def fill(t, **k):
    for a, b in k.items(): t = put(t, "{{" + a + "}}", b, t.count("{{" + a + "}}") or 1)
    assert "{{" not in t, re.findall(r"\{\{\w+\}\}", t); return t

h = clean(rd(CV / "index.html"))
at = [m.start() for m in re.finditer('<div class="chapter[^"]*"', h)]; end = h.index('<section class="sec end" id="end"'); assert len(at) == 7
UGG, NIKE, ARENA, TUMI, RB, OAK, AI = (h[a:b].rstrip() for a, b in zip(at, at[1:] + [end]))
head, tail = h[:at[0]], h[h.index('<section class="more" id="more"'):]
for n, s in dict(ugg=UGG, nike=NIKE, arena=ARENA, tumi=TUMI, rayban=RB, oakley=OAK, ai=AI).items(): assert f'id="{n}"' in s, n

# ---- 几个反复用到的小块 ----
def ratio(b): w, hh = map(int, re.search(r'width="(\d+)" height="(\d+)"', b).groups()); return f"{w / hh:.4f}"
def row(s):  # 三张视觉图排成一行，等高
    g = btns(s, "shot clip"); assert len(g) == 3
    return '<section class="sec g-sec"><div class="g-row">' + "".join(b.replace("<button ", f'<button style="--ar:{ratio(b)}" ', 1) for b in g) + "</div></section>"
def nums(s, k=0): return still(cut(s, '<div class="nums', "</div></div>", k))
def pages(s, tag=""):  # 五列页面：比卡片宽，电脑端随滚动横移，手机上横滑
    g = btns(s, "col"); assert len(g) == 5
    g = [re.sub(r' data-drift="[^"]*"', "", b).replace('class="col"', 'class="tp-pg"') for b in g]
    return f'<div class="tp-pages"{tag}>' + "".join(g) + "</div>"
def longs(s):  # 三张长图的缩略图，点开看完整的
    g = btns(s, "pil"); assert len(g) == 3
    return '<div class="tp-lg">' + "".join(re.sub(r' data-(?:tip|drift)="[^"]*"', "", b).replace('class="pil"', 'class="tp-l"').replace("<button ", f'<button aria-label="看长图：{one(b, chr(34).join(["alt=", "(.*?)", ""]))}" ', 1) for b in g) + '<span aria-hidden="true">点击看长图</span></div>'
def feats(s):  # 三个亮点：小圆图加名称
    r = re.findall(r'<div class="feat rv"[^>]*><div>(<img .*?>)</div><span>(.*?)</span></div>', s); assert len(r) == 3
    return '<ul class="tp-ft">' + "".join(f"<li>{im}{t}</li>" for im, t in r) + "</ul>"
def sents(s, *k):  # 从正文里取第 k 句（保留加粗）；按句号切，标签不配对就报错
    b = inner(s, '<p class="body rv">', "</p>").replace("<br>", ""); p = re.findall(r".*?。(?:</strong>)?", b); t = "".join(p[i] for i in k)
    assert t.count("<strong>") == t.count("</strong>"), t; return f'<p class="body">{t}</p>'
def phone(s, name, x, y, w, drift, mouse, z=1):
    im = one(s, rf'(<img src="/cv3/img/{name}\.webp".*?>)')
    return f'<div class="tp-p" style="--x:{x};--y:{y};--w:{w};z-index:{z}" data-drift="{drift}" data-mouse="{mouse}">{im}</div>'
def bg(s, name): return '<div class="tp-bg">' + one(s, rf'(<img src="/cv3/img/{name}\.webp".*?>)') + "</div>"
title = lambda s, svg: one(s, rf'(<h3 class="art wipe "><img src="/cv3/svg/{svg}\.svg".*?</h3>)')
ARROW = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14m-6-6 6 6 6-6"/></svg>'

# ---- 高端配饰：TUMI、Ray-Ban、Oakley 三个品牌一章 ----
def brand(s, bid, name, kind, hero, pos):
    t = still(inner(s, '<div class="brand-txt">', '<p class="note'))
    im = one(s, rf'(<img src="/cv3/img/{hero}\.webp".*?>)')
    return f'<article class="lx-i {bid}"><div class="lx-b">{im}</div><div class="lx-t rv" style="--d:{pos}"><p class="lx-k">{kind}</p>{t}</div><a class="lx-go" href="#{bid}" aria-label="看 {name} 的专题">{ARROW}</a></article>'
kinds = dict(re.findall(r'class="icard tilt rv k-(\w+)".*?<small>(.*?)</small>', h))
note = still(cut(TUMI, '<p class="note', "</p>"))
assert note in still(RB) and note in still(OAK)  # 三家的注释是同一句
strip = "".join(f'<li style="--ar:{ratio(b)}">' + b.replace("shot clip", "plain").replace("<img ", "<img draggable=false ") + "</li>" for s in (TUMI, RB, OAK) for b in btns(s, "shot clip"))
strip = re.sub(r'data-lb="\w+_1"', 'data-lb="lux"', strip); assert strip.count('data-lb="lux"') == 9
def wide(s, svg, *k):  # 宽卡：标题、一两句说明、数字、五列页面
    ac = one(s, r'<section class="sec cols" style="(--ac:#\w+)"')
    return f'<article class="tp tp-w rv" style="{ac}"><div class="tp-h"><div>{title(s, svg)}{sents(s, *k)}</div>{nums(s)}</div>{pages(s, " data-pan")}</article>'
cols = pick(TUMI, "sec cols"); st = pick(TUMI, "stage inv")
t1 = wide(cols, "t_618", 0, 2)
t2 = ('<article class="tp tp-n rv" style="--d:1">' + bg(st, "bg_30") + phone(st, "p30a", 40, 232, 330, .05, 12) + phone(st, "p30b", 226, 96, 350, -.05, -16, 2) + longs(TUMI)
      + '<div class="tp-logo">' + one(st, r'(<img src="/cv3/svg/logo_tumi_mc\.svg".*?>)') + '</div><div class="tp-t"><h3>' + one(st, r"<b>(TUMI × McLaren Campaign)</b>") + "</h3>" + sents(TUMI[TUMI.index("story night"):], 0) + nums(st) + feats(TUMI) + "</div></article>")
rev = pick(RB, 'class="rev"'); r6 = pick(RB, "rb618")
r1 = ('<article class="tp tp-n rev3 rv">' + bg(rev, "hero_rev") + longs(RB[RB.index('class="rev"'):]) + '<div class="lens" data-mouse="-20">' + one(rev, r'(<img src="/cv3/img/lens\.webp".*?>)') + "</div>"
      + '<div class="tp-t">' + still(cut(rev, "<h3", "</h3>")) + sents(RB[RB.index("story night"):], 1) + nums(rev) + feats(RB) + "</div></article>")
r2 = ('<article class="tp tp-w tp-red rv" style="--d:1">' + bg(r6, "bg_34") + '<div class="tp-h"><div>' + title(r6, "t_rb618") + '<p class="tp-tags">' + still(one(r6, r'<p class="rv">(.*?)</p>')) + "</p></div></div>"
      + '<div class="tp-4">' + "".join(re.findall(r'<div class="bob".*?</div>', r6)) + '</div><div class="tp-foot">' + sents(RB[RB.index("story wide"):], 1) + longs(RB[:RB.index('class="rev"')]) + "</div></article>")
ocol = pick(OAK, "sec cols"); ost = pick(OAK, "stage inv")
o1 = wide(ocol, "t_oak", 0, 1)
o2 = ('<article class="tp tp-n rv" style="--d:1">' + bg(ost, "bg_41") + phone(ost, "p41a", 46, 196, 190, .04, 8) + phone(ost, "p41b", 196, 150, 190, 0, -8, 2) + phone(ost, "p41c", 346, 104, 190, -.04, -16, 3) + longs(OAK)
      + '<div class="tp-logo wh">' + one(ost, r'(<img src="/cv3/svg/logo_oakley\.svg".*?>)') + '</div><div class="tp-t"><h3>' + one(ost, r"<b>(BIKE Campaign)</b>") + "</h3>" + sents(OAK[OAK.index('class="sec story'):], 0) + nums(ost) + feats(OAK) + "</div></article>")
rows = lambda bid, name, a, b, cls="": f'<section class="sec tps{cls}" id="{bid}" data-title="{name}"><div class="tp-row">{a}{b}</div></section>'
LUX = ('<div class="chapter"><section class="brand lx" id="lux" data-title="高端配饰"><div class="lx-g">'
       + brand(TUMI, "tumi", "TUMI", kinds["tumi"], "hero_tumi", 0) + brand(RB, "rayban", "Ray-Ban", kinds["rayban"], "hero_rb", 1) + brand(OAK, "oakley", "Oakley", kinds["oakley"], "hero_oakley", 2)
       + f'</div>{note.replace("note", "note lx-n")}</section>\n<section class="sec lx-s"><div class="strip" data-rail><ul>{strip}</ul><ul aria-hidden="true">{strip}</ul></div></section>\n'
       + rows("tumi", "TUMI", t1, t2) + "\n" + rows("rayban", "Ray-Ban", r1, r2, " flip") + "\n" + rows("oakley", "Oakley", o1, o2, " last") + "</div>")

# ---- Arena：问题 → 方案 → 结果 ----
slim = lambda s: s.replace('class="part ', 'class="part slim ', 1)
def full(s, svg, *k):  # 通栏卡：左边文字，右边五列页面
    ac = one(s, r'<section class="sec cols" style="(--ac:#\w+)"')
    return f'<article class="tp tp-w tp-f rv" style="{ac}"><div class="tp-h"><div>{title(s, svg)}{sents(s, *k)}</div>{nums(s)}</div>{pages(s)}</article>'
bgp, oldp, sv = pick(ARENA, "dark bgp"), pick(ARENA, "dark oldp"), pick(ARENA, "dark survey")
mq = re.findall(r'<div class="mq" style="--s:\d+s;--dir:(?:normal|reverse);--o:-\.\d+"><ul>(.*?)</ul>', sv); assert len(mq) == 5
def lane(sec, d, *k): u = "".join(mq[i] for i in k); return f'<div class="mq" style="--s:{sec}s;--dir:{d};--o:-.2"><ul>{u}</ul><ul aria-hidden="true">{u}</ul></div>'
lanes = lane(104, "normal", 0, 2) + lane(122, "reverse", 1, 3, 4); assert lanes.count("<li>") == 36  # 18 条反馈都在，两行跑马灯
AQ = ('<section class="dark nk-top aq"><div class="aq-g"><div class="aq-l">' + inner(bgp, "<section class=\"dark bgp\"><div>", '<p class="label">')
      + '</div><div class="aq-r">' + cut(oldp, '<p class="label">', "</p>") + inner(oldp, '<div class="center">', "</div>") + cut(oldp, '<div class="olds">', "</figure></div>") + "</div></div>"
      + '<div class="aq-s">' + cut(sv, "<h3", "</h3>").replace("<br>", "") + cut(sv, '<div class="whys">', "</b></div></div>") + f'</div><div class="mqs">{lanes}</div>' + cut(sv, "<footer>", "</footer>") + "</section>")
newp, n = re.subn(r'(<div class="side(?: r)?"><h4 .*?</h4>)(.*?</button>)(?=</div>)', r'\1<div class="hots">\2</div>', pick(ARENA, "sec newp"), flags=re.S); assert n == 2 and newp.count('class="hot rv"') == 5
ARENA3 = "\n".join(['<div class="chapter">' + pick(ARENA, "brand l"), row(ARENA), slim(pick(ARENA, "part blue")), AQ, newp, pick(ARENA, "dark data"),
                    '<section class="sec nk-top tps one">' + full(pick(ARENA, "sec cols"), "t_88", 0, 1) + "</section></div>"])

# ---- UGG ----
# 「目标一」、AI 大赛、扫码体验三屏不放
g3, g4, jd, col, camp = pick(UGG, "sec goal3"), pick(UGG, "sec goal4"), pick(UGG, "sec cols"), pick(UGG, 'stage inv"'), pick(UGG, "stage inv dim low wall")
g3 = put(put(g3, '<div class="steps">', '<div class="g3-g"><div class="steps">'), "</div></section>", "</div></div></section>")
g4 = put(g4, cut(g4, '<div class="g3-h">', "</div>") + cut(g4, '<p class="body rv">', "</p>"), '<div class="g4-h">' + title(g4, "t_goal4") + cut(g4, '<p class="body rv">', "</p>") + cut(g4, '<p class="label">', "</p>") + "</div>")
tools = cut(g4, '<div class="bx tools rv">', "</div>")
g4 = put(g4, "</div></div>" + tools, "</div>" + tools.replace("bx tools rv", "tools") + "</div>")
g2 = put(pick(UGG, "sec goal2"), 'class="sec goal2"', 'class="sec nk-top goal2"')
g2 = put(put(g2, '<div class="bx color rv">', '<div class="bx2"><div class="bx color rv">'), '<div class="bx space rv">', '</div><div class="bx space rv">')
story = UGG[UGG.index('class="sec story'):]
u1 = wide(jd, "t_jd", 0, 1)
u2 = ('<article class="tp tp-n ug2 rv" style="--d:1">' + bg(col, "bg_13") + phone(col, "p13a", 20, 330, 390, .05, 12) + phone(col, "p13b", 270, 150, 460, -.05, -16, 2)
      + '<div class="tp-logo">' + one(col, r'(<img src="/cv3/svg/logo_ugg\.svg".*?>)') + '</div><div class="tp-t"><h3>' + "<br>".join(re.findall(r"<b>(.*?)</b>", cut(col, '<div class="so b">', "</div>"))) + "</h3></div></article>")
def cph(name, x, y, w, drift, mouse, z): return phone(camp, name, x, y, w, drift, mouse, z)
CAMP = ('<section class="cf nk-top"><div class="stage-bg">' + one(camp, r'(<img src="/cv3/img/bg_16\.webp".*?>)') + '</div><div class="cf-v">' + cph("p16a", 60, 350, 456, .05, 10, 1) + cph("p16c", 627, 350, 456, .05, 10, 1) + cph("p16b", 174, 207, 960, -.03, -14, 2)
        + '</div><div class="cf-t rv"><div class="cf-h">' + one(camp, r'(<img src="/cv3/svg/logo_ugg\.svg".*?>)') + cut(camp, '<p class="label">', "</p>") + "</div><h3>" + one(camp, r"<b>(UGG Campaign)</b>") + "</h3>" + sents(story, 0, 1)
        + '<div class="nums">' + cut(camp, '<div class="num">', "</b></div>") + "</div>" + feats(UGG) + longs(UGG) + "</div></section>")
UGG3 = "\n".join(['<div class="chapter">' + pick(UGG, "brand l"), row(UGG), slim(pick(UGG, "part gold")), g2, g3, g4,
                  '<section class="sec tps last ugr"><div class="tp-row">' + u1 + u2 + "</div></section>", pick(UGG, "sec ips"), CAMP + "</div>"])
# 剩下的三个目标顺成一、二、三。标题是转成轮廓的 svg，换了序号的在 src/svg（goals.py 生成，文件名沿用 /cv2 的）
for k, (a, b) in enumerate((("二", "一"), ("三", "二"), ("四", "三")), 1): UGG3 = put(put(UGG3, f'alt="目标{a} ', f'alt="目标{b} '), f">target {k + 1}<", f">target {k}<")
assert "目标四" not in UGG3 and UGG3.count("目标一") == UGG3.count("目标二") == UGG3.count("目标三") == 1

# ---- Nike：画廊排成一行，另加两段：七种比例、四套楼层模板；「贯穿所有楼层的三件事」换成 NIKE UI Kit 四屏 ----
ruler = cut(pick(NIKE, "nk-show"), '<div class="nk-ruler"', "<i></i></div>")
def im3(name, w, h, alt, more=""): return f'<img src="/cv3/img/{name}.webp" width="{w}" height="{h}" alt="{alt}" loading="lazy" decoding="async"{more}>'
RA = [("2x1", 1800, 900), ("16x9", 1700, 954), ("1x1", 1116, 1116), ("5x2", 2200, 880), ("3x4", 837, 1116), ("9x16", 627, 1116), ("1x2", 558, 1116)]
def ra(k, n, w, hh):  # 先露出正中的方图，再展开成自己的比例
    t = n.replace("x", ":"); a = w / hh
    return (f'<li class="rv" style="--ar:{a:.4f};--ix:{max(0, (1 - 1 / a) / 2) * 100:.1f}%;--iy:{max(0, (1 - a) / 2) * 100:.1f}%;--d:{k % 3 if k < 3 else k - 3}"><button type="button" data-lb="nike_ra" aria-label="看大图：{t}">'
            + im3("kv_" + n, w, hh, f"Nike Revolution 8 跑步鞋主视觉，{t} 画幅") + f"</button><span><i></i>{t}</span></li>")
TP = [("nk_t1", 1285, "鞋履趋势有备而来", "排行式", "01 放大，02-04 并排"), ("nk_t2", 1329, "NIKE 经典系列", "系列式", "胶囊标签切换系列"), ("nk_t3", 1402, "早冬新装备 礼遇升温", "场景式", "角标提示天气"), ("nk_t4", 1333, "男生清凉感穿搭", "穿搭式", "一大两小，其余横滑")]
def tp(k, n, hh, name, b, t): return f'<figure class="nk-tp rv" style="--d:{k}"><figcaption><b>{b}</b><span>{t}</span></figcaption><button type="button" data-lb="nike_tp" aria-label="看大图：{name}">' + im3(n, 726, hh, "商品楼层模板：" + name) + "</button></figure>"
nk = src("nike.html"); part = lambda k: re.search(rf"<!--@{k}-->\n(.*?)\n(?=<!--@|$)", nk, re.S)[1]
RATIO = fill(part("ratio"), LIST="".join(ra(k, *r) for k, r in enumerate(RA)))
TPL = fill(part("tpl"), LIST="".join(tp(k, *r) for k, r in enumerate(TP)))
gal = one(NIKE, r'(<section class="sec"><div class="gal g12">.*?</section>)')
NIKE3 = put(NIKE, gal, row(gal))
a = pick(NIKE, "nk-nodes"); NIKE3 = put(NIKE3, a, a + "\n" + RATIO)
a = pick(NIKE, "nk-floors"); NIKE3 = put(NIKE3, a, a + "\n" + TPL)
# NIKE UI Kit（用户 2026-12-24 要求：「三件事」那一屏太简单，换成 UI Kit）。骨架在 src/kit.html，样式 src/kit.css，交互 src/kit.js；数值、说明文字都照 Figma 里那份规范，不要自己改
KH = [(33, "11:1"), (50, "7.3:1"), (75, "4.8:1"), (100, "3.6:1"), (125, "2.9:1"), (145, "2.5:1"), (195, "1.9:1"), (240, "3:2"), (290, "5:4"), (340, "1:0.94"), (363, "1:1"), (484, "3:4"), (645, "9:16")]  # 13 档高度和比例
KUSE = (50, 363, 484, 645)  # 规范里标了「常用」的四档
KDOC = [("中英文分别设字体", "中文统一使用 Noto Sans SC。NIKE 英文和数字用 Helvetica Now Text，JORDAN 英文和数字用 Jordan NHG Text。"),
        ("图片四边各外扩 1px", "开启「裁剪内容」，四边各多留 1px 防露底。以 160 × 160 的裁剪框为例，图片尺寸设为 162 × 162，X 和 Y 都设为 −1。"),
        ("用 Fill 让卡片等分宽度", "使用横向自动布局，卡片间距设为 4px。每张卡片的宽度都设为「填充容器」，切换平台后，卡片会平分剩余宽度。"),
        ("按画幅设置素材约束", "竖框内的方图水平居中，上下拉伸。横框内的方图垂直居中，左右拉伸。调整外框后，检查主体位置和四边有无露底。"),
        ("换鞋图时保留鞋底基线", "先选对应的鞋类 A 图变体，再换「#商品图」。保留图片尺寸、纵向偏移和双轴 Scale 约束，让不同鞋型的鞋底对齐。"),
        ("商品名可换行，价格不拆分", "商品名宽度设为 Fill，让长名称自动换行。把货币符号和金额放进同一组。价格组设为 Hug，确保价格完整显示在一行。"),
        ("嵌套圆角保持同心", "内圆角等于外圆角减去内边距。外框圆角为 12px，四边内边距为 4px 时，内图圆角设为 8px，四个角的留白才一致。"),
        ("把文字放在蒙层较深处", "在图片上叠白字时，先用中通透的深色蒙层。底图越复杂，蒙层的通透度就越低。将白字放在渐变较深的位置，避开透明区。"),
        ("用变体切换选中状态", "在组件实例中先设「数量」，再设「选择」。三项分段选中第二项时，底色移到中间。轮播提示也用相同的变体属性切换。"),
        ("先切换平台，再导出", "楼层宽高绑定「系统」变量。以示意图为例，切到 JD 后，宽度从 363 变成 375，高度不变。天猫按 2 倍导出，京东按 3 倍导出。")]
KBR = [("nike", "NIKE", "#FF5000", 68.33, (("nk1", 995, "热销榜"), ("nk2", 560, "运动专区"), ("nk3", 747, "尖货日历"))),
       ("kids", "KIDS", "#1000FF", 70, (("kd1", 995, "热销榜"), ("kd2", 560, "横滑商品"), ("kd3", 747, "六宫格商品"))),
       ("jordan", "JORDAN", "#FF0012", 66.67, (("jd1", 995, "热销鞋榜"), ("jd2", 747, "按颜色选购"), ("jd3", 747, "按价格选购")))]
def opts(*t, on=0): return "".join(f'<button type="button" aria-pressed="{"true" if k == on else "false"}">{x}</button>' for k, x in enumerate(t))
def says(*t, on=0): return '<span class="kt-sw">' + "".join(f'<span{" class=" + chr(34) + "on" + chr(34) if k == on else ""}>{x}</span>' for k, x in enumerate(t)) + "</span>"
def kfloor(br, f, hh, name): return f'<button type="button" class="kt-f" data-lb="nike_kit" aria-label="看大图：{br} {name}">' + im3("kt_f_" + f, 560, hh, f"{br} {name}楼层") + "</button>"
def kbrand(k, key, name, hexv, size, fl):  # 左列：品牌名加 645 高的热销榜；右列：两块
    head = f'<header><i><img src="/cv3/svg/kt_{key}.svg" width="{size:.0f}" height="{size:.0f}" alt="" loading="lazy" decoding="async"></i><span>{hexv}</span><b>{name}</b></header>'
    return f'<article class="kt-b b-{key} rv" style="--c:{hexv.lower()};--d:{k}"><div>{head}{kfloor(name, *fl[0])}</div><div>{kfloor(name, *fl[1])}{kfloor(name, *fl[2])}</div></article>'
KIT = fill(src("kit.html").rstrip(),
    MATS=opts("常规", "清透", "着色", on=1), MATSAY=says("适度磨砂，放在哪里字都清楚", "磨砂更弱，底下的画面透得更多", "叠一层品牌色，这里是 NIKE 橙", on=1),
    TICKS="".join(f'<i style="--y:{y}"{" class=" + chr(34) + ("c on" if y == 484 else "c") + chr(34) if y in KUSE else ""} data-r="{r}">{y}</i>' for y, r in KH),
    MASKS=opts("高通透", "中通透", "低通透", on=1), MASKSAY=says("不透明度 0 到 50%，模糊 0 到 10", "不透明度 0 到 50%，模糊 0 到 40", "不透明度 0 到 80%，模糊 0 到 80", on=1),
    DOTS="".join(f'<button type="button" aria-label="{b[1]}" aria-pressed="{"false" if k else "true"}" style="--c:{b[2].lower()}"></button>' for k, b in enumerate(KBR)),
    BRANDS="".join(kbrand(k, *b) for k, b in enumerate(KBR)),
    DOCS="".join(f'<li{" class=" + chr(34) + "on" + chr(34) if not k else ""}><button type="button"><i>{k + 1:02}</i><b>{t}</b></button><figure>' + im3(f"kt_doc{k + 1:02}", 912, 624, "示意图：" + t) + f"<figcaption>{x}</figcaption></figure></li>" for k, (t, x) in enumerate(KDOC)))
a = pick(NIKE, "nk-rules"); NIKE3 = put(NIKE3, a, KIT)
assert len(secs(NIKE3)) == len(secs(NIKE)) + 2 - 1 + 4

# ---- DESCENTE：和 Arena 合成第 04 章「专业运动」（用户 2026-12-25 要求）。骨架在 src/dsc.html，样式在 cv3.css，图由 dsc_imgs.py 生成；内容和作品集设计稿第 36～42 屏对应，改一边要改另一边 ----
def dim(n):  # 读 webp 的宽高
    d = (IMG / f"{n}.webp").read_bytes(); i = d.index(b"\x9d\x01\x2a") + 3; return int.from_bytes(d[i:i + 2], "little") & 0x3fff, int.from_bytes(d[i + 2:i + 4], "little") & 0x3fff
def dimg(n, alt): return im3(n, *dim(n), alt)
def dpg(k, n, g, name, cap, more=""): return f'<figure class="ds-p{more}" style="--i:{k}"><figcaption>{cap}</figcaption><button type="button" class="tp-pg" data-lb="{g}" aria-label="看大图：{name}">{dimg(n, name)}</button></figure>'
def dslot(n, name, size, k, g=0):
    w, hh = dim(n); return f'<figure class="rv" style="--ar:{w / hh:.4f};--d:{k}{f";--g:{g}%" if g else ""}"><button type="button" class="clip{" gd" if g else ""}" data-lb="dsc_at" aria-label="看大图：{name}">{dimg(n, "DESCENTE × ATOMIC " + name)}</button><figcaption><b>{name}</b>{size}</figcaption></figure>'
DV = ("单板滑雪", "高尔夫", "城市骑行")
DP = [("6 月", "夏日跑训"), ("10 月", "Fizik 联名骑行鞋"), ("11 月", "高尔夫新品"), ("11 月", "ATOMIC 联名"), ("11 月", "滑雪装备指南")]
DM = [("专题页", "这件东西为什么值得买？", "需要解释的越多，价格出现得越晚。"), ("滑雪手册", "单板还是双板，该穿几层？", "新手先缺判断标准，四成篇幅用来讲怎么选、怎么穿。"),
      ("联名点位", "这是什么，要不要点进去？", "小图只负责把人带进来，故事留给专题页。"), ("满减活动", "减多少，哪天截止？", "场景可以换，关键信息的位置不动。"),
      ("儿童分类页", "给孩子买，从哪里找起？", "按场景、按孩子各给一个入口，共用一套栅格。")]
DPC = [("高尔夫新品", 15, "穿搭一眼能看懂，大片后面直接跟商品。"), ("滑雪装备指南", 30, "讲完选板、产品和穿法，才推荐第一组双板装备。"), ("夏日跑训", 32, "先讲清主推跑鞋的前掌和后跟缓震，再给价格。"),
       ("ATOMIC 联名", 49, "先讲联名的来历和设计，商品放到后半段。"), ("Fizik 联名骑行鞋", 0, "整页只讲旋钮、鞋面和鞋底，不放价格。")]  # 百分比：首个价格的纵坐标 ÷ 长页总高，从设计稿量出
DSK = (("双板", (("s3", "看产品", "引线从衣服指向卖点。"), ("s4", "学穿法", "三层并排，由外到里。"), None, ("s6", "选商品", "男女款分两列，对齐价格。"))),
       ("单板", (("sb1", "看产品", "换成单板的版型和口袋。"), ("sb2", "学穿法", "同样三层，换成单板款。"), ("s5", "对水平", "入门、进阶、专业三档。"), ("sb4", "选商品", "先雪服，再雪裤。"))))
DR = [("先保人", "位置变窄，先裁后面那位的雪杖，主滑手保持完整。"), ("标志跟着空位走", "专业组居中贴顶；生活组有两个人，就放在两人之间。"), ("文案能少就少", "小图只留“正在发售”一句，大图和分享图只放标志。")]
DD = [("开场", "斜纹铺满首屏，先抓住注意力。"), ("讲故事", "收成照片的边框，把视线让给画面。"), ("看商品", "只剩一个角，主角换成衣服。")]
def dstep(k, st):
    if not st: return '<p class="ds-gap"><b>双板少一步</b>单板雪服分三档，要先对照自己的水平；双板直接进商品。</p>'
    n, t, x = st; return f'<figure class="ds-p" style="--i:{k}"><figcaption><b>{t}</b><span>{x}</span></figcaption><button type="button" class="tp-pg" data-lb="dsc_s" aria-label="看大图：滑雪手册 {t}">{dimg("dsc_" + n, "滑雪手册 " + t)}</button></figure>'
BONE = ('<figure class="ds-p ds-bone" style="--i:0"><figcaption><b>版式骨架</b></figcaption><svg viewBox="0 0 750 1500" role="img" aria-label="满减活动的版式骨架：标志和底部五行信息固定，场景和底色可换"><rect class="f" x="265" y="90" width="220" height="110" rx="14"/><text x="375" y="270">标志 固定</text><rect class="v" x="60" y="330" width="630" height="600" rx="30"/><text x="375" y="620">场景 可换</text><text x="375" y="700">底色 可换</text><text x="375" y="1090">五行信息 固定</text>'
        + "".join(f'<rect class="f" x="{375 - w // 2}" y="{y}" width="{w}" height="{hh}" rx="8"/>' for y, hh, w in ((1154, 40, 330), (1209, 20, 300), (1273, 20, 190), (1303, 27, 330), (1375, 25, 110))) + '</svg></figure>')
DB = ("高尔夫", "都市简约", "城市通勤 女款", "城市通勤 男款", "骑行"); DC = ("高尔夫", "滑雪", "综训", "男童", "女童")
DG = ("9 月 25 日起", "高尔夫专场", "10 月 1 日起")
DSC = fill(src("dsc.html").rstrip(),
    VIEWS="".join(f'<button style="--ar:{(lambda d: d[0] / d[1])(dim(f"dsc_v{k}")):.4f}" class="shot clip" data-lb="dsc_v">{dimg(f"dsc_v{k}", "DESCENTE 视觉：" + t)}</button>' for k, t in enumerate(DV, 1)),
    TOPICS="".join(dpg(k, f"dsc_p{k + 1}", "dsc_p", f"{m} {t}专题页", f"<b>{m}</b>{t}") for k, (m, t) in enumerate(DP)),
    MIND="".join(f'<li class="rv" style="--d:{k}"><b>{a}</b><p>{q}</p><p>{x}</p></li>' for k, (a, q, x) in enumerate(DM)),
    PACE="".join(f'<li style="--p:{p};--i:{k}"><b>{n}</b><em>{f"{p}%" if p else "不放价格"}</em><i class="{"" if p else "np"}"></i><span>{x}</span></li>' for k, (n, p, x) in enumerate(DPC)),
    SKI='<div class="ds-map"><figure class="ds-p ds-fk" style="--i:0"><figcaption><b>先选板型</b><span>难度、场景、体能、安全性、装备，五项左右对照。</span></figcaption><button type="button" class="tp-pg" data-lb="dsc_s" aria-label="看大图：滑雪手册 单板还是双板">' + dimg("dsc_s2", "滑雪手册 单板还是双板") + '</button></figure>' + "".join(f'<div class="ds-ln"><h4>{n}</h4><div class="ds-lr">' + "".join(dstep(k + 1, x) for k, x in enumerate(st)) + '</div></div>' for n, st in DSK) + '</div>',
    RULES="".join(f'<li class="rv" style="--d:{k}"><b>{t}</b><p>{x}</p></li>' for k, (t, x) in enumerate(DR)),
    REDS="".join(f'<figure class="rv" style="--d:{k}"><button type="button" class="clip" data-lb="dsc_red" aria-label="看大图：联名红 {t}">{dimg(f"dsc_red{k + 1}", "ATOMIC 联名专题页 " + t)}</button><figcaption><b>{t}</b>{x}</figcaption></figure>' for k, (t, x) in enumerate(DD)),
    BONE=BONE,
    ATOMIC="".join(f'<button type="button" class="tp-pg" data-lb="dsc_at" style="--i:{k}" aria-label="看大图：ATOMIC 联名专题页 {k + 1}">{dimg(f"dsc_a{k + 1}", f"DESCENTE × ATOMIC 联名专题页 {k + 1}")}</button>' for k in range(2)),
    SLOTS1="".join(dslot(*a[:3], k, a[3]) for k, a in enumerate((("dsc_hot", "尖货内页 banner", "750 × 375", 64), ("dsc_share", "分享图", "500 × 400", 68), ("dsc_two", "两栏分类页", "284 × 284", 64), ("dsc_three", "三栏分类页", "284 × 190", 65)))),
    SLOTS2="".join(dslot(*a, k) for k, a in enumerate((("dsc_tab", "双 TAB 页", "375 × 300"), ("dsc_mall", "商城页", "375 × 240"), ("dsc_cat", "分类页 banner", "284 × 168")))),
    CAMPAIGN="".join(dpg(k + 1, f"dsc_b{k + 1}", "dsc_c", f"行动家限时礼遇 {t}", t) for k, t in enumerate(DB)) + "".join(dpg(k + 6, f"dsc_g{k + 1}", "dsc_c", f"假日限时礼遇 {t}", f"<b>加赠品</b>{t}", " g") for k, t in enumerate(DG)),
    KIDS="".join(dpg(k, f"dsc_c{k + 1}", "dsc_k", f"儿童分类页 {t}", f"<b>{'按场景' if k < 3 else '按孩子'}</b>{t}") for k, t in enumerate(DC)))

# ---- AI：版面收紧（见 cv3.css），文字全留；「网页工具」卡片里的首页截图去掉，后面那一屏还会讲到 ----
AI3 = put(AI, cut(AI, '<div class="st">', "</div>"), "")
AI3 = put(put(AI3, '<div class="ai-dk"><h4>', '<div class="duo"><div class="ai-dk"><h4>', 4), "</article>", "</div></article>", 4)  # 四款插件：示意图加要点
AI3 = put(put(AI3, '<div class="ai-lt b1 rv">', '<div class="duo"><div class="ai-lt b1 rv">'), '<div class="ai-o b3 rv">', '</div><div class="ai-o b3 rv">')
a = cut(AI3, '<div class="ai-p b4 rv"', "</section>"); AI3 = put(AI3, a, '<div class="duo">' + put(a, '</div></div></div>\n<p class="ai-note', '</div></div></div></div>\n<p class="ai-note'))

# ---- index.html ----
h = "\n".join((head + NIKE3, AI3, UGG3, DSC, ARENA3, LUX, tail))
h = put(h, "负责 UGG/Arena 品牌的平台用户体验", "负责 UGG/迪桑特/Arena 品牌的平台用户体验")  # 用户 2026-12-25 要求，作品集设计稿第 02 屏同步改了
h = put(h, '<a href="#ugg">UGG</a><a href="#nike">Nike</a><a href="#arena">Arena</a><a href="#tumi">TUMI</a><a href="#rayban">Ray-Ban</a><a href="#oakley">Oakley</a><a href="#ai">AI</a><a href="#end">培训</a>',
        '<a href="#nike">Nike</a><a href="#ai">AI</a><a href="#ugg">UGG</a><a href="#sport">运动</a><a href="#lux">配饰</a>')
h = put(h, "UGG、Nike、Arena、TUMI、Ray-Ban、Oakley", "Nike、UGG、DESCENTE、Arena、TUMI、Ray-Ban、Oakley", 2)  # 页面简介和分享简介
CARDS = [(n, *one(h, rf'<a href="#{n}" class="icard[^>]*>.*?<b>(.*?)</b><small>(.*?)</small>')) if n in ("nike", "ugg") else (n, *t) for n, t in
         (("nike", 0), ("ai", ("AI 提效", "插件 · 工作台 · 桌面工具")), ("ugg", 0), ("sport", ("专业运动", "DESCENTE · arena")), ("lux", ("高端配饰", "TUMI · Ray-Ban · Oakley")))]
h = put(h, cut(h, '<a href="#ugg" class="icard', "</a></nav>"), "".join(f'<a href="#{n}" class="icard tilt rv k-{n}" style="--d:{k}"><i aria-hidden="true">0{k + 1}</i><span><b>{b}</b><small>{s}</small></span></a>' for k, (n, b, s) in enumerate(CARDS)) + "</nav>")
# ---- 章节衔接（用户觉得换章太突然）：上一章末尾加半屏收尾，说一句这章的结论、预告下一章；底色从这一章过渡到下一章的主色，下一章的封面从小卡片长到满屏（cv3.js 的 doors）----
# 顺序由用户定（2026-12-24 把 AI 提效移到 Nike 后面）。每行：这一章、下一章、收尾的话
SEAMS = [("nike", "ai", "规范定下来了，<br>重复的活就可以交给工具"), ("ai", "ugg", "省下来的时间，<br>放回画面和体验上"),
         ("ugg", "sport", "视觉把人吸引进来，<br>会员页让人愿意留下"),
         ("sport", "lux", "专业运动讲性能，<br>高端配饰讲质感")]
NO = {c[0]: (f"0{k + 1}", *c[1:]) for k, c in enumerate(CARDS)}
for a, b, say in SEAMS:
    i = h.index(f'id="{b}" data-title'); j = h.rindex('<div class="chapter', 0, i); e = h.rindex("</div>", 0, j); assert not h[e + 6:j].strip()
    seam = (f'\n<section class="seam to-{b}"><div class="seam-l"><p class="label rv"><i></i><i></i>{NO[a][0]} {NO[a][1]}</p><h3 class="rv" style="--d:1">{say}</h3></div>'
            f'<a class="seam-n rv" href="#{b}" style="--d:2"><small>下一章</small><b><i>{NO[b][0]}</i>{NO[b][1]}</b><span>{NO[b][2]}</span>{ARROW}</a></section>')
    h = h[:e] + seam + h[e:j] + put(h[j:j + 40], '<div class="chapter', f'<div class="chapter from to-{b}') + h[j + 40:]
for n in NO: h = put(h, f'id="{n}" data-title', f'id="{n}" data-no="{NO[n][0]} / 05" data-title')
# 第 04 章里的第二个品牌 Arena：同一章，不另加收尾，前一屏（.ds-end）的底色过渡过来，封面同样从小卡片长到满屏
h = put(h, 'id="arena" data-title', f'id="arena" data-no="{NO["sport"][0]} / 05" data-title')
i = h.index('id="arena" data-no'); j = h.rindex('<div class="chapter', 0, i); h = h[:j] + put(h[j:i], '<div class="chapter', '<div class="chapter from to-arena') + h[i:]
# 开头：索引那一屏本身就是预告，不另加收尾，只让底色过渡到 Nike 的主色，封面同样从小卡片长到满屏
h = put(h, '<section class="index"', '<section class="index to-nike"')
i = h.index('id="nike" data-no'); j = h.rindex('<div class="chapter', 0, i); h = h[:j] + put(h[j:i], '<div class="chapter', '<div class="chapter from to-nike') + h[i:]
# 结尾：最后一章后面没有大封面，收住全篇，右边直接到联系方式
i = h.index('<section class="more"'); e = h.rindex("</div>", 0, i); assert not h[e + 6:i].strip()
h = (h[:e + 6] + f'\n<section class="seam to-more"><div class="seam-l"><p class="label rv"><i></i><i></i>{NO["lux"][0]} {NO["lux"][1]}</p><h3 class="rv" style="--d:1">作品看到这里，<br>后面是我做的网页工具</h3></div>'
     f'<a class="seam-n rv" href="#contact" style="--d:2"><small>也可以直接</small><b>联系我</b><span>电话 · 微信 · 邮箱</span>{ARROW}</a></section>' + h[e + 6:])
h = put(put(h, ">Part 02<", f">Part {NO['sport'][0]}<"), ">Part 01<", f">Part {NO['ugg'][0]}<")  # 和索引的编号一致
h = h.replace('content="https://rako.im/cv2"', 'content="https://rako.im/cv3"')

# ---- 封面：头像放在右半边正中，七张贴纸围着它。用户要求：Gemini 换成 Claude，去掉 Arena、C4D、Midjourney，Nike 不要底色 ----
# 贴纸是 stickers.py 生成的 svg。每行：图、名称、跟着鼠标动多少（都朝一个方向，越大的动得越多；方向相反的话相邻两张会撞上）；电脑上的中心 x、y 和宽（1920×1200 的设计稿像素）；手机上的中心离版面正中多远、多宽（屏宽的百分之一）
CHIPS = [
    ("ugg", "UGG", 20, 1164, 322, 252, -28.5, -36, 32),
    ("claude", "Claude", 12, 1728, 556, 134, 37, 1, 15.5),
    ("rb", "Ray-Ban", 18, 1218, 892, 349, -22.5, 32.5, 43),
    ("tumi", "TUMI", 22, 1700, 764, 262, 28.5, 20.5, 33),
    ("figma", "Figma", 10, 1046, 714, 92, -39, 13.5, 11.5),
    ("nike", "Nike", 24, 1612, 958, 352, 22.5, 42, 43),
    ("oakley", "Oakley", 12, 1052, 506, 124, -37.5, -14, 15),
]
def spot(x, y, w, px, py, pw, r):  # 中心换成左上角；r 是高除以宽
    return ";".join(f"--{k}:{round(v, 2):g}" for k, v in dict(x=x - w / 2, y=y - w * r / 2, w=w, px=px - pw / 2, py=py - pw * r / 2, pw=pw).items())
def chip(k, n, alt, m, *at):
    w, hh = map(float, one(src(f"svg/chip_{n}.svg"), r'viewBox="0 0 ([\d.]+) ([\d.]+)"'))
    return f'<span class="chip c-{n}" data-mouse="{m}" style="{spot(*at, hh / w)};--i:{k}"><img src="/cv3/svg/chip_{n}.svg" width="{w:.0f}" height="{hh:.0f}" alt="{alt}" decoding="async" draggable=false></span>'
a = cut(h, '<span class="chip"', "</span></div>"); assert a.count('class="chip') == 10
h = put(h, a, "".join(chip(k, *c) for k, c in enumerate(CHIPS)) + "</div>")
orbs = cut(h, '<div class="orb o1"', "</div>") + cut(h, '<div class="orb o2"', "</div>")
h = put(put(h, orbs, ""), '<div class="play"><div class="memo" id="memo">', f'<div class="play">{orbs}<div class="memo" id="memo" style="{spot(1407, 590, 468, 0, -4.5, 56, 1)}">')
h = put(h, 'width="147" height="138" alt="挥手" class="hand"', f'width="217" height="205" alt="挥手" class="hand" data-mouse="4" style="{spot(1182, 602, 152, -28, -5, 18, 205 / 217)}"')
h = put(h, 'alt="hello" class="hello" style="--w:225"', f'alt="hello" class="hello" data-mouse="16" style="{spot(1692, 334, 292, 28.5, -35, 33, 96 / 225)}"')

# 显示得小的图换成小图（thumbs.py 生成的 img/*-s.webp）。能点开的长图在 data-full 里留着原图，看大图时用
for f in sorted(IMG.glob("*-s.webp")):
    n = f.stem[:-2]; full = f' data-full="/cv3/img/{n}.webp"' if n[0] == "c" else f' data-full="/cv3/img/{n}.webp" data-w="726"' if n.startswith("kt_f_") else ""  # 726：楼层图的原图宽，363 × 2
    h = put(h, f'src="/cv3/img/{n}.webp"', f'src="/cv3/img/{n}-s.webp"{full}')

# ---- cv.css / late.css ----
c = clean(rd(CV / "cv.css"))
c = put(c, "/* 龙辉作品集第二版（/cv2，在 /cv 上加了 Nike 和 AI 提效两章）。", "/* 龙辉作品集第三版（/cv3，第二版的精简版：Nike 排第一并加长，三个配饰品牌合成一章，其余章节收短）。")
c = put(put(c, cut(c, "/* 三件事 */", "font-size:.36em}\n"), ""), cut(c, ".nk-rules{padding:64px 20px 90px}", "margin-top:12px}\n"), "")  # 换成 UI Kit 了
c = put(c, ".dm,.d2 b,.d2 b i{corner-shape:superellipse(1.7)}", ".tp,.tp-pg,.tp-l,.strip .plain,.nk-tp button,.kt-card,.kt-b,.kt-run{corner-shape:superellipse(1.7)}")
c = put(c, ".chapter>.nk-rules:last-child){", ".chapter>.nk-rules:last-child,.chapter>.nk-top.one:last-child,.chapter>.cf:last-child){", 2)
c = put(c, "grid-template-columns:repeat(6,1fr);gap:calc(20*var(--u))}", "grid-template-columns:repeat(5,1fr);gap:calc(20*var(--u))}")
c = put(c, cut(c, "/* 索引页的入口条 */", "color:#cfd3f5}\n"), ""); c = put(c, cut(c, ".aigo{height:64px", "\n"), ""); assert "aigo" not in c  # AI 现在是五张卡里的一张
c, n = re.subn(r"\.ai-ben>\*(?!\+)", ".ai-ben :where(.b1,.b2,.b3,.b4,.b5)", c); assert n == 4, n  # 成对的卡片多包了一层
for a, z in ((".o1{left:35.8%", "\n"), (".memo{position:absolute", "\n"), (".memo img{width", "\n"), (".hand{position:absolute", "\n"), (".js .hand{animation", "infinite}"), (".hello{position:absolute", "\n"), (".chip{position:absolute", "from{scale:0;opacity:0}}"),
             (".chip.nk img{", "\n"), ("html[data-theme=dark] .chip img[src", "\n"), (".o1{left:-20%", "\n"), (".play{position:relative", "\n"), (".chip{width:calc", "\n"), (".chip.nk{", "}")): c = put(c, cut(c, a, z), "")  # 封面右半边重排，规则都在 cv3.css
for f, t in (("cv3.css", "第三版"), ("kit.css", "NIKE UI Kit")):  # 每个文件里，第一处手机规则之前是公共段，之后是手机和桌面
    x = src(f); i = x.index("@media (max-width:820px){")
    m = "/* ---- 看大图 / 提示 ---- */"; c = put(c, m, x[:i] + m)
    m = "/* ---- 字体：逐段对应设计稿 ---- */"; c = put(c, m, f"/* ---- {t}：手机与桌面 ---- */\n" + x[i:] + m)
l = clean(rd(CV / "late.css"))
l, n = re.subn(r"@font-face\{[^}]*/nk-(?:ext|han)-\d+\.woff2[^}]*\}\n?", "", l); assert n == 6, n  # 补充子集已并进各字重的主文件（font.py）
l, n = re.subn(r"/\* Nike、AI 提效两章新用到的字[^*]*\*/\n", "", l); assert n == 1

# ---- cv.js ----
j = clean(rd(CV / "cv.js"))
j = put(j, "// 龙辉作品集第二版（/cv2）：", "// 龙辉作品集第三版（/cv3）：")
j = put(j, "// 培训卡片：自动滚动，可拖动", "// 配饰的视觉图：自动滚动，可拖动")
j = put(j, '  const rail = $("[data-rail]");\n  if (rail) {', '  $$("[data-rail]").forEach((rail) => {')
j = put(j, "requestAnimationFrame(run); };\n    requestAnimationFrame(run);\n  }\n\n  // 手机横滑区", "requestAnimationFrame(run); };\n    requestAnimationFrame(run);\n  });\n\n  // 手机横滑区")
j = put(j, "seen = es[0].isIntersecting).observe(rail);", 'seen = es[0].isIntersecting).observe(rail);\n    // 快滚到时把整条的图都取好，免得横移时一张张冒出来\n    const pre = new IntersectionObserver((es) => { if (!es[0].isIntersecting) return; pre.disconnect(); $$("img", rail).forEach((im) => { im.loading = "eager"; }); }, { rootMargin: "60% 0px" }); pre.observe(rail);')
j = put(j, ".ai-four,.ai-fl\").forEach", ".ai-four,.ai-fl,.tp-pages,.nk-tps,.bento,.goal4 .g4,.hots,.duo,.ai-two,.kt-two,.kt-bs,.kt-dl\").forEach")
j = put(j, 'tip.className = "swipe";', 'ahead.observe(row); tip.className = "swipe";')
j = put(j, "    lock = marks.indexOf(t);\n", "    lock = marks.indexOf(t); first(el);\n")
j = put(j, "    big.src = im.src; big.alt = im.alt;", "    big.src = im.src; sharp(im, big); big.alt = im.alt;")
j = put(j, "\n  let cur = -1, lock = -1;", src("cv3.js") + "\n  let cur = -1, lock = -1;")
j = put(j, "    acts.forEach(act);\n", "    acts.forEach(act);\n    pans.forEach(pan);\n    doors.forEach(door);\n")

# ---- 写出：先写被引用的，再写引用它们的；按内容算 ?v= ----
if OUT.exists(): shutil.rmtree(OUT)
OUT.mkdir()
for d in ("img", "svg", "font"): shutil.copytree(CV / d, OUT / d)
for d, s in (("img", IMG), ("svg", SRC / "svg"), ("font", SRC / "font")):
    for f in s.glob("*"):
        if f.suffix != ".txt": shutil.copy2(f, OUT / d / f.name)
def stamp(s):
    def f1(m):
        f = OUT / m[1]; assert f.is_file(), f"缺文件 {m[1]}"
        return f"/cv3/{m[1]}?v={hashlib.sha1(f.read_bytes()).hexdigest()[:8]}"
    return re.sub(r"(?<!rako\.im)/cv3/([\w./-]+\.(?:webp|svg|jpg|css|js|woff2))(?:\?v=\w+)?", f1, s)
def out(n, s): (OUT / n).write_text(stamp(s), encoding="utf-8", newline="\n")
out("ugg3d.js", clean(rd(CV / "ugg3d.js"))); out("kit.js", src("kit.js")); out("late.css", l); out("cv.css", c); out("cv.js", j); out("index.html", h)
t = "".join(rd(OUT / n) for n in ("index.html", "cv.css", "late.css", "cv.js", "ugg3d.js", "kit.js"))
assert "/cv2" not in t.replace("tools/cv2_build", "").replace("（/cv2 新增）", ""), re.findall(r".{40}/cv2.{20}", t)
used = set(re.findall(r"/cv3/([\w./-]+\.(?:webp|svg|jpg|css|js|woff2))", t))
extra = sorted(x for x in (str(f.relative_to(OUT)).replace("\\", "/") for f in OUT.rglob("*") if f.is_file()) if x not in used and x not in ("index.html", "font/OFL.txt"))
for x in extra: (OUT / x).unlink()  # 只删输出目录里没人引用的图
print("引用", len(used), "个；去掉没被引用的", len(extra), "个；共", sum(f.stat().st_size for f in OUT.rglob("*") if f.is_file()) // 1024, "KB")

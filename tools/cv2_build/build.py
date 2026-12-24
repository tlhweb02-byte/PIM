"""生成 /cv2：以 /cv 为底，加入 Nike 和 AI 提效两个章节。
用法：python -X utf8 build.py <cv 目录> <源文件目录 src> <Nike 图片目录> <输出目录>
输出目录会整个重建。字体补充子集（src/font/*.woff2）先由 font.py 生成。"""
import hashlib, json, re, shutil, sys
from pathlib import Path
CV, SRC, NK, OUT = map(Path, sys.argv[1:5])
rd = lambda p: Path(p).read_text(encoding="utf-8")
def put(s, old, new, n=1):  # 原文必须正好出现 n 次，免得 /cv 改版后悄悄插错位置
    assert s.count(old) == n, f"找到 {s.count(old)} 处，应为 {n} 处：{old[:80]}"
    return s.replace(old, new)

if OUT.exists(): shutil.rmtree(OUT)
shutil.copytree(CV, OUT, ignore=shutil.ignore_patterns("*.bak*", "*.md", "card[1-4].webp"))  # card1～4 在 /cv 里也没有引用
for d, src in (("img", NK), ("svg", SRC / "svg"), ("font", SRC / "font"), ("img", SRC / "img")):
    for f in src.glob("*"): shutil.copy2(f, OUT / d / f.name)

# ---- Nike 章节 ----
ruler = "".join(f'<span style="--n:{i}">{m}</span>' for i, m in enumerate("06 07 08 09 10 11 12 01 02 03 04".split())) + "<i></i>"
PH = [(1, 4679, "Nike 双11首页：主视觉、快速入口、秒杀券与福利专区"), (2, 2154, "Nike 双11福利专区与预售省钱攻略"), (3, 3224, "Nike 运动场景切换与跑步鞋楼层"), (4, 2930, "Nike 早冬新装备商品楼层")]
phones = "".join(f'<div class="nkp" style="--k:{k}"><div class="nks"><img src="/cv/img/nk_page{n}.webp" width="750" height="{h}" alt="{a}" loading="lazy" decoding="async"></div></div>' for k, (n, h, a) in enumerate(PH))
FL = json.loads(rd(SRC / "floors.json"))  # 图名、在 nk_page1 里的 y 和高（750 宽）、标题、说明
floors = "".join(f'<li data-k="{i}" data-y="{y}" data-h="{h}"><button type="button"><i>{i+1:02d}</i><b>{t}</b></button><div class="d"><p>{p}</p></div><figure{" class=tall" if n == "tpl" else ""}><button type="button" class="clip" data-lb="nike_fl" aria-label="看大图：{t}"><img src="/cv/img/nk_f_{n}.webp" width="726" height="{h}" alt="{t}" loading="lazy" decoding="async"></button></figure></li>' for i, (n, y, h, t, p) in enumerate(FL))
nike = rd(SRC / "nike.html").strip().replace("{ruler}", ruler).replace("{phones}", phones).replace("{floors}", floors)
assert "{" not in nike

# ---- AI 提效章节 ----
# 工作台六步：图、名称、说明、蓝框位置（占整张截图的百分比）、电脑端画面对准的高度、手机上放大几倍
FLOW = [(1, "派单", "写需求，传参考图", 27.4, 22.4, 45, 24, .34, 1.95), (2, "规划", "自动分配，也可指定", 4.1, 67.4, 91.8, 9.6, .72, 2.3), (2, "制作", "按规划分工出图", 4.1, 76.8, 91.8, 9.6, .81, 2.3),
        (4, "审核", "独立打分，写出问题", 4.1, 49.6, 57, 40.6, .7, 1.66), (5, "返工", "照意见改，最多 3 轮", 4.1, 7.6, 57, 79, .64, 1.66), (6, "收货", "打包成品，由我确认", 4.1, 32.5, 91.8, 33.4, .49, 2)]
flow = "".join(f'<li data-k="{i}" style="--c:{c};--x:{x};--y:{y};--w:{w};--h:{hh};--z:{zz}"><button type="button"><i>{i + 1}</i><b>{t}</b></button><p>{p}</p><figure><button type="button" class="sc" data-lb="ai_flow" aria-label="看大图：{t}"><img src="/cv/img/ai_w{n}.webp" width="1800" height="1125" alt="工作台：{t}" loading="lazy" decoding="async"><i aria-hidden="true"></i></button></figure></li>' for i, (n, t, p, x, y, w, hh, c, zz) in enumerate(FLOW))
ai = rd(SRC / "ai.html").strip().replace("{flow}", flow)
assert "{" not in ai

# ---- index.html ----
h = rd(CV / "index.html")
h = put(h, "UGG、Arena、TUMI、Ray-Ban、Oakley 的店铺视觉", "UGG、Nike、Arena、TUMI、Ray-Ban、Oakley 的店铺视觉")
h = put(h, 'content="UGG、Arena、TUMI', 'content="UGG、Nike、Arena、TUMI')
h = put(h, '<a href="#ugg">UGG</a>', '<a href="#ugg">UGG</a><a href="#nike">Nike</a>')
i = h.index('<ul class="tags">'); j = h.rindex("</div>", 0, i)  # 封面 .play 的结尾
h = h[:j] + '<span class="chip nk" data-mouse="-18" style="--cx:72.9;--cy:74.8;--cw:177;--i:9"><img src="/cv/svg/chip_nike.svg" width="177" height="95" alt="Nike" decoding="async" draggable=false></span>' + h[j:]
for k, name in reversed(list(enumerate(["arena", "tumi", "rayban", "oakley"], 1))):
    h = put(h, f'k-{name}" style="--d:{k}"><i aria-hidden="true">{k+1:02d}</i>', f'k-{name}" style="--d:{k+1}"><i aria-hidden="true">{k+2:02d}</i>')
a = '<a href="#arena" class="icard '
h = put(h, a, '<a href="#nike" class="icard tilt rv k-nike" style="--d:1"><i aria-hidden="true">02</i><span><b>Nike</b><small>运动鞋服</small></span></a>' + a)
a = '<div class="chapter"><section class="brand l" id="arena"'
h = put(h, a, nike + "\n" + a)
h = put(h, '<a href="#oakley">Oakley</a><a href="#end">', '<a href="#oakley">Oakley</a><a href="#ai">AI</a><a href="#end">')
a = '<small>运动眼镜</small></span></a></nav>'
h = put(h, a, a[:-6] + '<a href="#ai" class="aigo rv" style="--d:6"><i aria-hidden="true">07</i><b>AI 提效</b><span>Figma 插件</span><span>Rako 工作台</span><span>桌面工具</span></a></nav>')
a = '<section class="sec end" id="end"'
h = put(h, a, ai + "\n" + a)
# 「Rako 工作台」现在专指 work.rako.im 的派单系统，主站上的改称网页工具（/cv 不动）
h = put(h, "<p>Rako 工作台，设计与运营的自动化工具</p>", "<p>一组网页工具，打开网页就能用</p>")
h = put(h, "</i>Rako Workbench</p>", "</i>Web Tools</p>")
h = put(h, "除了作品集，这里还有 Rako 工作台：设计与运营的自动化工具", "除了作品集，这里还有一组网页工具，打开网页就能用")

# ---- cv.css / late.css ----
c = rd(CV / "cv.css")
c = put(c, "/* 龙辉作品集（/cv）。", "/* 龙辉作品集第二版（/cv2，在 /cv 上加了 Nike 和 AI 提效两章）。")
c = c.replace(".rb618+.sec,.rev,.brand+section{", ".rb618+.sec,.rev,.nk-top,.brand+section{").replace(".rb618+.sec,.rev,main>.chapter{", ".rb618+.sec,.rev,.nk-top,main>.chapter{").replace(".rb618+.sec,.rev{margin-top", ".rb618+.sec,.rev,.nk-top{margin-top")
assert c.count(".rev,.nk-top") == 3
c = put(c, ".chapter .data+.cols:last-child{", ":is(.chapter .data+.cols:last-child,.chapter>.nk-rules:last-child){", 2)
c = put(c, ".jobs li{corner-shape:superellipse(1.7)}", ".jobs li,.nk-top,.nk-ph figure,.nk-fl figure,.nk-node .clip,.dm,.d2 b,.d2 b i{corner-shape:superellipse(1.7)}")
c = put(c, "grid-template-columns:repeat(5,1fr);gap:calc(24*var(--u))}", "grid-template-columns:repeat(6,1fr);gap:calc(20*var(--u))}")
a = "/* ---- 看大图 / 提示 ---- */"
main, rest = c.split(a); head = tail = ""
for n in ("nike.css", "ai.css"):
    nk = rd(SRC / n); cut = nk.index("@media (max-width:820px){"); head += nk[:cut]; tail += nk[cut:]
c = main + head + a + rest
a = "/* ---- 字体：逐段对应设计稿 ---- */"
c = put(c, a, "/* ---- Nike、AI 提效：手机与桌面 ---- */\n" + tail + a)
l = put(rd(CV / "late.css"), ".dark:before{", "/*NKFONT*/\n.dark:before{")
faces = []
for fam, w, f in (("LH Ext", "600", "nk-ext-600"), ("LH Ext", "800", "nk-ext-800"), ("LH Ext", "900", "nk-ext-900"), ("LH Han", "400", "nk-han-400"), ("LH Han", "500", "nk-han-500"), ("LH Han", "600 900", "nk-han-700")):
    u = SRC / "font" / (f + ".txt")
    if not u.is_file(): continue
    faces.append(f'@font-face{{font-family:"{fam}";src:url(/cv/font/{f}.woff2) format("woff2");font-weight:{w};font-display:swap;unicode-range:{rd(u).strip()}}}')
    (OUT / "font" / u.name).unlink()
l = put(l, "/*NKFONT*/", "/* Nike、AI 提效两章新用到的字：单独的小子集，按 unicode-range 补在原字体后面（tools/cv2_build/font.py 生成） */\n" + "\n".join(faces))

# ---- cv.js ----
j = rd(CV / "cv.js")
j = put(j, "// 龙辉作品集（/cv）：", "// 龙辉作品集第二版（/cv2）：")
j = put(j, "\n  let cur = -1, lock = -1;", rd(SRC / "nike.js") + rd(SRC / "ai.js") + "\n  let cur = -1, lock = -1;")
j = put(j, "    requestAnimationFrame(frame);\n  }\n", "    acts.forEach(act);\n    requestAnimationFrame(frame);\n  }\n")
j = put(j, '$$(".cols-row,.olds,.steps,.pil-row").forEach', '$$(".cols-row,.olds,.steps,.pil-row,.nk-row,.nkp-row,.ai-four,.ai-fl").forEach')
j = put(j, "const topOf = (el) => Math.min(", "const topOf = (el) => stepTop(el) ?? Math.min(")
j = put(j, "return r.width > 4 && r.bottom > 0", 'return r.width > 4 && getComputedStyle(im.parentElement).visibility !== "hidden" && r.bottom > 0')

# ---- 路径换成 /cv2，按内容重算 ?v= ----
own2 = lambda s: s.replace('content="https://rako.im/cv"', 'content="https://rako.im/cv2"').replace("/cv/", "/cv2/")
def stamp(s):
    def one(m):
        f = OUT / m[1]; assert f.is_file(), f"缺文件 {m[1]}"
        return f"/cv2/{m[1]}?v={hashlib.sha1(f.read_bytes()).hexdigest()[:8]}"
    return re.sub(r"(?<!rako\.im)/cv2/([\w./-]+\.(?:webp|svg|jpg|css|js|woff2))(?:\?v=\w+)?", one, s)
def out(n, s): (OUT / n).write_text(stamp(own2(s)), encoding="utf-8", newline="\n")
# 先写被引用的，再写引用它们的
out("ugg3d.js", rd(CV / "ugg3d.js")); out("late.css", l); out("cv.css", c); out("cv.js", j); out("index.html", h)
t = "".join(rd(OUT / n) for n in ("index.html", "cv.css", "late.css", "cv.js", "ugg3d.js"))
assert not re.search(r"(?<!/cv2)/cv(?![\w2])", t.replace("（/cv2，在 /cv 上", "")), re.findall(r".{40}(?<!/cv2)/cv(?![\w2]).{20}", t)
used = set(re.findall(r"/cv2/([\w./-]+\.(?:webp|svg|jpg|css|js|woff2))", t))
extra = [str(f.relative_to(OUT)).replace("\\", "/") for f in OUT.rglob("*") if f.is_file()]
print("引用", len(used), "个；没被引用：", sorted(x for x in extra if x not in used and x not in ("index.html", "font/OFL.txt")))

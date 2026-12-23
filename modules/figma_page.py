"""Figma 插件介绍页的版式（/figma、/figma-product、/figma-table、/figma-slice）。
风格与 /claude-accounts 统一（用户要求，2026-12-23）：大标题、大留白、少量文字，界面和示意图当主角；黑白灰打底，蓝色表示能点和选中，绿橙红只表示状态。

从上到下：首屏（每个插件一个专属主视觉）→ 三个痛点 → 图文行 →（可选）界面介绍 → 居中大卡 → 便当格 → 「看看实际操作」窗口（真实截图，页签是纯 CSS 单选框）→
隐私 → 准备工作 → 安装 → 常见问题 → 收尾下载 → 其他插件。
文案在 mod_figma.PLUGINS[...]["page"]，其中 visual 是下面 HEROES / VISUALS 里的示意图名字；样式在 assets/figma.css，商品插图在 figma_art.py。
截图是 assets/figma/*.webp（tools/figma_plugin_shots.py 拍的），以 data URI 写进一段样式里，同一张图在页面里用多次也只传一份。
页面都走 st.html：它会把 SVG 整段删掉、不报错，所以示意图只用 HTML/CSS 和图标字体画。
"""
import base64
import html
from pathlib import Path

import streamlit as st

from modules import figma_art

ASSETS = Path(__file__).resolve().parent.parent / "assets"
SHOTS = ASSETS / "figma"


def _esc(text):
    return html.escape(str(text))


def _icon(name):
    return f'<span class="fg-ms" aria-hidden="true">{_esc(name)}</span>'


def _title(lines):
    """标题分行；行尾的逗号往外挂半个字，居中时看着才正"""
    return "<br>".join(_esc(t[:-1]) + '<span class="fg-hang">，</span>' if t.endswith("，") else _esc(t) for t in lines)


@st.cache_data(show_spinner=False)
def _art_css():
    return figma_art.css()


@st.cache_data(show_spinner=False)
def _shots_css(names, _stamp=None):
    """截图做成样式类 .fg-shot-<名字>，背景是 data URI。"""
    rules = []
    for n in names:
        data = base64.b64encode((SHOTS / f"{n}.webp").read_bytes()).decode()
        rules.append(f".fg-shot-{n}{{background-image:url(data:image/webp;base64,{data})}}")
    return "<style>" + "".join(rules) + "</style>"


def shot_names(slug, page):
    return [f"{slug}-{t[0]}" for t in page["tabs"] if t[0] != "ps"]


def _shots(names):
    stamp = tuple((SHOTS / f"{n}.webp").stat().st_mtime_ns for n in names)
    st.html(_shots_css(tuple(sorted(names)), stamp))


# ---------- 零件：商品卡、图层树、PS 图层面板、清单 ----------

CARDS = [("羊毛短靴", 599, 899, "轻暖防滑"), ("通勤托特包", 359, 499, "放得下 14 寸电脑"), ("保温随行杯", 129, 199, "12 小时保温"), ("缓震跑鞋", 469, 699, "单只 230 克"),
         ("圆框墨镜", 199, 299, "偏光防晒"), ("纯棉短袖", 89, 129, "柔软不变形"), ("防晒衣", 259, 399, "UPF50+"), ("运动双肩包", 299, 459, "背部透气")]


def _art(n, cls="", alt=False):
    return f'<i class="fg-pic fg-art-{n}{" fg-alt" if alt else ""}{" " + cls if cls else ""}"></i>'


def _card(n, alt=False, price=None, extra="", cls="", style=""):
    name, now, old, _ = CARDS[n - 1]
    cost = price or f"<strong>¥{now}</strong> <s>¥{old}</s>"
    return (f'<div class="fg-card{" " + cls if cls else ""}"{f" style={chr(34)}{style}{chr(34)}" if style else ""}>{_art(n, alt=alt)}'
            f'<b>{_esc(name)}</b><p>{cost}</p>{extra}</div>')


def _swap(a, b, cls=""):
    """两段文字轮流显示；减少动态效果时停在后一段"""
    return f'<span class="fg-swap{" " + cls if cls else ""}"><span>{a}</span><span>{b}</span></span>'


def _tree(title, rows, cls=""):
    """Figma 图层列表。rows：(图标, 名称, 层级)"""
    items = "".join(f'<li class="fg-lv{d}">{_icon(i)}<span>{_named(n)}</span></li>' for i, n, d in rows)
    return f'<div class="fg-tree{" " + cls if cls else ""}"><h6>{_esc(title)}</h6><ul>{items}</ul></div>'


PREFIXES = ("tab_header_", "tab_content_", "LongSlider_", "scroller_", "inactive_", "hotspot_", "content_", "active_", "panel_", "base_", "cut_", "tab_")


def _named(name):
    """切图命名的约定字段（cut_、hotspot_ 等）单独上色"""
    for pre in PREFIXES:
        if name.startswith(pre):
            return f'<b class="fg-pre">{_esc(pre)}</b>{_esc(name[len(pre):])}'
    return _esc(name)


def _ps_layers(rows, label="Photoshop 图层面板"):
    """仿 Photoshop 真实的图层面板（深灰界面，用户要求）：顶部「图层 / 通道 / 路径」页签、类型筛选、混合模式与不透明度、
    锁定与填充，图层行左侧是眼睛列，组带展开三角和文件夹图标，文字图层是「T」缩略图，像素图层是图像缩略图，
    底部是链接、fx、蒙版、调整图层、新建组、新建图层、删除一排按钮。
    rows：(类型, 名称, 层级, 是否选中)，类型为 open（展开的组）、group（折叠的组）、text、img1～img10（缩略图用第几张插图，末尾加 m 表示带图层蒙版）。"""
    out = []
    for kind, name, depth, on in rows:
        if kind in ("open", "group"):
            lead = (f'<i class="fg-ms fg-psl-tri">{"expand_more" if kind == "open" else "chevron_right"}</i>'
                    f'<i class="fg-ms fg-psl-dir">folder</i>')
        elif kind == "text":
            lead = '<i class="fg-psl-th fg-psl-tt">T</i>'
        else:
            mask = kind.endswith("m")
            lead = f'<i class="fg-psl-th fg-psl-ti fg-art-{kind[3:].rstrip("m")}"></i>' + ('<i class="fg-psl-th fg-psl-mask"></i>' if mask else "")
        out.append(f'<li class="fg-psl-d{depth}{" on" if on else ""}"><i class="fg-ms fg-psl-eye">visibility</i>'
                   f'<span class="fg-psl-name">{lead}<span>{_esc(name)}</span></span></li>')
    ms = lambda *names: "".join(f'<i class="fg-ms">{n}</i>' for n in names)
    return (f'<div class="fg-psl" role="img" aria-label="{_esc(label)}">'
            f'<div class="fg-psl-tabs"><b>图层</b><span>通道</span><span>路径</span><i class="fg-ms">menu</i></div>'
            f'<div class="fg-psl-bar"><span class="fg-psl-dd">{ms("search")}类型{ms("expand_more")}</span>'
            f'<span class="fg-psl-ic">{ms("image", "contrast", "title", "crop_square", "filter_none")}</span><em class="fg-psl-tog"></em></div>'
            f'<div class="fg-psl-bar"><span class="fg-psl-dd fg-psl-blend">正常{ms("expand_more")}</span>'
            f'<span class="fg-psl-kv">不透明度:<b>100%</b>{ms("expand_more")}</span></div>'
            f'<div class="fg-psl-bar"><span class="fg-psl-kv">锁定:<span class="fg-psl-ic">{ms("texture", "brush", "open_with", "crop_free", "lock")}</span></span>'
            f'<span class="fg-psl-kv">填充:<b>100%</b>{ms("expand_more")}</span></div>'
            f'<ul>{"".join(out)}</ul>'
            f'<div class="fg-psl-foot">{ms("link")}<i class="fg-psl-fx">fx</i>{ms("vignette", "contrast", "folder", "add_box", "delete")}</div></div>')


PS_ROWS = [("open", "主图 · 夏季上新", 0, False), ("open", "价格区", 1, False), ("text", "¥259", 2, True), ("text", "到手价", 2, False),
           ("group", "卖点标签", 1, False), ("img7m", "商品图", 1, False), ("img6", "插画-合并", 1, False), ("img3", "背景", 1, False)]


def _ps_panel():
    return _ps_layers(PS_ROWS, "Photoshop 图层面板：导出后的分层 PSD")


MARKS = {"ok": "check", "slow": "priority_high", "bad": "close"}


def _checks(rows):
    """状态清单。rows：(ok / slow / bad, 标题, 说明)"""
    return '<ul class="fg-checks">' + "".join(
        f'<li class="fg-c-{s}"><i>{_icon(MARKS[s])}</i><div><b>{_named(n)}</b><span>{_esc(t)}</span></div></li>' for s, n, t in rows) + "</ul>"


def _table(head, rows, cls="", hl=(), flag=()):
    """示意表格。单元格可以是文字，也可以是 HTML（以尖括号开头）；hl 是高亮的列，flag 是标红的 (行, 列)"""
    cell = lambda c: c if str(c).startswith("<") else _esc(c)
    th = "".join(f'<th{" class=fg-hl" if i in hl else ""}>{cell(h)}</th>' for i, h in enumerate(head))
    trs = "".join("<tr>" + "".join(
        f'<td class="{"fg-hl" if i in hl else ""}{" fg-flag" if (r, i) in flag else ""}">{cell(c)}</td>' for i, c in enumerate(row)) + "</tr>"
        for r, row in enumerate(rows))
    return f'<table class="fg-table{" " + cls if cls else ""}"><tr>{th}</tr>{trs}</table>'


def _sel(inner, cls=""):
    """Figma 选中框：蓝框加四个角的手柄"""
    return f'<span class="fg-sel{" " + cls if cls else ""}">{inner}<em></em><em></em><em></em><em></em></span>'


# ---------- 首屏主视觉 ----------

def _hero_layers():
    """图层搬家：一张主图拆成四层升起来，左边是 Figma 图层名，右边是对应的 Photoshop 图层"""
    faces = ["<i class=fg-iso-sun></i>", _art(7, "fg-iso-pic"), "<span class=fg-iso-tag>UPF50+</span><span class=fg-iso-tag>轻薄透气</span>",
             f'<span class="fg-iso-price">到手价{_sel("¥259")}</span>']
    layers = "".join(f'<div class="fg-iso-l fg-iso-l{k}" style="--k:{k}">{f}</div>' for k, f in enumerate(faces))
    figma = [("rectangle", "背景"), ("image", "商品图"), ("widgets", "卖点标签"), ("title", "¥259")]
    left = "".join(f'<li style="--k:{k}"><span>{_icon(i)}{_esc(n)}</span></li>' for k, (i, n) in enumerate(figma))
    thumbs = ['<i class="fg-psl-th fg-iso-sky"></i>', '<i class="fg-psl-th fg-psl-ti fg-art-7"></i>', _icon("folder"), '<i class="fg-psl-th fg-psl-tt">T</i>']
    right = "".join(f'<li style="--k:{k}"><span>{_icon("visibility")}{t}{_esc(figma[k][1])}</span></li>' for k, t in enumerate(thumbs))
    return (f'<div class="fg-iso" role="img" aria-label="一张商品主图拆成背景、商品图、卖点标签和价格四层，Figma 里的每一层都对应 Photoshop 里的一层">'
            f'<div class="fg-iso-s">{layers}</div><ul class="fg-iso-f"><li class="fg-iso-h">Figma 图层</li>{left}</ul>'
            f'<ul class="fg-iso-p"><li class="fg-iso-h">Photoshop 图层</li>{right}</ul></div>')


# 妙笔排图的商品卡墙，按画布顺序（从上到下、从左到右）：每行四张，前两张在插件窗口左边，后两张在右边
WALL = [(1, 0), (6, 0), (3, 0), (8, 0), (5, 0), (2, 0), (4, 0), (7, 0), (2, 1), (1, 1), (6, 1), (3, 1)]


def _plug(cls="", run=False):
    """浣客·妙笔排图 v1.5.0 的界面（液态玻璃），照插件 ui.html 的结构和尺寸画，单位都是 em（插件里的 12px）：改字号就能整块缩放。
    默认跟随网站深浅，fg-plug-l / fg-plug-d 固定浅色、深色。顶栏、底栏是 .fg-gl，折射由 assets/glass.js 算。
    run：正在批量处理，处理完变成「处理完成」。"""
    n = len(WALL)
    head = lambda k, t, meta="": f'<h6><i>{k}</i>{t}{f"<span>{meta}</span>" if meta else ""}</h6>'
    btn = lambda icon, t: f'<span class="fg-pb">{_icon(icon)}{t}</span>'
    act = lambda icon, t, d, on="": f'<div class="fg-pa{on}"><b>{_icon(icon)}{t}</b><span>{d}</span></div>'
    rows = "".join(f'<li{" class=on" if i == 1 else ""}><i>{i}</i><div><b>{_esc(name)}</b><span>{"双图款" if i in (3, 5) else "单图款"}</span></div><div><b>¥{now}</b><s>¥{old}</s></div></li>'
                   for i, (name, now, old, _) in enumerate(CARDS[:5], 1))
    name, now, old, sell = CARDS[0]
    nums = "".join(f"<span>{i}</span>" for i in range(1, n + 1))
    done = f'<div class="fg-ps fg-ps-ok">{_icon("check_circle")}<p>已处理 {n} 个商品卡（变体×{n}，文案×{n * 4}，图×{n}）</p></div>'
    doing = (f'<div class="fg-ps">{_icon("progress_activity")}<p>正在处理第 <span class="fg-run-n"><span>{nums}</span></span> / {n} 个商品卡…<u><i></i></u></p></div>' if run else "")
    return (f'<div class="fg-plug{" " + cls if cls else ""}"><div class="fg-plug-s">'
            f'<section>{head(1, "数据源", f"本地 · {n} 个")}<p>12月大促.xlsx › Products</p><div class="fg-p2">{btn("download", "获取 Google 表格")}{btn("table", "导入本地表格")}</div></section>'
            f'<section>{head(2, "批量处理")}<p>先在 Figma 中选中“跑价格”组，按表格行顺序依次填充。</p>'
            f'<div class="fg-p2">{act("layers", "批量处理（全部）", "变体 + 价格文案 + 产品图", " on")}{act("title", "只跑价格/文案", "不下载、不替换产品图")}</div>'
            f'<div class="fg-pt"><u class="fg-sw on"></u><div><b>价格前加 ￥ 符号</b><span>作用于到手价 / 原价 / 立省价</span></div></div></section>'
            f'<div class="fg-pss">{doing}{done}</div>'
            f'<section>{head(3, "商品列表", f"共 {n} 个")}<div class="fg-pq">{_icon("search")}搜索名称 / 变体</div><ul>{rows}</ul></section>'
            f'<section>{head(4, "单个应用")}<div class="fg-pd">{_art(1)}<dl><dt>中文名称</dt><dd>{name}</dd><dt>到手价</dt><dd>¥{now}</dd><dt>原价</dt><dd>¥{old}</dd><dt>卖点</dt><dd>{sell}</dd></dl></div>'
            f'{btn("ads_click", "应用到选中元素")}</section></div>'
            f'{_plug_bar()}<div class="fg-gl fg-plug-f"><i class="fg-logo"></i><b>rako</b><span>.im</span><em>关闭插件</em></div></div>')


def _plug_bar(cls=""):
    """插件 v1.5.0 的玻璃顶栏"""
    return (f'<div class="fg-gl fg-plug-h{" " + cls if cls else ""}"><i class="fg-logo"></i><b>浣客·妙笔排图</b><em>v1.5.0</em>'
            f'<span class="fg-plug-u"><i>设</i>设计师{_icon("logout")}</span></div>')


def _hero_glass():
    """妙笔排图：中间是 1.5 的玻璃界面，两边的商品卡按画布顺序一张张填好；填完后界面往下滚一段，内容从玻璃栏下面经过"""
    side = lambda cols: "".join(_card(a, bool(alt), extra="<u></u>", cls="fg-fill", style=f"--i:{i}") for i, (a, alt) in enumerate(WALL) if i % 4 in cols)
    return (f'<div class="fg-gls" role="img" aria-label="浣客·妙笔排图 1.5 的界面：顶栏和底栏是悬浮的玻璃胶囊，两边的十二张商品卡正按表格依次填好名称、价格和商品图">'
            f'<div class="fg-gls-w fg-gls-l"><div>{side((0, 1))}</div></div><div class="fg-gls-w fg-gls-r"><div>{side((2, 3))}</div></div>{_plug(run=True)}</div>')


def _hero_wipe():
    """表格转稿：左边是原来的乱表，右边是整理好的 Figma 表格，中间一条线从右边划过来"""
    raw = [("12月首页排期（最终版2）", "", "", "", "", ""), ("", "", "", "", "", ""), ("模块", "名称", "产品图", "价格", "商品卖点", "备注"),
           ("主推", "男子速干透气跑步鞋", "https://img…/a.webp", "599元", "轻便缓震", "先上这个"), ("", "女子休闲宽松卫衣", "https://img…/b.webp", "￥359", "保暖", ""),
           ("热门分类导航", "", "", "", "", ""), ("", "大童加绒运动裤", "https://img…/c.webp", "199.00", "加绒", "库存少"), ("", "运动水壶 750ml", "", "89", "", "图待补"),
           ("合计", "4 款", "", "", "", "")]
    rows = "".join(f'<tr><th>{i}</th>{"".join(f"<td>{_esc(c)}</td>" for c in r)}</tr>' for i, r in enumerate(raw, 1))
    xls = f'<table class="fg-xls"><tr><th></th>{"".join(f"<th>{c}</th>" for c in "ABCDEF")}</tr>{rows}</table>'
    tidy = _table(TABLE_HEAD, _table_rows(), "fg-figtable")
    return (f'<div class="fg-wipe" role="img" aria-label="左边是杂乱的原始表格，右边是整理好的 Figma 表格"><div class="fg-wipe-a"><h6>{_icon("table")}12月排期.xlsx</h6>{xls}</div>'
            f'<div class="fg-wipe-b"><div class="fg-frame"><h6>表格 · 12月首页排期</h6>{tidy}</div></div><i class="fg-wipe-l"></i></div>')


TABLE_HEAD = ["商品图", "中文名称", "到手价", "卖点"]


def _table_rows():
    rows = [(4, "男子透气跑步鞋", "599", "轻便缓震"), (9, "女子宽松卫衣", "359", "保暖"), (10, "大童保暖长裤", "199", "加绒"), (3, "运动水壶", "89", "大容量")]
    return [(_art(a), *rest) for a, *rest in rows]


def _tag(old, new, cls):
    """图层名标签：灰色旧名翻成规范的新名"""
    return f'<span class="fg-tag {cls}">{_swap(_esc(old), _named(new), "fg-once")}</span>'


def _module(tags=True):
    """切图命名：一个页面模块，每块切图和热区都挂着图层名"""
    t = _tag if tags else (lambda *a: "")
    cards = "".join(f'<div class="fg-spot">{_card(n, cls="fg-card-s")}{t(old, new, side)}</div>'
                    for n, old, new, side in ((1, "商品卡", "hotspot_女子羊毛短靴", "fg-tag-l"), (2, "商品卡 2", "hotspot_女子通勤托特包", "fg-tag-r")))
    return (f'<div class="fg-mod"><div class="fg-mod-head">{_art(1)}{_art(7)}<b>冬季上新</b><span>全场低至 5 折起</span>{t("Rectangle 12", "cut_bg", "fg-tag-l")}</div>'
            f'<div class="fg-mod-tabs"><span class="on">女子</span><span>男子</span><span>儿童</span>{t("Frame 41", "tab_header_", "fg-tag-r")}</div>'
            f'<div class="fg-mod-cards">{cards}</div><div class="fg-spot fg-mod-more"><span>查看全部</span>{t("Group 31", "hotspot_女子查看全部", "fg-tag-r")}</div>'
            f'{t("Frame 2087", "base_冬季上新", "fg-tag-l fg-tag-top")}</div>')


def _hero_module():
    return f'<div class="fg-modw" role="img" aria-label="一个页面模块，图层名从 Frame 2087 这样的默认名字，变成 base_、cut_、hotspot_ 开头的规范名字">{_module()}</div>'


HEROES = {"layers": _hero_layers, "glass": _hero_glass, "wipe": _hero_wipe, "module": _hero_module}


# ---------- 浣客·图层搬家 ----------

def _vis_type():
    """Photoshop 里双击改价格"""
    char = "".join(f"<p><span>{a}</span><b>{b}</b></p>" for a, b in (("字体", "思源黑体 CN"), ("字重", "Bold"), ("字号", "72 点"), ("行距", "86 点"), ("字距", "0")))
    return (f'<div class="fg-psw" role="img" aria-label="在 Photoshop 里双击价格，直接改数字"><div class="fg-psw-bar"><i></i><i></i><i></i><span>主图 · 夏季上新.psd @ 100%（¥259，RGB/8）</span></div>'
            f'<div class="fg-psw-body"><div class="fg-psw-doc">{_art(7)}<b>防晒衣</b><p>到手价<span class="fg-psw-t">¥{_swap("259", "239")}<i class="fg-caret"></i></span></p></div>'
            f'<div class="fg-char"><h6>字符</h6>{char}</div></div></div>')


def _vis_tree():
    figma = [("crop_free", "主图 · 夏季上新", 0), ("view_agenda", "价格区", 1), ("title", "¥259", 2), ("title", "到手价", 2),
             ("widgets", "卖点标签", 1), ("image", "商品图", 1), ("layers", "插画-合并", 1), ("rectangle", "背景", 1)]
    return (f'<div class="fg-pair">{_tree("Figma 图层", figma, "fg-tree-f")}<div class="fg-pipe"><i></i></div>'
            f'<div class="fg-tree-ps">{_ps_layers(PS_ROWS)}</div></div>')


def _vis_files():
    files = [("主图 · 夏季上新.psd", "1600 × 1600"), ("详情页.psd", "1500 × 2400"), ("活动海报 · 618.psd", "2160 × 3840"), ("店铺首页 Banner.psd", "3840 × 1200")]
    rows = "".join(f'<li><i>PSD</i><b>{_esc(n)}</b><span>{_esc(s)}</span>{_icon("check")}</li>' for n, s in files)
    return f'<ul class="fg-files">{rows}</ul><div class="fg-zip">{_icon("folder_zip")}<b>浣客·图层搬家 4 个画板.zip</b><span>2x 高清</span></div>'


def _vis_scale():
    return '<div class="fg-scale" role="img" aria-label="同一张 800 像素的画板，1x、2x、3x 导出"><div><b>3x</b><span>2400</span></div><div><b>2x</b><span>1600</span></div><div><b>1x</b><span>800</span></div></div>'


def _vis_import():
    return (f'<div class="fg-drop"><i>PSD</i><div><b>同事改完的主图.psd</b><span>拖进插件</span></div></div>'
            + _checks([("ok", "文字", "还是能改的文字"), ("ok", "形状", "变成可编辑的矢量"), ("ok", "蒙版、投影、内阴影", "照样还原"), ("slow", "外发光", "没有导入，报告里写明原因")]))


def _vis_update():
    pile = "<i>PSD</i><i>PSD</i><i>PSD</i>"
    return (f'<div class="fg-dirs"><div class="fg-dir">{_icon("folder")}<b>交付稿</b><span>12 个 PSD，原文件不变</span><div>{pile}</div></div><div class="fg-pipe"><i></i></div>'
            f'<div class="fg-dir fg-dir-on">{_icon("folder")}<b>已更新</b><span>12 个 PSD，打开不再提示</span><div>{pile}</div></div></div>')


BOARDS = [("电商主图", "800 × 800", "1/1", 7), ("详情页", "750 × 1200", "5/8", 1), ("活动海报", "1080 × 1920", "9/16", 4), ("店铺首页", "1920 × 960", "2/1", 8),
          ("社媒图文", "1080 × 1440", "3/4", 2), ("界面设计", "390 × 844", "6/13", 5)]


def _boards(items):
    return "".join(f'<div class="fg-board" style="--r:{r}"><span>{_esc(n)}</span><div>{_art(a)}<u></u><u></u></div><small>{_esc(s)}</small></div>' for n, s, r, a in items)


def _vis_boards():
    return f'<div class="fg-boards">{_boards(BOARDS)}</div>'


def _canvas_artboards():
    """与右侧插件截图里勾选的四个画板一一对应（tools/figma_plugin_shots.py 的示例数据）"""
    items = [("主图 · 夏季上新", "800 × 800", "1/1", 7), ("详情页 · 首屏", "750 × 1200", "5/8", 1), ("活动海报 · 618", "1080 × 1920", "9/16", 4), ("店铺首页 Banner", "1920 × 600", "16/5", 8)]
    return f'<div class="fg-boards fg-boards-c">{_boards(items)}</div>'


# ---------- 浣客·妙笔排图 ----------

def _vis_fill():
    """表格里选中的一行，填进一张商品卡，每个字段标出图层名"""
    head = ["SKU", "中文名称", "到手价", "原价", "卖点"]
    rows = [(f"A100{i}", n, p, o, s) for i, (n, p, o, s) in enumerate(CARDS[:3], 1)]
    n, p, o, s = CARDS[0]
    fields = [("#中文名称", n, "fg-f-name"), ("#到手价", f"¥{p}", "fg-f-price"), ("#原价", f"<s>¥{o}</s>", "fg-f-old"), ("#卖点", s, "fg-f-sell")]
    lines = "".join(f'<div class="{c}"><b>{v}</b><code>{_esc(k)}</code></div>' for k, v, c in fields)
    return (f'<div class="fg-sheet"><h6>{_icon("table")}Products</h6>{_table(head, rows, "fg-row1")}</div><div class="fg-pipe fg-pipe-v"><i></i></div>'
            f'<div class="fg-big">{_art(1)}<div>{lines}</div><code class="fg-f-pic">#商品图</code></div>')


def _vis_variant():
    two = f'<div class="fg-card fg-two"><div>{_art(3)}{_art(3, alt=True)}</div><b>保温随行杯</b><p><strong>¥129</strong> <s>¥199</s></p></div>'
    return (f'<div class="fg-flow" role="img" aria-label="按表格的组件示例列，把单图款商品卡换成双图款"><div class="fg-seat"><em>单图款</em>{_card(3)}</div><div class="fg-pipe"><i></i></div>'
            f'<div class="fg-node">{_icon("table_rows")}<b>组件示例</b><span>双图款</span></div><div class="fg-pipe"><i></i></div>'
            f'<div class="fg-seat fg-seat-on"><em>双图款</em>{two}</div></div>')


def _vis_reprice():
    new = {1: 549, 4: 429, 7: 229, 8: 269}
    cards = "".join(_card(n, price=f'<strong>¥{_swap(CARDS[n - 1][1], p)}</strong> <s>¥{CARDS[n - 1][2]}</s>', cls="fg-card-s") for n, p in new.items())
    return f'<div class="fg-reprice">{cards}</div>'


def _vis_save():
    return '<div class="fg-math"><p><s>¥899</s><i>−</i>¥599</p><b><small>立省</small>300</b><code>#立省价</code></div>'


def _vis_why():
    return _checks([("ok", "填好 8 张商品卡", "版式、文案和商品图都换了"), ("slow", "1 行没有中文名称", "保留卡片上原来的文字"), ("slow", "1 张图是共享盘路径", "选一下图片文件夹就能配上")])


def _vis_pick():
    """插件 v1.5.0 的商品列表：搜索、上下键选中、应用按钮"""
    items = [(8, False, "运动双肩包", "单图款", 299), (2, False, "通勤托特包", "单图款", 359), (2, True, "轻便帆布包", "双图款", 159)]
    rows = "".join(f'<li{" class=on" if i == 1 else ""}>{_art(n, alt=alt)}<div><b>{_esc(name)}</b><span>{kind}</span></div><strong>¥{price}</strong></li>'
                   for i, (n, alt, name, kind, price) in enumerate(items))
    return (f'<div class="fg-pick"><div class="fg-search">{_icon("search")}包<i class="fg-caret"></i><kbd>↑</kbd><kbd>↓</kbd></div><ul>{rows}</ul>'
            f'<div class="fg-apply">{_icon("ads_click")}应用到选中元素</div></div>')


def _vis_sku():
    items = [(1, "A1001_正面.jpg", "A1001"), (2, "A1002.jpg", "A1002"), (4, "A1004_侧面.jpg", "A1004"), (8, "A1008.jpg", "A1008")]
    rows = "".join(f'<li>{_art(n)}<code>{_esc(f).replace(sku, f"<b>{sku}</b>")}</code><u></u><span><b>{sku}</b>{_esc(CARDS[n - 1][0])}</span>{_icon("check")}</li>' for n, f, sku in items)
    return f'<ul class="fg-sku">{rows}</ul>'


# 1.5 的玻璃界面（page["look"]）

def _look_macro():
    """把插件界面放大：内容跟着页面滚动，从玻璃顶栏、底栏下面经过"""
    return f'<div class="fg-macro" role="img" aria-label="放大的插件界面：内容从玻璃顶栏和底栏下面滚过，边缘有折射">{_plug()}</div>'


def _look_switch():
    """能点的开关：打开后价格前面加上 ¥；按住时滑块变成玻璃（纯 CSS）"""
    return ('<div class="fg-try"><div class="fg-try-p"><span><i>¥</i>599</span><s><i>¥</i>899</s></div>'
            '<label class="fg-try-l"><input type="checkbox" class="fg-sw" checked>价格前加 ￥ 符号</label></div>')


def _look_theme():
    """浅色、深色各一个窗口，叠在一起"""
    return f'<div class="fg-duo" role="img" aria-label="插件的浅色和深色界面">{_plug("fg-plug-l")}{_plug("fg-plug-d")}</div>'


def _look_solid():
    """同一段内容上的两条顶栏：上面是玻璃，下面是系统开了「降低透明度」后的实底"""
    strip = "".join(f"<i class='fg-art-{n}'></i>" for n in (4, 8, 7, 1, 3, 9))
    row = lambda label, cls: f'<div><em>{label}</em><div class="fg-solid-s">{strip}{_plug_bar(cls)}</div></div>'
    return f'<div class="fg-solid">{row("平时", "")}{row("降低透明度时", "fg-gl-solid")}</div>'


LOOKS = {"macro": _look_macro, "switch": _look_switch, "theme": _look_theme, "solid": _look_solid}


def _canvas_cards():
    return f'<div class="fg-cwall"><h6>跑价格</h6>{"".join(_card(n, cls="fg-card-s") for n in range(1, 9))}</div>'


# ---------- 浣客·表格转稿 ----------

def _vis_clean():
    """三条整理规则：找表头、统一列名、去掉多余的行"""
    mini = "".join(f'<li{" class=on" if i == 3 else ""}><i>{i}</i>{_esc(t)}</li>' for i, t in enumerate(("12月首页排期（最终版2）", "", "模块　名称　产品图　价格"), 1))
    names = "".join(f"<span>{_esc(t)}</span>" for t in ("产品图", "图片链接", "主图地址"))
    cut = "".join(f"<s>{_esc(t)}</s>" for t in ("热门分类导航", "合计", "备注"))
    return ('<ul class="fg-rules">'
            f'<li><b>表头在哪</b><ol>{mini}</ol><em>含「名称」的那一行</em></li>'
            f'<li><b>列名统一</b><div class="fg-chips">{names}</div><em>都叫「商品图」</em></li>'
            f'<li><b>多余的去掉</b><div class="fg-chips">{cut}</div><em>不会带进结果</em></li></ul>')


def _vis_outputs():
    grid = _table(["名称", "到手价"], [("男子透气跑步鞋", "599"), ("女子宽松卫衣", "359"), ("大童保暖长裤", "199")], "fg-figtable")
    rows = [("名称", "分类", "到手价"), ("男子透气跑步鞋", "鞋类", "599"), ("女子宽松卫衣", "上装", "359"), ("大童保暖长裤", "下装", "199"), ("运动水壶", "配件", "89")]
    xls = "".join("<tr>" + "".join(f"<td>{_esc(c)}</td>" for c in r) + "</tr>" for r in rows)
    return ('<div class="fg-outs">'
            f'<div><div class="fg-out-v">{grid}</div><h3>生成 Figma 表格</h3><p>自动布局，每一格都是图层，样式随便改。</p></div>'
            f'<div><div class="fg-out-v fg-out-c">{_card(4, cls="fg-card-s")}{_card(8, cls="fg-card-s")}</div><h3>填进设计模板</h3><p>图层名写成「#列名」，文字和图片自动换上。</p></div>'
            f'<div><div class="fg-out-v fg-out-x"><h6>{_icon("table")}整理好的表格.xlsx</h6><table>{xls}</table></div><h3>导出 Excel</h3><p>整理好的结果，再发回给运营。</p></div></div>')


def _vis_columns():
    items = [("关键词映射", "跑步鞋 | 跑鞋 => 鞋", "男子透气跑步鞋", "鞋"), ("模板拼接", "{名称} · {颜色}", "短袖，白", "短袖 · 白"),
             ("正则提取", r"\d+ml", "运动水壶 750ml", "750ml"), ("截取前几个字", "前 4 个字", "轻便缓震回弹", "轻便缓震")]
    rows = "".join(f'<li><div><b>{_esc(a)}</b><code>{_esc(b)}</code></div><span>{_esc(c)}</span>{_icon("arrow_forward")}<strong>{_esc(d)}</strong></li>' for a, b, c, d in items)
    return f'<ul class="fg-cols">{rows}</ul>'


def _vis_sources():
    items = [("description", "Excel", ".xlsx / .xls"), ("csv", "CSV", "逗号分隔"), ("content_paste", "粘贴", "复制一块区域"), ("add_link", "Google 表格", "贴上链接")]
    return '<div class="fg-tiles">' + "".join(f"<div>{_icon(i)}<b>{_esc(a)}</b><span>{_esc(b)}</span></div>" for i, a, b in items) + "</div>"


def _vis_flag():
    return ('<div class="fg-sheet">' + _table(["名称", "组件示例"], [("男子速干透气跑步鞋", "鞋类"), ("女子休闲宽松卫衣", "上装"), ("运动水壶 750ml", "未识别")], flag=((2, 1),)) + "</div>")


def _vis_images():
    rows = "".join(f'<li><code>https://img…/{f}</code>{_icon("arrow_forward")}{_art(n)}</li>' for n, f in ((4, "a1004.webp"), (9, "a1009.png"), (10, "a1010.jpg")))
    return f'<ul class="fg-imgs">{rows}</ul>'


def _vis_preset():
    own = "".join(f'<li{" class=on" if i == 2 else ""}>{_icon("bookmark")}<b>{_esc(a)}</b><span>{_esc(b)}</span></li>'
                  for i, (a, b) in enumerate((("通用", "内置"), ("运营线框提取", "内置"), ("大促价格表", "我的预设"))))
    mates = "".join(f"<div>{_icon('person')}<b>{_esc(n)}</b><span>已导入</span></div>" for n in ("运营同事", "设计同事"))
    return (f'<div class="fg-preset"><ul>{own}</ul><div class="fg-pipe"><i></i></div><div class="fg-node">{_icon("data_object")}<b>大促价格表.json</b><span>导出预设</span></div>'
            f'<div class="fg-pipe"><i></i></div><div class="fg-mates">{mates}</div></div>')


def _canvas_table():
    return f'<div class="fg-frame fg-frame-c"><h6>表格 · 12月首页排期</h6>{_table(TABLE_HEAD, _table_rows(), "fg-figtable")}</div>'


# ---------- 浣客·切图命名 ----------

def _vis_rename():
    before = [("crop_free", "Frame 2087", 0), ("rectangle", "Rectangle 12", 1), ("title", "冬季上新", 1), ("crop_free", "Frame 41", 1), ("widgets", "商品卡", 1),
              ("widgets", "商品卡", 1), ("widgets", "按钮", 1)]
    after = [("crop_free", "base_冬季上新", 0), ("image", "cut_bg", 1), ("tab", "tab_冬季上新", 1), ("image", "cut_女子热卖单品", 2), ("ads_click", "hotspot_女子羊毛短靴", 2),
             ("ads_click", "hotspot_女子通勤托特包", 2), ("ads_click", "hotspot_女子查看全部", 2)]
    return f'<div class="fg-ba">{_tree("原来的图层", before)}{_tree("命名以后", after, "fg-tree-on")}</div>'


def _vis_struct():
    bar = '<div class="fg-mod-tabs"><span class="on">女子</span><span>男子</span><span>儿童</span></div>'
    panels = "".join(f'<div><code>panel_{t}</code>{_art(n)}{_art(m)}</div>' for t, n, m in (("女子", 1, 2), ("男子", 4, 8), ("儿童", 10, 6)))
    tabs = [("tab", "tab_冬季上新", 0), ("view_carousel", "tab_content_", 1), ("crop_free", "panel_女子", 2), ("crop_free", "panel_男子", 2),
            ("toolbar", "tab_header_", 1), ("check_box_outline_blank", "inactive_", 2), ("check_box", "active_", 2)]
    slide = [("panorama", "LongSlider_新品", 0), ("swipe", "scroller_", 1), ("image", "content_", 2)]
    strip = "".join(_art(n) for n in (7, 5, 3, 8, 6))
    return (f'<div class="fg-struct"><div><h3>TAB</h3><div class="fg-st-v">{bar}<div class="fg-panels">{panels}</div></div>{_tree("自动搭好的结构", tabs)}</div>'
            f'<div><h3>长图滑动</h3><div class="fg-st-v"><div class="fg-strip"><i class="fg-strip-w"></i>{strip}</div></div>{_tree("自动搭好的结构", slide)}</div></div>')


def _vis_report():
    return ('<div class="fg-stat"><div class="fg-c-bad"><b>2</b>错误</div><div class="fg-c-slow"><b>1</b>提醒</div><div><b>726 × 1820</b>模块宽高</div></div>'
            + _checks([("bad", "cut_女子-选中", "名字里不能有「-」，只能用中英文和数字"), ("bad", "Rectangle 8", "隐藏图层，要求不能有隐藏"), ("slow", "cit_头图", "前缀像是拼错了，可能想写 cut_")]))


def _vis_limit():
    dup = "".join(f"<li>{_named(n)}</li>" for n in ("hotspot_女子查看全部", "hotspot_女子查看全部1", "hotspot_女子查看全部2"))
    return f'<div class="fg-limit"><p><b>20</b><span>个字封顶</span></p><ul>{dup}</ul></div>'


def _vis_undo():
    return '<div class="fg-keys"><kbd>Ctrl</kbd><i>+</i><kbd>Z</kbd></div>'


def _vis_batch():
    tabs = ("女子", "男子", "儿童")
    arts = ((1, 2), (4, 8), (10, 6))
    boards = "".join('<div class="fg-sec-b"><p>' + "".join(f'<span{" class=on" if i == k else ""}>{t}</span>' for i, t in enumerate(tabs)) + f"</p>{_art(a)}{_art(b)}</div>"
                     for k, (a, b) in enumerate(arts))
    return f'<div class="fg-sec"><h6>冬季上新 · 分区</h6>{boards}<em>{_icon("done_all")}3 个画板，一次预览、一次应用</em></div>'


def _vis_fields():
    items = [("base_", "模块根节点"), ("cut_", "切图"), ("hotspot_", "热区"), ("tab_", "TAB 模块"), ("tab_header_", "TAB 按钮区"), ("tab_content_", "TAB 内容区"),
             ("active_", "选中"), ("inactive_", "未选中"), ("panel_", "一页内容"), ("LongSlider_", "长图滑动"), ("scroller_", "滑动区域"), ("content_", "滑动内容")]
    return '<ul class="fg-fields">' + "".join(f"<li><b>{a}</b><span>{_esc(b)}</span></li>" for a, b in items) + "</ul>"


def _canvas_module():
    return f'<div class="fg-modc">{_module()}</div>'


VISUALS = {"type": _vis_type, "tree": _vis_tree, "files": _vis_files, "scale": _vis_scale, "import": _vis_import, "update": _vis_update, "boards": _vis_boards,
           "fill": _vis_fill, "variant": _vis_variant, "reprice": _vis_reprice, "save": _vis_save, "why": _vis_why, "pick": _vis_pick, "sku": _vis_sku,
           "clean": _vis_clean, "outputs": _vis_outputs, "columns": _vis_columns, "sources": _vis_sources, "flag": _vis_flag, "images": _vis_images, "preset": _vis_preset,
           "rename": _vis_rename, "struct": _vis_struct, "report": _vis_report, "limit": _vis_limit, "undo": _vis_undo, "batch": _vis_batch, "fields": _vis_fields}
CANVAS = {"artboards": _canvas_artboards, "cards": _canvas_cards, "table": _canvas_table, "module": _canvas_module}


# ---------- 各段 ----------

def _h2(text, sub=""):
    return f'<div class="fg-h2"><h2>{_esc(text)}</h2>{f"<p>{_esc(sub)}</p>" if sub else ""}</div>'


def _asks(items):
    return '<section class="fg-asks">' + "".join(f"<div><h3>{_esc(a)}</h3><p>{_esc(b)}</p></div>" for a, b in items) + "</section>"


def _row(r):
    lis = "".join(f"<li><b>{_esc(a)}</b><p>{_esc(b)}</p></li>" for a, b in r["items"])
    return (f'<section class="fg-row"><div class="fg-row-t"><h2>{_title(r["title"])}</h2><p class="fg-lead">{_esc(r["lead"])}</p><ul>{lis}</ul></div>'
            f'<div class="fg-tile fg-row-v fg-v-{r["visual"]}">{VISUALS[r["visual"]]()}</div></section>')


def _big(b):
    facts = "".join(f"<li>{_icon(i)}{_esc(t)}</li>" for i, t in b["facts"])
    return (f'<section class="fg-tile fg-bigc"><div class="fg-bigc-t"><h2>{_title(b["title"])}</h2><p class="fg-lead">{_esc(b["lead"])}</p></div>'
            f'{VISUALS[b["visual"]]()}<ul class="fg-facts">{facts}</ul></section>')


def _look(v):
    """界面介绍（可选）：上面一张通栏的放大图，下面三张小卡"""
    cells = "".join(f'<div class="fg-tile fg-lk-{k}"><div class="fg-b-t"><h3>{_esc(t)}</h3><p>{_esc(d)}</p></div>{LOOKS[k]()}</div>' for t, d, k in v["cells"])
    return (f'<section class="fg-look"><div class="fg-tile fg-look-t"><div class="fg-bigc-t"><h2>{_title(v["title"])}</h2><p class="fg-lead">{_esc(v["lead"])}</p></div>{LOOKS[v["visual"]]()}</div>'
            f'{cells}</section>')


def _bento(b):
    cells = "".join(f'<div class="fg-tile fg-b{w} fg-v-{v}"><div class="fg-b-t"><h3>{_esc(t)}</h3><p>{_esc(d)}</p></div>{VISUALS[v]()}</div>' for w, t, d, v in b["cells"])
    return _h2(b["title"]) + f'<section class="fg-bento">{cells}</section>'


def _tabs(slug, page):
    """深色窗口里左边是画布、右边是插件真实界面；上面的分段按钮切换，选中块滑过去（纯 CSS）"""
    radios, labels, panes = [], [], []
    for i, (state, label, icon) in enumerate(page["tabs"]):
        rid = f"fg-tab-{slug}-{i}"
        radios.append(f'<input type="radio" name="fg-tab-{slug}" id="{rid}" class="fg-tab-r fg-tab-r{i}"{" checked" if i == 0 else ""}>')
        labels.append(f'<label for="{rid}" class="fg-tab-l{i}">{_icon(icon)}{_esc(label)}</label>')
        side = _ps_panel() if state == "ps" else f'<div class="fg-shot fg-shot-{slug}-{state}" role="img" aria-label="插件界面：{_esc(label)}"></div>'
        panes.append(f'<div class="fg-pane fg-pane{i}">{side}</div>')
    return (f'<div class="fg-tabs">{"".join(radios)}<div class="fg-segw"><div class="fg-seg"><i></i>{"".join(labels)}</div></div>'
            f'<div class="fg-win"><div class="fg-win-bar"><i></i><i></i><i></i><span>设计稿.fig</span></div>'
            f'<div class="fg-win-body"><div class="fg-canvas">{CANVAS[page["canvas"]]()}</div><div class="fg-panel">{"".join(panes)}</div></div></div></div>')


def _privacy(v):
    cells = "".join(f"<div>{_icon(i)}<h3>{_esc(a)}</h3><p>{_esc(b)}</p></div>" for i, a, b in v["items"])
    return (f'<section class="fg-tile fg-priv"><div><h2>{_title(v["title"])}</h2><p class="fg-lead">{_esc(v["lead"])}</p></div><div class="fg-priv-g">{cells}</div></section>')


def _prepare(items):
    cells = "".join(f"<div><b>{_esc(a)}</b><p>{_esc(b)}</p></div>" for a, b in items)
    return _h2("用之前，先备好这三样") + f'<section class="fg-needs">{cells}</section>'


def _install(steps):
    n = "零一二三四五六七八九"[len(steps)]
    cells = "".join(f'<li><i>{k}</i><h3>{_esc(t)}</h3><p>{_esc(d)}</p></li>' for k, (t, d) in enumerate(steps, 1))
    return ('<div id="fg-install"></div>' + _h2(f"{n}步装好", "要用 Figma 桌面版（Windows / macOS），网页版不能导入本地插件")
            + f'<ol class="fg-steps">{cells}</ol>')


def _other(slug, plugins):
    cards = "".join(f'<a class="fg-tile fg-other" href="/{o["url"]}" target="_self"><b>{_esc(o["nav"])}</b><p>{_esc(o["page"]["short"])}</p>'
                    f'<div><div class="fg-shot fg-shot-{s}-{o["page"]["tabs"][0][0]}" role="img" aria-label="{_esc(o["nav"])} 界面"></div></div></a>'
                    for s, o in plugins.items() if s != slug)
    return _h2("浣客的其他插件") + f'<div class="fg-others">{cards}</div>'


def render(slug, plugins, info, zip_name, zip_data, install_steps):
    p = plugins[slug]
    page = p["page"]
    st.html(ASSETS / "figma.css")
    st.html(_art_css())
    size = f"{len(zip_data) / 1024:.0f}"
    ver = f"v{info['version']} · " if info.get("version") else ""

    def download(label, key):
        st.download_button(label, zip_data, file_name=zip_name, mime="application/zip", type="primary", icon=":material/download:", key=key,
                           width="content", on_click="ignore")

    with st.container(key="fg-page"):
        with st.container(key="fg-hero"):
            st.html(f'<div class="fg-badge">{_icon("extension")}{_esc(page.get("badge", "Figma 插件 · 浣客出品"))}</div>')
            st.title(p["nav"], anchor=False)
            st.html(f'<div class="fg-slogan">{_title(page["hero"])}</div><p class="fg-sub">{_esc(page["sub"])}</p>')
            with st.container(horizontal=True, horizontal_alignment="center", key="fg-cta"):
                download("免费下载", "fg-download")
                st.html('<a class="fg-btn2" href="#fg-install" target="_self">怎么安装</a>', width="content")
            st.html(f'<p class="fg-meta">{_esc(ver)}{_esc(info["date"])} 更新 · ZIP {size} KB · Figma 桌面版（Windows / macOS）'
                    f'{" · 需登录 rako.im 账号" if p.get("login") else ""}</p>')
            st.html(HEROES[page["visual"]]())
        # 第二屏直接讲痛点；插件窗口演示不紧跟首屏（都是用户要求）
        st.html(_asks(page["asks"]))
        st.html(_row(page["row"]))
        if page.get("look"):
            st.html(_look(page["look"]))
        st.html(_big(page["big"]))
        st.html(_bento(page["bento"]))
        st.html(_h2("看看实际操作") + _tabs(slug, page))
        st.html(_privacy(page["privacy"]))
        if p.get("prepare"):
            st.html(_prepare(p["prepare"]))
        st.html(_install(install_steps))
        st.html(_h2("常见问题"))
        with st.container(key="fg-faq"):
            for q, a in p["faq"]:
                with st.expander(q):
                    st.write(a)
        with st.container(key="fg-end"):
            st.html(f'<div class="fg-end-t">{_title(page["cta"])}</div>')
            download(f"免费下载 {p['nav']}", "fg-download-2")
        st.html(_other(slug, plugins))
        src = (f'源码在 <a href="https://github.com/{p["repo"]}" target="_blank" rel="noopener noreferrer">GitHub</a>'
               f'，当前版本对应提交 {_esc(info["commit"][:7])}。' if p["public"] else "")
        st.html(f'<p class="fg-note">{src}页面里的商品、价格和图层名都是示例。</p>')
        # 截图放最后发，先让文字出来
        _shots(sorted({*shot_names(slug, page), *(f"{s}-{o['page']['tabs'][0][0]}" for s, o in plugins.items() if s != slug)}))

"""Figma 插件介绍页的版式（/figma、/figma-product、/figma-table、/figma-slice）：版式参考 pszhuli.com（用户要求），文案和代码都是自己写的。

从上到下：首屏（大标题里的关键词套 Figma 选框、下载 + 安装步骤两个按钮）→ 渐变横幅（痛点）→ 左右交替的功能行 →
深色窗口里的插件真实界面截图，下方页签切换（纯 CSS 单选框，不用脚本）→ 准备工作 → 适用场景 →
数字 → 更多能力图标墙 → 安装 → 常见问题 → 收尾下载 → 其他插件。
文案在 mod_figma.PLUGINS[...]["page"]；截图是 assets/figma/*.webp（tools/figma_plugin_shots.py 拍的），
以 data URI 写进一段样式里，同一张图在页面里用多次也只传一份。样式在 assets/figma.css。
"""
import base64
import html
from pathlib import Path

import streamlit as st

ASSETS = Path(__file__).resolve().parent.parent / "assets"
SHOTS = ASSETS / "figma"


def _esc(text):
    return html.escape(str(text))


def _icon(name):
    return f'<span class="fg-ms" aria-hidden="true">{_esc(name)}</span>'


@st.cache_data(show_spinner=False)
def _shots_css(names, _stamp=None):
    """截图做成样式类 .fg-shot-<名字>，背景是 data URI。"""
    rules = []
    for n in names:
        data = base64.b64encode((SHOTS / f"{n}.webp").read_bytes()).decode()
        rules.append(f".fg-shot-{n}{{background-image:url(data:image/webp;base64,{data})}}")
    return "<style>" + "".join(rules) + "</style>"


def shot_names(slug, page):
    return [f"{slug}-{s}" for s in {t[0] for t in page["tabs"] if t[0] != "ps"} | {page["banner"]["shot"]}]


def _shots(names):
    stamp = tuple((SHOTS / f"{n}.webp").stat().st_mtime_ns for n in names)
    st.html(_shots_css(tuple(sorted(names)), stamp))


# ---------- 画布与示意图（纯 HTML/CSS，颜色走 figma.css 的变量） ----------

def _canvas_artboards():
    boards = [("主图 · 夏季上新", "800 × 800", "sq"), ("详情页 · 首屏", "750 × 1200", "tall"),
              ("活动海报 · 618", "1080 × 1920", "poster"), ("店铺首页 Banner", "1920 × 600", "wide")]
    items = "".join(
        f'<div class="fg-board fg-board-{k}"><span>{_esc(n)} <em>{_esc(s)}</em></span><div class="fg-board-art"><i></i><i></i><i></i><b></b></div></div>'
        for n, s, k in boards)
    return f'<div class="fg-boards">{items}</div>'


CARDS = [("羊毛短靴", "599", "899"), ("通勤托特包", "359", "499"), ("保温随行杯", "129", "199"), ("缓震跑鞋", "469", "699"),
         ("圆框墨镜", "199", "299"), ("纯棉短袖", "89", "129"), ("防晒衣", "259", "399"), ("运动双肩包", "299", "459")]


def _mini_cards(n=8, numbered=False):
    out = []
    for i, (name, price, old) in enumerate(CARDS[:n], 1):
        badge = f'<u>{i}</u>' if numbered else ""
        out.append(f'<div class="fg-card fg-card-{i}">{badge}<div class="fg-card-img"></div>'
                   f'<b>{_esc(name)}</b><span>¥{price} <s>¥{old}</s></span></div>')
    return "".join(out)


def _canvas_cards():
    return f'<div class="fg-wall fg-wall-canvas"><div class="fg-wall-tag">跑价格</div>{_mini_cards()}</div>'


def _ps_layers(rows, label="Photoshop 图层面板"):
    """仿 Photoshop 真实的图层面板（深灰界面）：顶部「图层 / 通道 / 路径」页签、类型筛选、混合模式与不透明度、
    锁定与填充，图层行左侧是眼睛列，组带展开三角和文件夹图标，文字图层是「T」缩略图，像素图层是图像缩略图，
    底部是链接、fx、蒙版、调整图层、新建组、新建图层、删除一排按钮。
    rows：(类型, 名称, 层级, 是否选中)，类型为 open（展开的组）、group（折叠的组）、text、img1～img8（缩略图配色）。"""
    out = []
    for kind, name, depth, on in rows:
        if kind in ("open", "group"):
            lead = (f'<i class="fg-ms fg-psl-tri">{"expand_more" if kind == "open" else "chevron_right"}</i>'
                    f'<i class="fg-ms fg-psl-dir">folder</i>')
        elif kind == "text":
            lead = '<i class="fg-psl-th fg-psl-tt">T</i>'
        else:
            lead = f'<i class="fg-psl-th fg-psl-ti fg-card-{kind[3:]}"></i>'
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


def _ps_panel():
    rows = [("open", "主图 · 夏季上新", 0, False), ("open", "价格区", 1, False), ("text", "¥599", 2, True),
            ("text", "到手价", 2, False), ("group", "卖点标签", 1, False), ("text", "双面羊毛 轻暖防滑", 1, False),
            ("img1", "商品图", 1, False), ("img6", "背景", 1, False)]
    return _ps_layers(rows, "Photoshop 图层面板：导出后的分层 PSD")


def _vis_text():
    return ('<div class="fg-vis fg-vis-text"><div class="fg-doc"><div class="fg-doc-price">'
            '<span class="fg-sel">到手价 <b>¥599</b><i class="fg-caret"></i><em></em><em></em><em></em><em></em></span></div>'
            '<div class="fg-doc-lines"><i></i><i></i></div></div>'
            '<div class="fg-char"><div class="fg-char-h">字符</div>'
            '<p><span>字体</span><b>思源黑体 CN</b></p><p><span>字重</span><b>Bold</b></p>'
            '<p><span>字号</span><b>48 pt</b></p><p><span>字距</span><b>0</b></p></div></div>')


def _tree(rows):
    return "<ul>" + "".join(f'<li class="fg-lv{d}">{_icon(i)}<span>{_esc(n)}</span></li>' for i, n, d in rows) + "</ul>"


def _vis_tree():
    figma = [("crop_square", "主图 · 夏季上新", 0), ("crop_free", "价格区", 1), ("title", "¥599", 2), ("title", "到手价", 2),
             ("widgets", "卖点标签（组件）", 1), ("image", "商品图", 1), ("layers", "插画-合并", 1)]
    ps = [("open", "主图 · 夏季上新", 0, False), ("open", "价格区", 1, False), ("text", "¥599", 2, True),
          ("text", "到手价", 2, False), ("group", "卖点标签", 1, False), ("img1", "商品图", 1, False), ("img4", "插画", 1, False)]
    return (f'<div class="fg-vis fg-vis-tree"><div class="fg-tree"><h5>Figma 图层</h5>{_tree(figma)}</div>'
            f'<div class="fg-arrow">{_icon("arrow_forward")}</div>'
            f'<div class="fg-tree-ps">{_ps_layers(ps)}<p>导出后在 Photoshop 里打开</p></div></div>')


def _vis_files():
    files = [("主图 · 夏季上新.psd", "1600 × 1600"), ("详情页 · 首屏.psd", "1500 × 2400"),
             ("活动海报 · 618.psd", "2160 × 3840"), ("店铺首页 Banner.psd", "3840 × 1200")]
    rows = "".join(f'<li><i>PSD</i><span>{_esc(n)}</span><em>{_esc(s)}</em></li>' for n, s in files)
    return (f'<div class="fg-vis fg-vis-files"><ul>{rows}</ul>'
            f'<div class="fg-zip">{_icon("folder_zip")}<span>浣客·图层搬家 4 个画板.zip</span><em>2x 高清</em></div></div>')


def _vis_sheet():
    head = ["中文名称", "组件示例", "到手价", "原价", "卖点"]
    rows = [("羊毛短靴", "单图款", "599", "899", "轻暖防滑"), ("通勤托特包", "单图款", "359", "499", "可放 14 寸电脑"),
            ("保温随行杯", "双图款", "129", "199", "12 小时保温"), ("缓震跑鞋", "单图款", "469", "699", "轻至 230g")]
    table = ("<table><tr>" + "".join(f"<th>{_esc(h)}</th>" for h in head) + "</tr>"
             + "".join("<tr>" + "".join(f"<td>{_esc(c)}</td>" for c in r) + "</tr>" for r in rows) + "</table>")
    return (f'<div class="fg-vis fg-vis-sheet"><div class="fg-sheet"><div class="fg-sheet-bar">{_icon("table")} Products</div>{table}</div>'
            f'<div class="fg-arrow">{_icon("arrow_forward")}</div><div class="fg-wall fg-wall-1">{_mini_cards(1)}</div></div>')


def _vis_wall():
    return f'<div class="fg-vis fg-vis-wall"><div class="fg-wall">{_mini_cards(8, numbered=True)}</div></div>'


def _vis_variant():
    return ('<div class="fg-vis fg-vis-variant">'
            '<div class="fg-var"><span class="fg-var-tag">单图款</span><div class="fg-card fg-card-1"><div class="fg-card-img"></div><b>羊毛短靴</b><span>¥599 <s>¥899</s></span></div></div>'
            f'<div class="fg-arrow">{_icon("arrow_forward")}</div>'
            '<div class="fg-var"><span class="fg-var-tag on">双图款</span><div class="fg-card fg-card-3 fg-card-two"><div class="fg-card-img"></div><div class="fg-card-img"></div><b>保温随行杯</b><span>¥129 <s>¥199</s></span></div></div>'
            '</div>')


def _table_html(head, rows, hl=(), flag=None):
    """示意表格：hl 是要高亮的列（新增列），flag 是 (行, 列) 标红的单元格"""
    th = "".join(f'<th{" class=fg-hl" if i in hl else ""}>{_esc(h)}</th>' for i, h in enumerate(head))
    trs = "".join("<tr>" + "".join(
        f'<td class="{"fg-hl" if i in hl else ""}{" fg-flag" if flag == (r, i) else ""}">{_esc(c)}</td>' for i, c in enumerate(row)) + "</tr>"
        for r, row in enumerate(rows))
    return f"<table><tr>{th}</tr>{trs}</table>"


# 浣客·表格转稿（table-to-figma）的示意：整理规则、Figma 表格
TABLE_HEAD = ["名称", "中文名称", "到手价", "卖点"]
TABLE_ROWS = [("男子速干透气跑步鞋", "男子透气跑步鞋", "599", "轻便缓震"), ("女子休闲宽松卫衣", "女子宽松卫衣", "359", "保暖"),
              ("大童加绒运动裤", "大童保暖长裤", "199", "加绒"), ("运动水壶 750ml", "男子运动服装", "89", "经典")]


def _vis_rules():
    raw = [("12月首页排期", "", "", ""), ("模块", "名称", "产品图", "商品卖点"), ("主推", "男子速干透气跑步鞋", "a.jpg", "轻便缓震"),
           ("热门分类导航", "", "", "")]
    raw_t = _table_html(["A", "B", "C", "D"], raw)
    tidy = _table_html(["名称", "中文名称", "商品图", "卖点"], [("男子速干透气跑步鞋", "男子透气跑步鞋", "a.jpg", "轻便缓震")], hl=(1,))
    return (f'<div class="fg-vis fg-vis-sheet fg-vis-rules"><div class="fg-sheet fg-sheet-plain fg-sheet-raw"><div class="fg-sheet-bar">{_icon("table")} 原始表格</div>{raw_t}</div>'
            f'<div class="fg-arrow">{_icon("arrow_forward")}</div>'
            f'<div class="fg-sheet fg-sheet-plain"><div class="fg-sheet-bar">{_icon("tune")} 按规则整理</div>{tidy}</div></div>')


def _vis_table():
    return (f'<div class="fg-vis fg-vis-sheet"><div class="fg-sheet fg-sheet-plain fg-figtable">'
            f'<div class="fg-sheet-bar">{_icon("grid_on")} 表格 · 12月首页排期</div>{_table_html(TABLE_HEAD, TABLE_ROWS, flag=(3, 1))}</div></div>')


def _canvas_table():
    return (f'<div class="fg-sheet fg-sheet-plain fg-figtable fg-canvas-table">'
            f'{_table_html(TABLE_HEAD, TABLE_ROWS, flag=(3, 1))}</div>')


# 浣客·切图命名（slice-naming）的示意：命名前后的图层、TAB 结构、规范检查结果、选中的页面模块
def _named(name):
    """图层名里的约定字段（cut_、hotspot_ 等）单独上色"""
    for pre in ("tab_header_", "tab_content_", "LongSlider_", "scroller_", "inactive_", "hotspot_", "content_",
                "active_", "panel_", "base_", "cut_", "tab_"):
        if name.startswith(pre):
            return f'<b class="fg-pre">{_esc(pre)}</b>{_esc(name[len(pre):])}'
    return _esc(name)


def _slice_tree(title, rows, named=False):
    items = "".join(f'<li class="fg-lv{d}">{_icon(i)}<span>{_named(n) if named else _esc(n)}</span></li>' for i, n, d in rows)
    return f'<div class="fg-tree{" fg-tree-named" if named else ""}"><h5>{_esc(title)}</h5><ul>{items}</ul></div>'


def _vis_rename():
    before = [("crop_free", "Frame 2087", 0), ("crop_free", "Frame 2086", 1), ("image", "Rectangle 12", 2),
              ("crop_free", "Group 31", 2), ("widgets", "商品卡", 2), ("widgets", "商品卡", 2), ("widgets", "查看全部", 2)]
    after = [("crop_free", "base_冬季上新", 0), ("image", "cut_背景", 1), ("crop_free", "cut_冬季上新", 1),
             ("ads_click", "hotspot_羊毛短靴", 1), ("ads_click", "hotspot_通勤托特包", 1), ("ads_click", "hotspot_查看全部", 1)]
    return (f'<div class="fg-vis fg-vis-tree fg-vis-slice">{_slice_tree("原来的图层", before)}'
            f'<div class="fg-arrow">{_icon("arrow_forward")}</div>{_slice_tree("命名后", after, named=True)}</div>')


def _vis_tabs():
    bar = '<div class="fg-tabbar" aria-hidden="true"><span class="on">篮球</span><span>跑步</span><span>训练</span></div>'
    rows = [("tab", "tab_运动", 0), ("crop_free", "tab_header_", 1), ("check_box", "active_", 2), ("image", "cut_篮球选中", 3),
            ("check_box_outline_blank", "inactive_", 2), ("image", "cut_篮球未选中", 3), ("crop_free", "tab_content_", 1),
            ("view_carousel", "panel_篮球", 2), ("view_carousel", "panel_跑步", 2)]
    return (f'<div class="fg-vis fg-vis-tabs fg-vis-slice"><div class="fg-tabdemo">{bar}<div class="fg-tabpanel"><i></i><i></i><i></i></div></div>'
            f'<div class="fg-arrow">{_icon("arrow_forward")}</div>{_slice_tree("TAB 结构", rows, named=True)}</div>')


def _vis_report():
    issues = [("bad", "error", "cut_篮球-选中", "自定义名称含不允许的字符「-」，只能用中英文和数字"),
              ("bad", "error", "hotspot_查看全部", "名字重复：一个 base_ 里不能有两个"),
              ("bad", "error", "Rectangle 8", "隐藏图层：团队要求不能有隐藏"),
              ("warn", "warning", "base_冬季上新", "宽度 750，规范要求 726（按倍率出图可忽略）")]
    rows = "".join(f'<li class="fg-rep-{k}">{_icon(i)}<span><code>{_esc(n)}</code>{_esc(m)}</span></li>' for k, i, n, m in issues)
    return ('<div class="fg-vis fg-vis-report"><div class="fg-report">'
            '<div class="fg-rep-stats"><div class="fg-rep-bad"><b>3</b>错误</div><div class="fg-rep-warn"><b>1</b>提醒</div>'
            '<div><b>750×1820</b>项目宽×高</div></div>'
            f'<ul>{rows}</ul></div></div>')


def _canvas_slices():
    return ('<div class="fg-slices"><span class="fg-slices-tag">base_冬季上新</span>'
            '<div class="fg-sl-head"><em>cut_冬季上新</em></div>'
            '<div class="fg-sl-tabs"><span class="on">篮球</span><span>跑步</span><span>训练</span><em>tab_运动</em></div>'
            '<div class="fg-sl-cards"><div class="fg-card fg-card-1"><div class="fg-card-img"></div><b>羊毛短靴</b><span>¥599</span><i></i></div>'
            '<div class="fg-card fg-card-2"><div class="fg-card-img"></div><b>通勤托特包</b><span>¥359</span><i></i></div>'
            '<div class="fg-card fg-card-3"><div class="fg-card-img"></div><b>保温随行杯</b><span>¥129</span><i></i></div></div>'
            '<div class="fg-sl-more">查看全部<i></i><em>hotspot_查看全部</em></div></div>')


VISUALS = {"text": _vis_text, "tree": _vis_tree, "files": _vis_files, "sheet": _vis_sheet, "wall": _vis_wall, "variant": _vis_variant,
           "rules": _vis_rules, "table": _vis_table, "rename": _vis_rename, "tabs": _vis_tabs, "report": _vis_report}
CANVAS = {"artboards": _canvas_artboards, "cards": _canvas_cards, "table": _canvas_table, "slices": _canvas_slices}


# ---------- 各段 ----------

def _hero_title(h):
    pre, key, post = h
    return (f'<div class="fg-slogan">{_esc(pre)}<span class="fg-sel fg-sel-key">{_esc(key)}<em></em><em></em><em></em><em></em></span>'
            f'{_esc(post)}</div>')


def _tabs(slug, page):
    canvas = CANVAS[page["canvas"]]()
    radios, labels, panes = [], [], []
    for i, (state, label, icon) in enumerate(page["tabs"]):
        rid = f"fg-tab-{slug}-{i}"
        radios.append(f'<input type="radio" name="fg-tab-{slug}" id="{rid}" class="fg-tab-r fg-tab-r{i}"{" checked" if i == 0 else ""}>')
        labels.append(f'<label for="{rid}" class="fg-tab-l fg-tab-l{i}">{_icon(icon)}{_esc(label)}</label>')
        side = _ps_panel() if state == "ps" else f'<div class="fg-shot fg-shot-{slug}-{state}" role="img" aria-label="插件界面：{_esc(label)}"></div>'
        panes.append(f'<div class="fg-pane fg-pane{i}">{side}</div>')
    title = "设计稿.fig — Figma"
    return (f'<div class="fg-tabs">{"".join(radios)}'
            f'<div class="fg-win"><div class="fg-win-bar"><i></i><i></i><i></i><span>{title}</span></div>'
            f'<div class="fg-win-body"><div class="fg-canvas">{canvas}</div><div class="fg-panel">{"".join(panes)}</div></div></div>'
            f'<div class="fg-tab-ls">{"".join(labels)}</div></div>')


def _row(i, row):
    t1, t2 = row["title"]
    items = "".join(f'<li tabindex="0"{" class=on" if j == 0 else ""}><b>{_esc(a)}</b><p>{_esc(b)}</p></li>'
                    for j, (a, b) in enumerate(row["items"]))
    return (f'<section class="fg-row{" fg-row-r" if i % 2 else ""}"><div class="fg-row-t"><h3>{_esc(t1)}<br>{_esc(t2)}</h3>'
            f'<ul class="fg-list">{items}</ul></div>{VISUALS[row["visual"]]()}</section>')


def _h2(text, sub=""):
    return f'<div class="fg-h2"><h2>{_esc(text)}</h2>{f"<p>{_esc(sub)}</p>" if sub else ""}</div>'


def _prepare(items):
    cards = "".join(f'<div><i>{n}</i><b>{_esc(t)}</b><p>{_esc(d)}</p></div>' for n, (t, d) in enumerate(items, 1))
    return _h2("开始前准备", "第一次用之前，把这三样准备好") + f'<div class="fg-prep">{cards}</div>'


def _banner(slug, b):
    t1, t2 = b["title"]
    return (f'<section class="fg-band"><div class="fg-band-t"><h3>{_esc(t1)}<br>{_esc(t2)}</h3><p>{_esc(b["sub"])}</p></div>'
            f'<div class="fg-band-img"><div class="fg-shot fg-shot-{slug}-{b["shot"]}" role="img" aria-label="插件界面"></div></div></section>')


def _scenes(items):
    cards = "".join(f'<div class="fg-scene fg-scene-{i}"><div class="fg-scene-h"><b>{_esc(c)}</b><span>{_esc(e)}</span></div>'
                    f'<div class="fg-scene-art"><i></i><i></i><i></i></div></div>' for i, (c, e) in enumerate(items, 1))
    return _h2("覆盖这些设计场景") + f'<div class="fg-scenes">{cards}</div>'


def _stats(title, items):
    cells = "".join(f'<div><strong>{_esc(n)}<small>{_esc(u)}</small></strong><b>{_esc(t)}</b><p>{_esc(d)}</p></div>'
                    for n, u, t, d in items)
    return _h2(title) + f'<div class="fg-stats">{cells}</div>'


def _more(m):
    t1, t2 = m["title"]
    tiles = "".join(f'<div class="fg-tile fg-tile-{i}"><i>{_icon(ic)}</i><span>{_esc(n)}</span></div>'
                    for i, (ic, n) in enumerate(m["items"], 1))
    return (f'<section class="fg-more"><div class="fg-more-t"><h3>{_esc(t1)}<br>{_esc(t2)}</h3><p>{_esc(m["sub"])}</p></div>'
            f'<div class="fg-tiles">{tiles}</div></section>')


def _install(steps):
    cells = "".join(f'<div><i>{n}</i><b>{_esc(t)}</b><p>{_esc(d)}</p></div>' for n, (t, d) in enumerate(steps, 1))
    return '<div id="fg-install"></div>' + _h2("三分钟装好", "需要 Figma 桌面版（Windows / macOS），网页版不能导入本地插件") + f'<div class="fg-flow fg-flow-{len(steps)}">{cells}</div>'


def _other(slug, plugins):
    cards = []
    for s, o in plugins.items():
        if s == slug:
            continue
        pg = o["page"]
        cards.append(f'<a class="fg-other" href="/{o["url"]}" target="_self"><div class="fg-other-h"><div><b>{_esc(o["nav"])}</b>'
                     f'<p>{_esc(pg["short"])}</p></div><span>前往了解</span></div>'
                     f'<div class="fg-other-img"><div class="fg-shot fg-shot-{s}-{pg["tabs"][0][0]}" role="img" aria-label="{_esc(o["nav"])} 界面"></div></div></a>')
    return _h2("浣客的另一款插件" if len(cards) == 1 else "浣客的其他插件") + f'<div class="fg-others">{"".join(cards)}</div>'


def render(slug, plugins, info, zip_name, zip_data, install_steps):
    p = plugins[slug]
    page = p["page"]
    st.html(ASSETS / "figma.css")
    names = shot_names(slug, page) + [f"{s}-{o['page']['tabs'][0][0]}" for s, o in plugins.items() if s != slug]
    _shots(sorted(set(names)))
    size = f"{len(zip_data) / 1024:.0f}"
    ver = f"v{info['version']}" if info.get("version") else ""

    with st.container(key="fg-page"):
        with st.container(key="fg-hero"):
            st.html(f'<div class="fg-badge">{_icon("extension")}Figma 插件 · 浣客出品</div>')
            st.title(p["nav"], anchor=False)
            st.html(_hero_title(page["hero"]) + f'<p class="fg-sub">{_esc(page["sub"])}</p>')
            with st.container(horizontal=True, horizontal_alignment="center", key="fg-cta"):
                st.download_button("免费下载", zip_data, file_name=zip_name, mime="application/zip", type="primary",
                                   icon=":material/download:", key="fg-download", width="content")
                st.html(f'<a class="fg-btn2" href="#fg-install" target="_self">安装步骤 {_icon("arrow_downward")}</a>', width="content")
            st.html(f'<p class="fg-meta">{_esc(ver)}{" · " if ver else ""}{_esc(info["date"])} 更新 · ZIP {size} KB · '
                    f'支持 Figma 桌面版（Windows / macOS）{" · 需登录 rako.im 账号" if p.get("login") else ""}</p>')
        # 第二屏直接讲痛点（用户要求）：渐变横幅提到功能行前面，插件窗口演示放到功能行后面
        st.html(_banner(slug, page["banner"]))
        for i, row in enumerate(page["rows"]):
            st.html(_row(i, row))
        st.html(_h2("看看实际操作", "点下面的页签切换步骤") + _tabs(slug, page))
        if p.get("prepare"):
            st.html(_prepare(p["prepare"]))
        st.html(_scenes(page["scenes"]))
        stats = [(size if n == "{zip}" else n, u, t, d) for n, u, t, d in page["stats"]]
        st.html(_stats(page["stats_title"], stats))
        st.html(_more(page["more"]))
        st.html(_install(install_steps))
        st.html(_h2("常见问题"))
        with st.container(key="fg-faq"):
            for q, a in p["faq"]:
                with st.expander(q):
                    st.write(a)
        with st.container(key="fg-end"):
            st.html(f'<div class="fg-end-t">{_esc(page["cta"])}</div>')
            with st.container(horizontal=True, horizontal_alignment="center", key="fg-cta2"):
                st.download_button(f"免费下载 {p['nav']}", zip_data, file_name=zip_name, mime="application/zip", type="primary",
                                   icon=":material/download:", key="fg-download-2", width="content")
        st.html(_other(slug, plugins))
        src = (f'源码：<a href="https://github.com/{p["repo"]}" target="_blank" rel="noopener noreferrer">GitHub</a>'
               f'（当前版本对应提交 {_esc(info["commit"][:7])}）。' if p["public"] else "")
        st.html(f'<p class="fg-note">{src}插件在 Figma 里本地运行，设计稿不会上传到本站。</p>')

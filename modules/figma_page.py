"""Figma 插件介绍页的版式（/figma、/figma-product）：版式参考 pszhuli.com（用户要求），文案和代码都是自己写的。

从上到下：首屏（大标题里的关键词套 Figma 选框、下载 + 安装步骤两个按钮）→ 深色窗口里的插件真实界面截图，
下方页签切换（纯 CSS 单选框，不用脚本）→ 左右交替的功能行 → 准备工作 → 渐变横幅 → 适用场景 →
数字 → 更多能力图标墙 → 安装 → 常见问题 → 收尾下载 → 另一款插件。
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


def _ps_panel():
    rows = [("folder_open", "主图 · 夏季上新", 0, ""), ("folder_open", "价格区", 1, ""), ("title", "¥599", 2, "t"),
            ("title", "到手价", 2, "t"), ("folder", "卖点标签", 1, ""), ("title", "双面羊毛 轻暖防滑", 1, "t"),
            ("image", "商品图", 1, "img"), ("image", "背景", 1, "img")]
    items = "".join(f'<li class="fg-lv{d} {c}">{_icon(i)}<span>{_esc(n)}</span></li>' for i, n, d, c in rows)
    return (f'<div class="fg-ps"><div class="fg-ps-head"><b>图层</b><span>Photoshop</span></div>'
            f'<ul>{items}</ul><div class="fg-ps-foot">{_icon("title")} 文字图层可以直接改</div></div>')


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
    ps = [("folder_open", "主图 · 夏季上新", 0), ("folder_open", "价格区", 1), ("title", "¥599", 2), ("title", "到手价", 2),
          ("folder", "卖点标签", 1), ("image", "商品图", 1), ("image", "插画", 1)]
    return (f'<div class="fg-vis fg-vis-tree"><div class="fg-tree"><h5>Figma 图层</h5>{_tree(figma)}</div>'
            f'<div class="fg-arrow">{_icon("arrow_forward")}</div>'
            f'<div class="fg-tree fg-tree-ps"><h5>Photoshop 图层</h5>{_tree(ps)}</div></div>')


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


VISUALS = {"text": _vis_text, "tree": _vis_tree, "files": _vis_files, "sheet": _vis_sheet, "wall": _vis_wall, "variant": _vis_variant}
CANVAS = {"artboards": _canvas_artboards, "cards": _canvas_cards}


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
    return '<div id="fg-install"></div>' + _h2("三分钟装好", "需要 Figma 桌面版（Windows / macOS），网页版不能导入本地插件") + f'<div class="fg-flow">{cells}</div>'


def _other(slug, plugins):
    cards = []
    for s, o in plugins.items():
        if s == slug:
            continue
        pg = o["page"]
        cards.append(f'<a class="fg-other" href="/{o["url"]}" target="_self"><div class="fg-other-h"><div><b>{_esc(o["nav"])}</b>'
                     f'<p>{_esc(pg["short"])}</p></div><span>前往了解</span></div>'
                     f'<div class="fg-other-img"><div class="fg-shot fg-shot-{s}-{pg["tabs"][0][0]}" role="img" aria-label="{_esc(o["nav"])} 界面"></div></div></a>')
    return _h2("浣客的另一款插件") + f'<div class="fg-others">{"".join(cards)}</div>'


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
                    f'支持 Figma 桌面版（Windows / macOS）</p>')
        st.html(_tabs(slug, page))
        for i, row in enumerate(page["rows"]):
            st.html(_row(i, row))
        if p.get("prepare"):
            st.html(_prepare(p["prepare"]))
        st.html(_banner(slug, page["banner"]))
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

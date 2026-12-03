"""Figma 插件页：导航「Figma 插件」下拉菜单里的两个插件，各一页介绍和下载，不需要登录。

- /figma          浣客·图层搬家（原 Figma2PSD-Pro，Figma 画板导出分层 PSD），GitHub 公开仓库 tlhweb02-byte/FigmaPSD
- /figma-product  浣客·妙笔排图（原 商品图片生成器，Google 表格填商品卡），GitHub 私有仓库 tlhweb02-byte/ProductImageGenerator-order-fixed

插件文件放在 figma_plugins/<插件>/，是各仓库里构建好的产物，用 tools/sync_figma_plugins.py 更新；
版本和来源提交记在 SOURCE.json。下载时在内存里打成 ZIP（解压后是一个文件夹，Figma 桌面版导入其中的 manifest.json）。
浣客·妙笔排图的 ui.html 原本预填了 Google 表格 ID 和 API Key，入库和打包前都用 scrub() 清空（本仓库是公开的）。
"""
import html
import io
import json
import re
import zipfile
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
PLUGINS_DIR = ROOT / "figma_plugins"

# name 是插件 manifest.json 里的名字（Figma 菜单里显示的名字、压缩包文件夹名），插件改名后要同步，test_figma 会检查
PLUGINS = {
    "figma2psd": {
        "url": "figma",
        "nav": "浣客·图层搬家",
        "name": "浣客·图层搬家",
        "repo": "tlhweb02-byte/FigmaPSD",
        "public": True,
        "version_in": "ui.html",
        "lead": "<b>浣客·图层搬家</b>（原名 Figma2PSD-Pro）：把 Figma 画板导出成分层 PSD，文字保持可编辑，设计稿交给只用 Photoshop 的同事也不用重做。",
        "needs": "需要 Figma 桌面版",
        # (figma_plugins/<插件>/ 里的文件名, 压缩包里的路径)；repo_files 是插件仓库里对应的路径，顺序一致
        "files": [("manifest.json", "manifest.json"), ("code.js", "code.js"), ("ui.html", "ui.html"),
                  ("update-text-layers.jsx", "photoshop-scripts/update-text-layers.jsx")],
        "repo_files": ["manifest.json", "code.js", "ui.html", "photoshop-scripts/update-text-layers.jsx"],
        "features": [
            ("文字可以直接改", "Figma 文字导出为 Photoshop 原生文字图层，双击就能改字；字体、字号、行距、字距和一段里的多种样式都保留。"),
            ("位置对得上", "文字基线在 Figma 里实测后写入，Photoshop 更新文字图层后与设计稿位置一致。"),
            ("图层结构完整", "画板、组、组件实例、插槽展开为 PS 图层组；容器底色、裁剪内容、蒙版、细分割线都会带上。"),
            ("一次导出多个画板", "同时选中多个画板，每个画板各导出一个 PSD；可打包成一个 ZIP 下载，中途可以取消。"),
            ("按需合并成一张图", "组或画板的名字以「-合并」结尾，导出时整组拍平成一张位图，图层名自动去掉后缀。"),
            ("倍率导出不变形", "支持 1x / 2x / 3x；PSD 里的字号与 Figma 的 px 数值一致；倍率、图层结构等设置下次打开自动沿用。"),
        ],
        "prepare": [],
        "use": "选中要导出的画板，菜单 → Plugins → Development → 浣客·图层搬家，选好倍率和图层结构，点「导出画板」（Ctrl / ⌘ + Enter）。",
        "faq": [
            ("Photoshop 打开时提示「更新文字图层」？",
             "这是正常的，点「更新」即可。插件写不出 Photoshop 自己的排版缓存，所以每个导出文件都会提示一次；更新后位置按 Figma 计算的结果重排。"
             "文件多的话，在 Photoshop 里用「文件 → 脚本 → 浏览…」运行压缩包里的 photoshop-scripts/update-text-layers.jsx，"
             "选中存放 PSD 的文件夹，会把更新好的文件存到其中的「已更新」子文件夹，原文件不变。"),
            ("提示缺少字体，或文字更新后位置偏了？",
             "多半是打开 PSD 的电脑没有装这款字体，Photoshop 用了替代字体排版。Figma 里用的云字体要先下载安装到本机。"),
            ("面板一直空白，或导出时报错？",
             "插件生成 PSD 时要从 cdn.jsdelivr.net 加载组件，这个地址打不开就会失败。换个网络或打开代理后重新运行插件。"),
            ("选了多个画板，只下载到一个文件？",
             "浏览器或 Figma 拦截了连续下载。打开面板里的「打包为 ZIP」开关再导出。"),
            ("某一层被导成了图片，没有拆开？",
             "组件实例插槽里再嵌套的图层，Figma 插件接口有时读不对，插件会把那一层容器整体导成一张图，保证内容不丢。"
             "导出后点「下载诊断日志」可以看到插件实际读到的图层。"),
        ],
        "readme_extra": "Photoshop 打开时提示「更新文字图层」是正常的，点「更新」即可；批量更新可运行 photoshop-scripts/update-text-layers.jsx。",
    },
    "product-image": {
        "url": "figma-product",
        "nav": "浣客·妙笔排图",
        "name": "浣客·妙笔排图",
        "repo": "tlhweb02-byte/ProductImageGenerator-order-fixed",
        "public": False,
        "version_in": "dist/ui.html",
        "lead": "<b>浣客·妙笔排图</b>（原名商品图片生成器）：从 Google 表格读取商品信息，一键填进 Figma 商品卡——切换变体、改名称价格卖点、换商品图，整面排墙按表格顺序批量完成。",
        "needs": "需要 Figma 桌面版和 Google 表格",
        "files": [("manifest.json", "manifest.json"), ("code.js", "dist/code.js"), ("ui.html", "dist/ui.html"),
                  ("CHANGELOG.md", "更新日志.md")],
        "repo_files": ["manifest.json", "dist/code.js", "dist/ui.html", "CHANGELOG.md"],
        "scrub": ["ui.html"],
        "features": [
            ("表格直接取数", "填入 Google 表格 ID 和 API Key，读取 Products（没有就读 Sheet1）工作表，按表头名认列，列的顺序可以随意。"),
            ("自动切换变体", "按「组件示例」列，把商品卡切换成组件集里对应的变体。"),
            ("文案自动填写", "名字为 #中文名称、#到手价、#原价、#卖点、#立省价 的文字图层自动替换；立省价按原价减到手价算，可选加 ￥ 符号。"),
            ("商品图自动替换", "按「商品图」列的图片地址下载，填进名为 #商品图 的图层，透明底保留，最长边压到 1000px。"),
            ("整面排墙批量填", "选中「跑价格」组，里面所有「新的商品卡」按自动布局顺序（自由布局按上到下、左到右）逐个填入表格各行；只改价格时用「只跑价格/文案」，保留现有产品图。"),
            ("单个商品修改", "列表里搜索、点选一个商品（支持 ↑ ↓ 键切换），点「应用到选中元素」，只改选中的那张商品卡。"),
        ],
        "prepare": [
            ("Google 表格", "工作表命名为 Products（或保留 Sheet1），第一行是表头：style（或 SKU）、名称、中文名称、组件示例、到手价、原价、商品图、卖点。"
                           "表格要设为「知道链接的任何人可查看」，否则读取会报 403。"),
            ("API Key", "在 Google Cloud 控制台开启 Google Sheets API，创建一个 API Key，建议限制为只能调用 Sheets API。"),
            ("Figma 商品卡", "商品卡做成名为「新的商品卡」的组件（或组件集，变体名与「组件示例」列对应）；要替换的文字和图片图层按上面的 # 名称命名。"),
        ],
        "use": "选中商品卡或整个「跑价格」组，菜单 → Plugins → Development → 浣客·妙笔排图，在表格设置里填表格 ID 和 API Key，点「获取数据」，再点「批量处理（全部）」或「只跑价格/文案」。",
        "faq": [
            ("点「获取数据」报错？",
             "403 一般是表格没有设为「知道链接的任何人可查看」，或这个 API Key 没开 Google Sheets API；"
             "找不到数据时检查工作表名是不是 Products 或 Sheet1。Google 接口在国内需要代理。"),
            ("文字没有换掉？",
             "检查文字图层名是否带 #中文名称、#到手价 等关键字；用到的字体要在本机能加载，Figma 提示缺字体时插件改不了那段文字。"),
            ("商品图没有换上？",
             "图层要命名为 #商品图；图片地址要能直接在浏览器打开，并且允许跨域读取（部分图床、网盘链接不行）。"),
            ("商品卡数量和表格行数不一样？",
             "插件会提示，并按两者中较少的数量依次填充，多出来的不动。"),
            ("每次都要重新填 API Key？",
             "网站提供的版本不带任何预填的表格 ID 和 API Key，每次打开插件填一次自己的即可。"),
        ],
        "readme_extra": "使用前请准备好 Google 表格（设为知道链接的任何人可查看）和开通了 Google Sheets API 的 API Key，详见网页说明。",
    },
}


def scrub(data: bytes) -> bytes:
    """清空界面里预填的表格 ID 和 API Key（输入框 value 置空），再兜底去掉任何 Google API Key。"""
    data = re.sub(rb'(<input\b[^>]*\bid="(?:spreadsheet-id|api-key)"[^>]*?\bvalue=")[^"]*(")', rb"\1\2", data)
    return re.sub(rb"AIza[0-9A-Za-z_-]{30,}", b"", data)


def _esc(text):
    return html.escape(text)


def plugin_info(slug):
    """读取 SOURCE.json：版本、来源提交、日期。"""
    return json.loads((PLUGINS_DIR / slug / "SOURCE.json").read_text(encoding="utf-8"))


def _install(p):
    return [
        ("下载解压", "点上方按钮下载 ZIP，解压到一个固定的位置。导入后不要移动或删除这个文件夹，否则 Figma 找不到插件。"),
        ("导入插件", "打开 Figma 桌面版，任意设计文件里点左上角菜单 → Plugins → Development → Import plugin from manifest…"),
        ("选择清单", f"选中解压出来的「{p['name']}」文件夹里的 manifest.json，导入完成。"),
        ("开始使用", p["use"]),
    ]


def _readme(slug):
    p, info = PLUGINS[slug], plugin_info(slug)
    ver = f" v{info['version']}" if info.get("version") else ""
    # 第 1 步在网页上是「点按钮下载」，压缩包里换成放好文件夹
    steps = [("放好文件夹", "把本文件夹放到一个固定的位置。导入后不要移动或删除，否则 Figma 找不到插件。"), *_install(p)[1:]]
    lines = "\n".join(f"{n}. {t}：{d}" for n, (t, d) in enumerate(steps, 1))
    alias = f"（{p['nav']}）" if p["nav"] != p["name"] else ""
    return (f"{p['name']}{ver}{alias}\n\n安装（需要 Figma 桌面版）\n{lines}\n\n{p['readme_extra']}\n\n"
            f"更多说明：https://rako.im/{p['url']}\n")


@st.cache_data(show_spinner=False)
def build_zip(slug, _stamp=None):
    """把插件打成 ZIP，返回 (文件名, 字节)。_stamp 是文件修改时间，文件变了缓存随之失效。"""
    p, info = PLUGINS[slug], plugin_info(slug)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for src, arc in p["files"]:
            data = (PLUGINS_DIR / slug / src).read_bytes()
            if src in p.get("scrub", ()):
                data = scrub(data)  # 入库前已清空，这里再保险一次
            z.writestr(f"{p['name']}/{arc}", data)
        z.writestr(f"{p['name']}/安装说明.txt", _readme(slug))
    tag = f"v{info['version']}" if info.get("version") else info["date"].replace("-", "")
    return f"{p['name']}-{tag}.zip", buf.getvalue()


def _stamp(slug):
    files = ["SOURCE.json", *(s for s, _ in PLUGINS[slug]["files"])]
    return tuple((PLUGINS_DIR / slug / f).stat().st_mtime_ns for f in files)


def _section(num, title):
    st.html(f'<div class="fg-step"><span class="fg-num">{num:02d}</span><span>{_esc(title)}</span></div>')


def render(slug):
    p, info = PLUGINS[slug], plugin_info(slug)
    st.html(ASSETS / "figma.css")
    name, data = build_zip(slug, _stamp(slug))

    with st.container(key="fg-hero"):
        st.html('<div class="fg-eyebrow">Figma 插件</div>')
        st.title(p["nav"], anchor=False)
        st.html(f'<p class="fg-lead">{p["lead"]}</p>')
        st.download_button(f"下载 {p['nav']}", data, file_name=name, mime="application/zip",
                           type="primary", icon=":material/download:", key="fg-download")
        ver = f"v{_esc(info['version'])} · " if info.get("version") else ""
        st.html(f'<p class="fg-meta">{ver}更新于 {_esc(info["date"])} · ZIP {len(data) / 1024:.0f} KB · 免费 · {_esc(p["needs"])}</p>')

    n = 1
    _section(n, "能做什么")
    st.html('<div class="fg-grid">' + "".join(
        f"<div><b>{_esc(t)}</b><p>{_esc(d)}</p></div>" for t, d in p["features"]) + "</div>")
    if p["prepare"]:
        n += 1
        _section(n, "准备工作")
        st.html('<div class="fg-prep">' + "".join(
            f"<div><b>{_esc(t)}</b><p>{_esc(d)}</p></div>" for t, d in p["prepare"]) + "</div>")
    n += 1
    _section(n, "安装")
    st.html('<div class="fg-flow">' + "".join(
        f"<div><i>{i}</i><b>{_esc(t)}</b><p>{_esc(d)}</p></div>" for i, (t, d) in enumerate(_install(p), 1)) + "</div>")
    n += 1
    _section(n, "常见问题")
    with st.container(key="fg-faq"):
        for q, a in p["faq"]:
            with st.expander(q):
                st.write(a)

    src = (f'源码：<a href="https://github.com/{p["repo"]}" target="_blank" rel="noopener noreferrer">GitHub</a>'
           f'（当前版本对应提交 {_esc(info["commit"][:7])}）。' if p["public"] else "")
    others = " · ".join(f'<a href="/{o["url"]}" target="_self">{_esc(o["nav"])}</a>' for s, o in PLUGINS.items() if s != slug)
    st.html(f'<p class="fg-note">{src}插件在 Figma 里本地运行，设计稿不会上传到本站。另一个插件：{others}</p>')


def render_psd():
    render("figma2psd")


def render_product():
    render("product-image")


render_ui = render_psd  # 兼容旧引用

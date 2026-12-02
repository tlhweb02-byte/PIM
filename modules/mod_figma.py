"""Figma 插件页（/figma）：Figma2PSD-Pro 的介绍和下载，不需要登录。

插件文件在 figma_plugin/，是 GitHub tlhweb02-byte/FigmaPSD 仓库里构建好的产物，
用 tools/sync_figma_plugin.sh 更新；版本和来源提交记在 figma_plugin/SOURCE.json。
下载时在内存里打成 ZIP（解压后是一个文件夹，Figma 桌面版导入其中的 manifest.json）。
"""
import html
import io
import json
import zipfile
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
PLUGIN_DIR = ROOT / "figma_plugin"

NAME = "Figma2PSD-Pro"
SOURCE_URL = "https://github.com/tlhweb02-byte/FigmaPSD"
# 打进 ZIP 的文件：(figma_plugin/ 里的文件名, 压缩包里的路径，统一放在 NAME 文件夹下)
FILES = [
    ("manifest.json", "manifest.json"),
    ("code.js", "code.js"),
    ("ui.html", "ui.html"),
    ("update-text-layers.jsx", "photoshop-scripts/update-text-layers.jsx"),
]

FEATURES = [
    ("文字可以直接改", "Figma 文字导出为 Photoshop 原生文字图层，双击就能改字；字体、字号、行距、字距和一段里的多种样式都保留。"),
    ("位置对得上", "文字基线在 Figma 里实测后写入，Photoshop 更新文字图层后与设计稿位置一致。"),
    ("图层结构完整", "画板、组、组件实例、插槽展开为 PS 图层组；容器底色、裁剪内容、蒙版、细分割线都会带上。"),
    ("一次导出多个画板", "同时选中多个画板，每个画板各导出一个 PSD；浏览器拦截多文件下载时可打包成一个 ZIP。"),
    ("按需合并成一张图", "组或画板的名字以「-合并」结尾，导出时整组拍平成一张位图，图层名自动去掉后缀。"),
    ("倍率导出不变形", "支持 1x / 2x / 3x；PSD 里的字号与 Figma 的 px 数值一致，文字和画板同比例放大。"),
]

INSTALL = [
    ("下载解压", "点上方按钮下载 ZIP，解压到一个固定的位置。导入后不要移动或删除这个文件夹，否则 Figma 找不到插件。"),
    ("导入插件", "打开 Figma 桌面版，任意设计文件里点左上角菜单 → Plugins → Development → Import plugin from manifest…"),
    ("选择清单", f"选中解压出来的「{NAME}」文件夹里的 manifest.json，导入完成。"),
    ("开始使用", f"选中要导出的画板，菜单 → Plugins → Development → {NAME}，在面板里勾选画板、选倍率，点导出。"),
]

FAQ = [
    ("Photoshop 打开时提示「更新文字图层」？",
     "这是正常的，点「更新」即可。插件写不出 Photoshop 自己的排版缓存，所以每个导出文件都会提示一次；更新后位置按 Figma 计算的结果重排。"
     "文件多的话，在 Photoshop 里用「文件 → 脚本 → 浏览…」运行压缩包里的 photoshop-scripts/update-text-layers.jsx，"
     "选中存放 PSD 的文件夹，会把更新好的文件存到其中的「已更新」子文件夹，原文件不变。"),
    ("提示缺少字体，或文字更新后位置偏了？",
     "多半是打开 PSD 的电脑没有装这款字体，Photoshop 用了替代字体排版。Figma 里用的云字体要先下载安装到本机。"),
    ("面板一直空白，或导出时报错？",
     "插件生成 PSD 时要从 cdn.jsdelivr.net 加载组件，这个地址打不开就会失败。换个网络或打开代理后重新运行插件。"),
    ("选了多个画板，只下载到一个文件？",
     "浏览器或 Figma 拦截了连续下载。勾选面板里的「打包成一个 ZIP 下载」再导出。"),
    ("某一层被导成了图片，没有拆开？",
     "组件实例插槽里再嵌套的图层，Figma 插件接口有时读不对，插件会把那一层容器整体导成一张图，保证内容不丢。"
     "导出后点「下载诊断日志」可以看到插件实际读到的图层。"),
    ("可以在 Figma 网页版用吗？",
     "不行。没有上架插件市场的插件只能在 Figma 桌面版里导入；导入一次后，在同一台电脑上一直可以用。"),
]


def _esc(text):
    return html.escape(text)


def plugin_info():
    """读取 SOURCE.json：版本、来源提交、日期。"""
    return json.loads((PLUGIN_DIR / "SOURCE.json").read_text(encoding="utf-8"))


def _readme(info):
    # 第 1 步在网页上是「点按钮下载」，压缩包里换成放好文件夹
    first = ("放好文件夹", "把本文件夹放到一个固定的位置。导入后不要移动或删除，否则 Figma 找不到插件。")
    steps = "\n".join(f"{n}. {t}：{d}" for n, (t, d) in enumerate([first, *INSTALL[1:]], 1))
    return (f"{NAME} v{info['version']} —— 把 Figma 画板导出为分层 PSD（文字可编辑）\n\n"
            f"安装（需要 Figma 桌面版）\n{steps}\n\n"
            "Photoshop 打开时提示「更新文字图层」是正常的，点「更新」即可；"
            "批量更新可运行 photoshop-scripts/update-text-layers.jsx。\n\n"
            f"更多说明：https://rako.im/figma\n")


@st.cache_data(show_spinner=False)
def build_zip(_stamp=None):
    """把插件打成 ZIP，返回 (文件名, 字节)。_stamp 是文件修改时间，文件变了缓存随之失效。"""
    info = plugin_info()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for src, arc in FILES:
            z.write(PLUGIN_DIR / src, f"{NAME}/{arc}")
        z.writestr(f"{NAME}/安装说明.txt", _readme(info))
    return f"{NAME}-v{info['version']}.zip", buf.getvalue()


def _stamp():
    return tuple((PLUGIN_DIR / f).stat().st_mtime_ns for f in ["SOURCE.json", *(s for s, _ in FILES)])


def _section(num, title):
    st.html(f'<div class="fg-step"><span class="fg-num">{num}</span><span>{_esc(title)}</span></div>')


def render_ui():
    st.html(ASSETS / "figma.css")
    info = plugin_info()
    name, data = build_zip(_stamp())

    with st.container(key="fg-hero"):
        st.html('<div class="fg-eyebrow">Figma Plugin</div>')
        st.title("Figma 插件", anchor=False)
        st.html(f'<p class="fg-lead"><b>{NAME}</b>：把 Figma 画板导出成分层 PSD，文字保持可编辑，'
                '设计稿交给只用 Photoshop 的同事也不用重做。</p>')
        st.download_button(f"下载 {NAME}", data, file_name=name, mime="application/zip",
                           type="primary", icon=":material/download:", key="fg-download")
        st.html(f'<p class="fg-meta">v{_esc(info["version"])} · 更新于 {_esc(info["date"])} · '
                f'ZIP {len(data) / 1024:.0f} KB · 免费 · 需要 Figma 桌面版</p>')

    _section("01", "能做什么")
    st.html('<div class="fg-grid">' + "".join(
        f"<div><b>{_esc(t)}</b><p>{_esc(d)}</p></div>" for t, d in FEATURES) + "</div>")

    _section("02", "安装")
    st.html('<div class="fg-flow">' + "".join(
        f"<div><i>{n}</i><b>{_esc(t)}</b><p>{_esc(d)}</p></div>" for n, (t, d) in enumerate(INSTALL, 1)) + "</div>")

    _section("03", "常见问题")
    with st.container(key="fg-faq"):
        for q, a in FAQ:
            with st.expander(q):
                st.write(a)

    st.html(f'<p class="fg-note">源码：<a href="{SOURCE_URL}" target="_blank" rel="noopener noreferrer">GitHub</a>'
            f'（当前版本对应提交 {_esc(info["commit"][:7])}）。插件在 Figma 里本地运行，设计稿不会上传到本站。</p>')

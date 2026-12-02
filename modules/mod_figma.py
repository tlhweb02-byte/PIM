"""Figma 插件下载页（/figma）：Figma2PSD-Pro（Figma 画板导出为可编辑的 PSD），不需要登录。

插件文件在 assets/figma_plugin/（manifest.json、code.js、ui.html），来自 GitHub 仓库
tlhweb02-byte/FigmaPSD 根目录的构建产物；更新插件时把这三个文件整体替换掉即可，
版本号从 ui.html 标题里的 vX.Y.Z 读取，压缩包在下载时现打。
"""
import io
import re
import zipfile
from pathlib import Path

import streamlit as st

ASSETS = Path(__file__).resolve().parent.parent / "assets"
PLUGIN_DIR = ASSETS / "figma_plugin"
PLUGIN_FILES = ("manifest.json", "code.js", "ui.html")
PLUGIN_NAME = "Figma2PSD-Pro"

FEATURES = [
    ("文字可编辑", "文字图层导出为 Photoshop 原生文字图层，双击就能改，字体、字号、行距、字距、多段样式都保留。"),
    ("图层结构不丢", "画板、分组、组件展开为 PS 图层组；裁剪内容、蒙版转成图层蒙版，背景和描边单独成层。"),
    ("位置对得上", "图片、阴影、细线、段落文字按 Figma 的实际渲染范围定位，在 PS 里打开与设计稿一致。"),
    ("出问题可追查", "个别图层出错会跳过继续导出，并可下载诊断日志。"),
]

STEPS = [
    "下载压缩包并解压，得到一个文件夹（里面有 manifest.json、code.js、ui.html 三个文件，不要分开放）。",
    "打开 Figma **桌面版**（网页版不能导入本地插件），进入任意设计文件。",
    "菜单 Plugins → Development → Import plugin from manifest…，选择文件夹里的 manifest.json。",
    "选中要导出的画板，菜单 Plugins → Development → Figma2PSD-Pro 运行，点导出即可下载 PSD。",
]

NOTES = [
    "插件运行时要从 jsDelivr / unpkg 加载生成 PSD 的开源库 ag-psd，网络不通时导出会失败。",
    "用到的字体请先在电脑上安装，否则 Photoshop 打开后文字会提示缺字体。",
    "所有处理都在你自己的电脑上完成，设计稿不会上传到本站。",
]


def plugin_version():
    m = re.search(r"v(\d+\.\d+\.\d+)", (PLUGIN_DIR / "ui.html").read_text(encoding="utf-8"))
    return m.group(1) if m else ""


@st.cache_data(show_spinner=False)
def _zip(stamp):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name in PLUGIN_FILES:
            zf.write(PLUGIN_DIR / name, f"{PLUGIN_NAME}/{name}")
    return buf.getvalue()


def plugin_zip():
    """三个插件文件打成一个压缩包（解压后是 Figma2PSD-Pro/ 文件夹）；文件变了缓存自动失效。"""
    stamp = tuple((PLUGIN_DIR / n).stat().st_mtime_ns for n in PLUGIN_FILES)
    return _zip(stamp)


def render_ui():
    st.html(ASSETS / "figma.css")
    st.title("Figma 插件", anchor=False)
    version = plugin_version()
    st.html(
        '<div class="figma-hero">'
        f'<strong>{PLUGIN_NAME}</strong>'
        f'<span class="figma-ver">v{version}</span>'
        '<p>把 Figma 画板一键导出为分层、文字可编辑的 Photoshop PSD 文件。</p>'
        '</div>'
    )
    data = plugin_zip()
    st.download_button(
        f"下载插件（{len(data) / 1024:.0f} KB）",
        data,
        file_name=f"{PLUGIN_NAME}-v{version}.zip",
        mime="application/zip",
        icon=":material/download:",
        type="primary",
    )

    st.subheader("功能", anchor=False)
    st.html('<div class="figma-grid">' + "".join(
        f'<div class="figma-card"><b>{t}</b><p>{d}</p></div>' for t, d in FEATURES) + "</div>")

    st.subheader("安装与使用", anchor=False)
    st.markdown("\n".join(f"{i}. {s}" for i, s in enumerate(STEPS, 1)))

    st.subheader("注意事项", anchor=False)
    st.markdown("\n".join(f"- {s}" for s in NOTES))

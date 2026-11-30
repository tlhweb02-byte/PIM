"""Figma 插件下载页（/figma）：插件还没发布，先占位，不需要登录。"""
from pathlib import Path

import streamlit as st

ASSETS = Path(__file__).resolve().parent.parent / "assets"


def render_ui():
    st.html(ASSETS / "figma.css")
    st.title("Figma 插件", anchor=False)
    st.html('<div class="figma-soon"><strong>敬请期待</strong><p>插件正在准备中，完成后可在这里下载。</p></div>')

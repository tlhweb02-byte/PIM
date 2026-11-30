"""Claude 检测页（/Claude）：检测访问 Claude 时的出口 IP、分流、泄露、连通性和设备环境。

全部在访客浏览器内完成（assets/claude.js），不经过本站服务器，不需要登录。
功能参考 aiip.si/claude，代码、文案和样式都是自己写的；不要照搬它的原文，也不要调用它的接口。
"""
from pathlib import Path

import streamlit as st

ASSETS = Path(__file__).resolve().parent.parent / "assets"

NOTICE = ("检测时，你的浏览器会直接请求 Claude、Anthropic、Cloudflare、ipip.net、ipquery.io、ipwho.is、ipleak.net 的公开接口"
          "和 Cloudflare、Google 的 STUN 服务，这些服务会看到你的 IP；本站不收集结果，出口记录只存在你的浏览器里。"
          "结果仅供参考。本站是独立的技术服务，与 Anthropic 没有隶属或合作关系。")


def render_ui():
    st.html(ASSETS / "claude.css")
    with st.container(key="cl-hero"):
        st.html('<div class="cl-eyebrow">Network Check</div>')
        st.title("Claude 检测", anchor=False)
        st.write("看看你访问 Claude 时用的是哪个出口：IP 质量、分流、泄露、连通性和设备环境，一次查完。")
    js = (ASSETS / "claude.js").read_text(encoding="utf-8")
    st.html(f'<div id="cl-root"></div><script>{js}</script>', unsafe_allow_javascript=True)
    st.html(f'<p class="cl-note">{NOTICE}</p>')

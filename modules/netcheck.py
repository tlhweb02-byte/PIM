"""检测类页面（/Claude、/gpt、/split）的公共部分。

全部在访客浏览器内完成（assets/netcheck.js、assets/split.js，公共函数在 assets/netlib.js），不经过本站服务器，不需要登录。
功能参考 aiip.si 的同类页面，代码、文案和样式都是自己写的；不要照搬它的原文，也不要调用它的接口。
"""
import html
import json
from pathlib import Path

import streamlit as st

ASSETS = Path(__file__).resolve().parent.parent / "assets"

# 网站 Logo 和国旗放在 static/（Streamlit 静态文件，网址 /app/static/...），都在本站，不让访客的浏览器去别处取图
LOGOS = sorted(p.stem for p in (ASSETS.parent / "static" / "logos").glob("*.png"))

PRIVACY = "这些服务会看到你的 IP；本站不收集结果。结果仅供参考。"


def render(title, intro, script, config, notice):
    """config 传给页面脚本（CFG）；root 是挂载点 id，每页不同，避免切换页面时互相干扰。"""
    st.html(ASSETS / "netcheck.css")
    with st.container(key="cl-hero"):
        st.html('<div class="cl-eyebrow">Network Check</div>')
        st.title(title, anchor=False)
        st.write(intro)
    js = "\n".join((ASSETS / name).read_text(encoding="utf-8") for name in ("netlib.js", script))
    st.html(f'<div id="{config["root"]}" class="cl-root"></div>'
            f"<script>(() => {{\nconst CFG = {json.dumps({**config, "logos": LOGOS}, ensure_ascii=False)};\n{js}\n}})();</script>",
            unsafe_allow_javascript=True)
    st.html(f'<p class="cl-note">{html.escape(notice)}</p>')


def render_app(name, key, path, hosts, status, vendor, extra=""):
    """Claude / ChatGPT 检测页；hosts 第一个用来取出口 IP。"""
    render(f"{name} 检测", f"看看你访问 {name} 时用的是哪个出口：IP 质量、分流、泄露、连通性和设备环境，一次查完。", "netcheck.js",
           {"root": f"cl-root-{key}", "name": name, "key": key, "path": path, "hosts": hosts, "status": status},
           f"{extra}检测时，你的浏览器会直接请求 {name}、{vendor}、Cloudflare、ipip.net、ipquery.io、ipwho.is、ipleak.net 的公开接口"
           f"和 Cloudflare、Google 的 STUN 服务，{PRIVACY}出口记录只存在你的浏览器里。"
           f"本站是独立的技术服务，与 {vendor} 没有隶属或合作关系。")

"""全站页脚（用户要求，样式参考 pszhuli.com 的页脚，代码自己写）：黑底，左边几列站内链接，右边 Logo 和版权。

app.py 在 st.navigation(...).run() 之后调用 render()，所以每个页面底部都有（页面中途 st.stop() 的不会显示）。
链接只放公开页面和登录后才能用的工具页（点进去会提示登录）；电脑开关、VPN 订阅不放。
页面网址改了要同步这里的 COLUMNS，test_footer 会核对这些网址在 app.py 里都有。样式在 assets/footer.css。
"""
import base64
import html
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path

import streamlit as st

from modules import mod_ai, mod_claude_accounts, mod_figma, mod_kuaixiatu

ASSETS = Path(__file__).resolve().parent.parent / "assets"
PHONE = mod_ai.PHONE  # 电话、微信同号，与 /ai 页一致

# (栏目, [(文字, 网址)])；网址以 http 开头的新标签页打开
COLUMNS = [
    ("设计工具", [("浣客生图", "/dam"), ("智能扩图", "/expand"), ("图片压缩", "/compress"), ("表格转化", "/excel")]),
    ("Figma 插件", [(p["nav"], "/" + p["url"]) for p in mod_figma.PLUGINS.values()]
     + [(mod_kuaixiatu.NAME, "/" + mod_kuaixiatu.URL), (mod_claude_accounts.NAME, "/" + mod_claude_accounts.URL)]),  # 桌面软件和 Orca 插件，不是 Figma 插件，也放在这一栏（用户要求）
    # 检测类页面收在「AI 服务」下面（原来单独一栏「环境检测」，用户要求去掉）
    ("AI 服务", [("AI 服务", "/ai"), ("Claude 检测", "/Claude"), ("ChatGPT 检测", "/gpt"), ("分流测试", "/split")]),
    ("关于我们", [("作品集", "https://rako.im/cv")]),
    ("联系我们", [(f"电话 / 微信 {PHONE[:3]} {PHONE[3:7]} {PHONE[7:]}", f"tel:{PHONE}")]),
]


@lru_cache(maxsize=1)
def _logo():
    return "data:image/svg+xml;base64," + base64.b64encode((ASSETS / "logo-wide.svg").read_bytes()).decode()


def _link(text, url):
    target = 'target="_blank" rel="noopener noreferrer"' if url.startswith("http") else 'target="_self"'
    return f'<a href="{html.escape(url)}" {target}>{html.escape(text)}</a>'


def footer_html():
    year = datetime.now(timezone(timedelta(hours=8))).year
    cols = "".join(
        f'<div class="sf-col"><h4>{html.escape(t)}</h4><ul>' + "".join(f"<li>{_link(a, u)}</li>" for a, u in links) + "</ul></div>"
        for t, links in COLUMNS)
    return (f'<footer class="sf"><div class="sf-in"><nav class="sf-cols" aria-label="网站导航">{cols}</nav>'
            f'<div class="sf-brand"><img src="{_logo()}" alt="rako.im" width="140" height="32">'
            f'<p>Rako 工作台 · 设计与 AI 工具</p><p>© {year} rako.im 版权所有</p></div></div></footer>')


def style():
    """页脚样式。app.py 在导航之前调用一次：样式元素排在页面最前面，切换页面时不会被新页面的内容顶掉。
    若跟页脚一起放在页面末尾，切页时 Streamlit 会先清掉旧页面内容，剩下的旧页脚没了样式，在页顶闪一下（用户反馈像截图）。"""
    st.html(ASSETS / "footer.css")


def render(with_style=False):
    if with_style:  # 单独渲染页脚（测试）时连样式一起出
        style()
    st.html(footer_html())

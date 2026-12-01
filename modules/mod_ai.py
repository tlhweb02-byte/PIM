"""AI 服务页（/ai）：Claude / ChatGPT 远程配置服务的套餐、流程、退款约定和联系方式。

纯展示页，不需要登录；价格、电话只在这个文件里改。
"""
import html
from pathlib import Path

import streamlit as st

from modules.mod_vpn import copy_box_html

ASSETS = Path(__file__).resolve().parent.parent / "assets"

PHONE = "17673859827"  # 电话与微信同号
# 大号显示按 3-4-4 分段方便记忆；间距由 ai.css 控制，选中复制、复制框、拨号仍是连续号码
PHONE_HTML = "".join(f"<span>{s}</span>" for s in (PHONE[:3], PHONE[3:7], PHONE[7:]))

# (名称, 价格, 一句话说明, 包含内容, 是否推荐)
PLANS = [
    ("体检诊断", "49", "你来动手，我们帮你找问题", [
        "把报错截图和现象发过来",
        "整理问题清单，逐条给出改法",
        "图文答复，24 小时内回复，不远程",
    ], False),
    ("标准部署", "199", "远程配好 1 台电脑", [
        "Claude、ChatGPT 的代理分流规则",
        "IPv6、DNS、WebRTC 检查与处理",
        "时区、语言等系统设置",
        "Claude Code 代理与常用配置",
        "配完当场一起试用验收",
    ], True),
    ("进阶 / 团队", "449", "多台设备或软路由", [
        "最多 3 台设备，逐台验收",
        "也可改为 1 台软路由统一分流",
        "含 Claude Code 与 ChatGPT 配置",
        "团队成员用同一套配置",
        "7 天内免费复检 1 次",
    ], False),
]

# 活动价提示；真的涨价或活动结束时，改 PLANS / EXTRAS 的价格和这里
PROMO = ("活动价", "随时涨价，涨价不另行通知。需要的话请尽早联系。")

# 第三方的模型指纹检测网站，只做跳转（新标签页打开）；app.py 的导航也用它
FINGERPRINT_URL = "https://lab.awaara.cn/zh/model-fingerprint/#lab"

# 自助检测入口：(名称, 网址, 说明)；http 开头的是站外网址，新标签页打开
CHECKS = [
    ("Claude 检测", "/Claude", "出口 IP、泄露和设备环境"),
    ("ChatGPT 检测", "/gpt", "出口 IP、泄露和设备环境"),
    ("分流测试", "/split", "逐个网站核对出口"),
    ("模型指纹检测 ↗", FINGERPRINT_URL, "核对中转站模型真假，第三方网站"),
]

# (名称, 价格, 说明)
EXTRAS = [
    ("加急", "+¥50", "安排在当天处理。"),
    ("复检", "¥50", "换节点、重装系统或升级软件后重新调到可用。"),
]

STEPS = [
    ("说明情况", "加微信或打电话，告诉我们想要的套餐、电脑系统和遇到的问题。"),
    ("确认方案", "谈好套餐、价格和时间，再付款。"),
    ("远程配置", "用向日葵、ToDesk 或屏幕共享操作，你全程能看到。"),
    ("当场验收", "一起按验收标准检查，没问题再结束。"),
]

ACCEPT = [
    "Claude 或 ChatGPT 网页能正常打开、对话。",
    "买了含 Claude Code 的套餐，命令行能正常运行。",
    "需要开通指导的，账号能登录、订阅已生效。",
]

REFUND = "没有达到验收标准、节点不可用，或注册、支付被平台拒绝时，按实际完成情况协商退款。"

SCOPE = [
    ("包含", "分流规则、网络检查、系统设置、Claude Code 配置、开通步骤指导，并说明每一处改动。"),
    ("不包含", "不提供节点或账号，不代注册、代充值，不协助 KYC 认证，也不保证账号长期不被封。"),
    ("你要准备", "可用的节点和代理软件、远程工具、本人的邮箱和手机号，以及可用的付款方式。软路由需已刷好系统。"),
]

FAQ = [
    ("节点由你们提供吗？", "不提供。我们只做配置和验收；节点不合适会说明原因，换不换由你决定。"),
    ("支持哪些系统？", "macOS 和 Windows。进阶 / 团队套餐也可以改成 1 台 OpenWrt、iStoreOS 等软路由。"),
    ("账号是谁的？", "是你本人的。信息由你自己填写，我们不经手账号和密码。"),
    ("会看到我的密码或对话吗？", "需要登录时由你自己输入，我们不查看也不保存，结束就断开远程。"),
    ("之后被封号怎么办？", "封号由平台决定，我们无法担保。环境有变化时可以买复检重新检查。"),
]

NOTICE = "本站是独立的技术服务，与 Anthropic、OpenAI 没有隶属或合作关系。使用前请自行了解平台条款对所在地区的要求。"


def _esc(text):
    return html.escape(text)


def _target(url):
    return 'target="_blank" rel="noopener noreferrer"' if url.startswith("http") else 'target="_self"'


def _plan_html(name, price, desc, items, hot):
    lis = "".join(f"<li>{_esc(i)}</li>" for i in items)
    tag = '<span class="ai-tag">推荐</span>' if hot else ""
    return (f'<article class="ai-plan{" hot" if hot else ""}"><div class="ai-plan-head"><b>{_esc(name)}</b>{tag}</div>'
            f'<div class="ai-price"><small>¥</small>{price}<em>{_esc(PROMO[0])}</em></div><p>{_esc(desc)}</p><ul>{lis}</ul></article>')


def _promo_html():
    """活动价通知条，右侧可关闭；关闭状态存 sessionStorage，本次浏览不再显示，重新打开标签页会再出现。"""
    return f"""
<div class="ai-promo" id="ai-promo"><b>{_esc(PROMO[0])}</b><span>{_esc(PROMO[1])}</span>
  <button type="button" aria-label="关闭通知" title="关闭">×</button></div>
<script>
(() => {{
  const bar = document.getElementById("ai-promo"), key = "rako_ai_promo_closed";
  if (!bar || bar.dataset.ready) return;
  bar.dataset.ready = "1";
  try {{ if (sessionStorage.getItem(key)) bar.classList.add("closed"); }} catch (e) {{}}
  bar.querySelector("button").addEventListener("click", () => {{
    bar.classList.add("closed");
    try {{ sessionStorage.setItem(key, "1"); }} catch (e) {{}}
  }});
}})();
</script>"""


def _section(num, title):
    st.html(f'<div class="ai-step"><span class="ai-num">{num}</span><span>{_esc(title)}</span></div>')


def render_ui():
    st.html(ASSETS / "ai.css")
    with st.container(key="ai-hero"):
        st.html('<div class="ai-eyebrow">AI Service</div>')
        st.title("AI 服务", anchor=False)
        st.write("Claude、ChatGPT、Claude Code 远程配置，从环境到开通一次讲清，配好当场验收。")
    st.html('<div class="ai-checks">' + "".join(
        f'<a href="{_esc(u)}" {_target(u)}><b>{_esc(n)}</b><span>{_esc(d)}</span></a>' for n, u, d in CHECKS) + "</div>")

    _section("01", "套餐")
    st.html(_promo_html(), unsafe_allow_javascript=True)
    st.html('<div class="ai-plans">' + "".join(_plan_html(*p) for p in PLANS) + "</div>")
    st.html('<div class="ai-extras">' + "".join(
        f"<div><b>{_esc(n)}</b><strong>{_esc(p)}</strong><p>{_esc(d)}</p></div>" for n, p, d in EXTRAS) + "</div>")
    st.html('<p class="ai-note">三档都含从零开通指导：体检诊断为图文，另外两档为远程陪同。</p>')

    _section("02", "流程")
    st.html('<div class="ai-flow">' + "".join(
        f"<div><i>{n}</i><b>{_esc(t)}</b><p>{_esc(d)}</p></div>" for n, (t, d) in enumerate(STEPS, 1)) + "</div>")

    _section("03", "验收与退款")
    st.html('<div class="ai-two"><div class="ai-box"><h4>验收标准</h4><ul>'
            + "".join(f"<li>{_esc(a)}</li>" for a in ACCEPT)
            + '</ul></div><div class="ai-box"><h4>退款</h4>'
            + f"<p>{_esc(REFUND)}</p></div></div>")
    st.html('<div class="ai-scope">' + "".join(
        f"<div><b>{_esc(t)}</b><p>{_esc(d)}</p></div>" for t, d in SCOPE) + "</div>")

    _section("04", "常见问题")
    with st.container(key="ai-faq"):
        for q, a in FAQ:
            with st.expander(q):
                st.write(a)

    _section("05", "联系")
    with st.container(key="ai-contact"):
        st.html(f'<div class="ai-phone">{PHONE_HTML}</div><p>电话、微信同号。咨询时请说明「套餐 + 系统」，例如「标准部署 macOS」。</p>')
        left, right = st.columns(2, gap="medium")
        left.html(copy_box_html("ai-wechat", PHONE, "微信"), unsafe_allow_javascript=True)
        right.html(f'<a class="ai-call" href="tel:{PHONE}">拨打电话</a>')
    st.html(f'<p class="ai-note">{_esc(NOTICE)}</p>')

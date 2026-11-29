"""VPN 订阅页（/vpn）：打开 FlowerCloud 订阅更新开关、复制各客户端订阅链接。

为什么不在服务器上替用户点开关、拉订阅（2026-11-29 实测）：
- flower.yt 全站在 Cloudflare 人机验证之后，服务器请求一律返回 403 "Just a moment..."；
- 订阅接口（api.xmancdn.com / api-huacloud.dev）拒绝机房 IP（403"使用了代理或VPN"），
  只有家庭宽带等普通网络能拉到。
所以开关只能由用户在自己浏览器里点：本页提供直达产品详情页的按钮。点开后 10 分钟内
客户端可以更新订阅；订阅链接本身固定不变，因此直接写在配置里。

配置写在 Streamlit Secrets（.streamlit/secrets.toml，不入库），格式：

    [vpn]
    portal = "https://flower.yt/clientarea.php?action=productdetails&id=..."   # 产品详情页
    password = "访问口令"          # 可选；设置后打开页面需先输入

    [[vpn.links]]
    name = "Shadowrocket（小火箭）"  # 同名的多条链接合并成一张卡片
    protocol = "SS"                 # SS / Trojan
    desc = "iOS · 在配置 / Config 页导入"
    url = "https://..."
"""
import base64
import hmac
import html
import io
from pathlib import Path
from urllib.parse import quote

import streamlit as st

try:
    import qrcode
except ImportError:  # 未安装时不显示二维码，其余功能照常
    qrcode = None

ASSETS = Path(__file__).resolve().parent.parent / "assets"
SWITCH_MINUTES = 10  # 订阅更新开关打开后的有效时间（FlowerCloud 页面说明）
REMARK = "FlowerCloud"


# ---------------------------------------------------------------------------
# 配置与链接（可单独测试）
# ---------------------------------------------------------------------------
def load_config(secrets=None):
    """读取 [vpn] 配置，返回 (portal, password, links)。links 为字典列表，含 name / protocol / desc / url。"""
    if secrets is None:
        try:
            cfg = st.secrets["vpn"] if "vpn" in st.secrets else {}
        except Exception:  # 没有 secrets 文件
            cfg = {}
    else:
        cfg = secrets.get("vpn", {})
    portal = str(cfg.get("portal", "")).strip()
    password = str(cfg.get("password", "")).strip()
    links = []
    for d in cfg.get("links", []) or []:
        url = str(d.get("url", "")).strip()
        if not url:
            continue
        links.append({
            "name": str(d.get("name") or "订阅"),
            "protocol": str(d.get("protocol", "")).strip(),
            "desc": str(d.get("desc", "")),
            "url": url,
        })
    return portal, password, links


def group_links(links):
    """按客户端名称合并，保持配置里的先后顺序：[(名称, 说明, [链接…]), …]。"""
    groups = {}
    for link in links:
        g = groups.setdefault(link["name"], {"desc": link["desc"], "items": []})
        g["items"].append(link)
        if not g["desc"]:
            g["desc"] = link["desc"]
    return [(name, g["desc"], g["items"]) for name, g in groups.items()]


def import_url(name, url, remark=REMARK):
    """生成客户端的一键导入链接；不支持的客户端返回空字符串。"""
    low = name.lower()
    if "shadowrocket" in low or "小火箭" in name:
        return "shadowrocket://add/sub://" + base64.b64encode(url.encode()).decode() + "?remark=" + quote(remark)
    if "兼容" in name:  # 兼容订阅给老客户端 / 软路由用，不提供一键导入
        return ""
    if "clash" in low:
        return f"clash://install-config?url={quote(url, safe='')}&name={quote(remark)}"
    if "surge" in low:
        return f"surge:///install-config?url={quote(url, safe='')}"
    return ""


def copy_box_html(box_id, url):
    """只读链接框 + 复制按钮。

    网站只有 HTTP，浏览器不提供 navigator.clipboard（只在 HTTPS 下可用），
    Streamlit 自带的代码框复制按钮因此不显示；这里改用 document.execCommand('copy')，
    HTTPS 下优先用 navigator.clipboard。
    """
    value = html.escape(url, quote=True)
    return f"""
<div class="vpn-copy" id="{box_id}">
  <input class="vpn-url" type="text" readonly value="{value}" aria-label="订阅链接">
  <button type="button" class="vpn-copy-btn">复制</button>
</div>
<script>
(() => {{
  const box = document.getElementById("{box_id}");
  if (!box || box.dataset.ready) return;
  box.dataset.ready = "1";
  const input = box.querySelector("input"), btn = box.querySelector("button");
  input.addEventListener("focus", () => input.select());
  btn.addEventListener("click", async () => {{
    let ok = false;
    try {{
      if (navigator.clipboard && window.isSecureContext) {{ await navigator.clipboard.writeText(input.value); ok = true; }}
    }} catch (e) {{}}
    if (!ok) {{
      input.focus(); input.select(); input.setSelectionRange(0, input.value.length);
      try {{ ok = document.execCommand("copy"); }} catch (e) {{}}
      input.blur();
    }}
    btn.textContent = ok ? "已复制" : "请长按链接手动复制";
    btn.classList.toggle("done", ok);
    setTimeout(() => {{ btn.textContent = "复制"; btn.classList.remove("done"); }}, 2000);
  }});
}})();
</script>"""


def qr_png(text):
    """订阅链接的二维码 PNG 字节；没装 qrcode 时返回 None。"""
    if qrcode is None:
        return None
    img = qrcode.make(text, border=2, box_size=6)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


# ---------------------------------------------------------------------------
# 页面
# ---------------------------------------------------------------------------
def _unlocked(password):
    if not password or st.session_state.get("vpn_unlocked"):
        return True
    with st.container(key="vpn-lock"):
        with st.form("vpn-login", border=False):
            pw = st.text_input("访问口令", type="password", placeholder="输入口令")
            if st.form_submit_button("进入", type="primary"):
                if hmac.compare_digest(pw.encode(), password.encode()):
                    st.session_state.vpn_unlocked = True
                    st.rerun()
                st.error("口令不正确")
    return False


def _switch_card(portal):
    with st.container(key="vpn-switch"):
        st.html('<div class="vpn-num">01</div>')
        st.subheader("打开订阅更新开关", anchor=False)
        st.write(f"出于安全考虑，订阅更新默认关闭。点下方按钮进入 FlowerCloud 产品页，"
                 f"在「订阅链接」上方点 **打开订阅更新开关**，之后 **{SWITCH_MINUTES} 分钟内** 到客户端里更新订阅。")
        st.link_button("前往打开开关", url=portal, type="primary", icon=":material/toggle_on:", width="stretch")
        st.caption("首次打开可能要先通过 Cloudflare 验证并登录 flower.yt。已下载的配置不会失效，只有需要更新节点时才要打开开关。")


def _client_card(i, name, desc, items):
    with st.container(key=f"vpn-card-{i}"):
        st.subheader(name, anchor=False)
        if desc:
            st.caption(desc)
        for j, link in enumerate(items):
            if link["protocol"]:
                st.html(f'<div class="vpn-proto">{link["protocol"]}</div>')
            st.html(copy_box_html(f"vpn-url-{i}-{j}", link["url"]), unsafe_allow_javascript=True)
            imp = import_url(name, link["url"], f'{REMARK} {link["protocol"]}'.strip())
            qr = "shadowrocket" in name.lower() or "小火箭" in name
            if not imp and not qr:
                continue
            cols = st.columns(2 if imp and qr else 1, gap="small")
            if imp:
                cols[0].link_button("一键导入", url=imp, icon=":material/download:", width="stretch")
            if qr:
                with cols[-1].popover("二维码", icon=":material/qr_code_2:", width="stretch"):
                    png = qr_png(link["url"])
                    if png:
                        st.image(png, caption=f"{name} {link['protocol']}：用客户端扫码添加")
                    else:
                        st.caption("服务器未安装 qrcode，无法生成二维码")


def render_ui():
    st.html(ASSETS / "vpn.css")
    portal, password, links = load_config()

    with st.container(key="vpn-hero"):
        st.html('<div class="vpn-eyebrow">Network</div>')
        st.title("VPN 订阅", anchor=False)
        st.write("FlowerCloud · 打开订阅开关，复制最新订阅链接")

    if not portal and not links:
        st.info("尚未配置：在 Secrets 中添加 [vpn] 段（portal 与 links 列表）。", icon=":material/info:")
        return
    if not _unlocked(password):
        return

    if portal:
        _switch_card(portal)

    if links:
        st.html('<div class="vpn-step"><span class="vpn-num">02</span><span>复制订阅链接</span></div>')
        groups = group_links(links)
        cols = st.columns(min(len(groups), 3), gap="medium")
        for i, (name, desc, items) in enumerate(groups):
            with cols[i % len(cols)]:
                _client_card(i, name, desc, items)
        st.caption("订阅链接固定不变，请勿外传。SS 与 Trojan 是两套节点，任选其一；Trojan 在部分网络环境下更稳定。")

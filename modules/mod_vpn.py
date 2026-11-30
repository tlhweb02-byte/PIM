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
    password = "访问口令"          # 设置后凭口令进入，不需要网站账号；不设则只有登录网站的人能看
    account = "FlowerCloud 登录账号"        # 可选；与下一项一起显示在开关按钮旁，供复制
    account_password = "FlowerCloud 登录密码"

    [[vpn.links]]
    name = "Shadowrocket（小火箭）"  # 同名的多条链接合并成一张卡片
    protocol = "SS"                 # SS / Trojan
    desc = "iOS · 在配置 / Config 页导入"
    url = "https://..."
"""
import base64
import datetime as dt
import hashlib
import hmac
import html
import io
import json
import os
import secrets as pysecrets
import threading
import time
from pathlib import Path
from urllib.parse import parse_qs, quote, urlencode, urlsplit, urlunsplit

import pandas as pd
import streamlit as st

from modules import vpn_split

try:
    import qrcode
except ImportError:  # 未安装时不显示二维码，其余功能照常
    qrcode = None

ASSETS = Path(__file__).resolve().parent.parent / "assets"
SWITCH_MINUTES = 10  # 订阅更新开关打开后的有效时间（FlowerCloud 页面说明）
REMARK = "FlowerCloud"

COOKIE = "pim_vpn"
UNLOCK_DAYS = 30  # 输对口令后，同一浏览器多少天内不用再输
KEY_PATH = Path(__file__).resolve().parent.parent / "data" / "vpn_cookie.key"  # Cookie 签名密钥，不入库
MAX_FAILS, LOCK_SECONDS = 5, 600  # 同一 IP 连续输错 5 次锁 10 分钟

_fails = {}  # IP -> [失败次数, 第一次失败时间]，只存内存
_lock = threading.Lock()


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


def is_public():
    """未登录网站也能打开 /vpn：必须配置了口令。"""
    return bool(load_config()[1])


# ---------------------------------------------------------------------------
# 口令：30 天免重输（签名 Cookie）与输错锁定
# ---------------------------------------------------------------------------
def _cookie_key():
    """读取签名密钥，第一次使用时生成（权限 600）。"""
    with _lock:
        try:
            return KEY_PATH.read_bytes()
        except FileNotFoundError:
            KEY_PATH.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            key = pysecrets.token_bytes(32)
            with os.fdopen(os.open(KEY_PATH, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as f:
                f.write(key)
            return key


def _sign(expires, password):
    # 口令参与签名：改了口令，以前发出去的 Cookie 全部失效
    msg = f"vpn|{expires}|{hashlib.sha256(password.encode()).hexdigest()}"
    return hmac.new(_cookie_key(), msg.encode(), hashlib.sha256).hexdigest()


def make_token(password, now=None):
    expires = int((time.time() if now is None else now) + UNLOCK_DAYS * 86400)
    return f"{expires}.{_sign(expires, password)}"


def check_token(token, password, now=None):
    try:
        expires, sig = token.split(".")
        expires = int(expires)
        ok = hmac.compare_digest(sig.encode(), _sign(expires, password).encode())
    except (AttributeError, ValueError):
        return False
    return ok and expires > (time.time() if now is None else now)


def cookie_string(token):
    return f"{COOKIE}={token}; path=/; max-age={UNLOCK_DAYS * 86400}; SameSite=Lax; Secure"


def _client_ip():
    # X-Real-IP 由 nginx 用真实来源地址覆盖，访问者伪造不了
    try:
        return st.context.headers.get("X-Real-IP") or "unknown"
    except Exception:
        return "unknown"


def _saved_token():
    try:
        token = st.context.cookies.get(COOKIE)
    except Exception:
        return None
    return token if isinstance(token, str) else None


def try_password(pw, password, ip, now=None):
    """返回空字符串表示口令正确，否则返回提示文字。"""
    now = time.time() if now is None else now
    with _lock:
        for k in [k for k, (_, first) in _fails.items() if now - first > LOCK_SECONDS]:
            del _fails[k]
        count, first = _fails.get(ip, (0, now))
        if count >= MAX_FAILS:
            return f"口令错误次数过多，请 {LOCK_SECONDS // 60} 分钟后再试"
        if hmac.compare_digest(pw.encode(), password.encode()):
            _fails.pop(ip, None)
            return ""
        _fails[ip] = [count + 1, first]
    return "口令不正确"


def switch_url(portal):
    """由产品详情页地址生成「打开订阅更新开关」的直达链接；无法识别时返回空字符串。

    2026-11-29 抓包：产品页上的按钮只是发一个 GET 请求
        clientarea.php?action=productdetails&id=<产品ID>&V2raySocksAction=ActivateSublink&Serviceid=<产品ID>
    返回纯文本 success，只靠浏览器里的登录 Cookie 鉴权（没有 CSRF 令牌）。
    所以在用户自己已登录 flower.yt 的浏览器里打开这个链接，开关就直接打开了。
    """
    parts = urlsplit(portal)
    ids = parse_qs(parts.query).get("id")
    if not parts.scheme or not ids or not ids[0].isdigit():
        return ""
    sid = ids[0]
    query = urlencode({"action": "productdetails", "id": sid,
                       "V2raySocksAction": "ActivateSublink", "Serviceid": sid})
    return urlunsplit((parts.scheme, parts.netloc, parts.path, query, ""))


def load_account(secrets=None):
    """FlowerCloud 登录账号与密码（[vpn] 的 account / account_password），页面上供复制。"""
    if secrets is None:
        try:
            cfg = st.secrets["vpn"] if "vpn" in st.secrets else {}
        except Exception:
            cfg = {}
    else:
        cfg = secrets.get("vpn", {})
    return str(cfg.get("account", "")).strip(), str(cfg.get("account_password", ""))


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


def copy_box_html(box_id, value, label="", mask=False):
    """只读文本框 + 复制按钮；label 为框内左侧小标签，mask=True 时以圆点显示（密码）。

    网站只有 HTTP，浏览器不提供 navigator.clipboard（只在 HTTPS 下可用），
    Streamlit 自带的代码框复制按钮因此不显示；这里改用临时 textarea + document.execCommand('copy')，
    HTTPS 下优先用 navigator.clipboard。
    """
    esc = html.escape(value, quote=True)
    shown = "•" * 10 if mask else esc
    tag = f'<span class="vpn-label">{html.escape(label)}</span>' if label else ""
    return f"""
<div class="vpn-copy{' masked' if mask else ''}" id="{box_id}" data-value="{esc}">
  {tag}<input class="vpn-url" type="text" readonly value="{shown}" aria-label="{html.escape(label or '订阅链接', quote=True)}">
  <button type="button" class="vpn-copy-btn">复制</button>
</div>""" + _copy_js(box_id)


def notice_html(box_id, text, button="复制群通知"):
    """多行文字（群通知）+ 复制按钮。"""
    return f"""
<div class="vpn-notice" id="{box_id}" data-value="{html.escape(text, quote=True)}">
  <pre>{html.escape(text)}</pre>
  <button type="button" class="vpn-copy-btn">{html.escape(button)}</button>
</div>""" + _copy_js(box_id, button)


def _copy_js(box_id, label="复制"):
    return f"""
<script>
(() => {{
  const box = document.getElementById("{box_id}");
  if (!box || box.dataset.ready) return;
  box.dataset.ready = "1";
  const input = box.querySelector("input"), btn = box.querySelector("button");
  const text = box.dataset.value;
  if (input && !box.classList.contains("masked")) input.addEventListener("focus", () => input.select());
  btn.addEventListener("click", async () => {{
    let ok = false;
    try {{
      if (navigator.clipboard && window.isSecureContext) {{ await navigator.clipboard.writeText(text); ok = true; }}
    }} catch (e) {{}}
    if (!ok) {{
      const ta = document.createElement("textarea");
      ta.value = text; ta.setAttribute("readonly", "");
      ta.style.cssText = "position:fixed;top:0;left:0;opacity:0;";
      document.body.appendChild(ta);
      ta.focus(); ta.select(); ta.setSelectionRange(0, text.length);
      try {{ ok = document.execCommand("copy"); }} catch (e) {{}}
      ta.remove();
    }}
    btn.textContent = ok ? "已复制" : "复制失败";
    btn.classList.toggle("done", ok);
    setTimeout(() => {{ btn.textContent = {json.dumps(label, ensure_ascii=False)}; btn.classList.remove("done"); }}, 2000);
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
    token = st.session_state.pop("vpn_cookie_op", None)
    if token:  # 刚输对口令：把令牌写进浏览器（只含数字、小写十六进制和点，可以直接拼进脚本）
        st.html(f"<script>document.cookie = '{cookie_string(token)}';</script>", unsafe_allow_javascript=True)
    if not password or st.session_state.get("vpn_unlocked"):
        return True
    if check_token(_saved_token(), password):
        st.session_state.vpn_unlocked = True
        return True
    with st.container(key="vpn-lock"):
        with st.form("vpn-login", border=False):
            pw = st.text_input("访问口令", type="password", placeholder="输入口令")
            if st.form_submit_button("进入", type="primary"):
                err = try_password(pw, password, _client_ip())
                if not err:
                    st.session_state.vpn_unlocked = True
                    st.session_state.vpn_cookie_op = make_token(password)
                    st.rerun()
                st.error(err)
            st.caption(f"输入一次后，这个浏览器 {UNLOCK_DAYS} 天内不用再输。")
    return False


TUTORIAL = [  # (说明, 配图文件名或 None)
    ("点上方 **一键打开开关**，新标签页里只显示 `success` 就说明开关已经打开，直接去客户端更新订阅即可。", None),
    ("没看到 `success`：第一次打开会先出现 Cloudflare 人机验证，勾选「Verify you are human」；"
     "要求登录时，用旁边复制的 **账号** 和 **密码** 登录 FlowerCloud，登录后回到本页再点一次 **一键打开开关**。"
     "下面几步是一键开启不成功时的手动方法（点 **进入产品页**）。", None),
    ("如果停在「客户中心」首页，"
     "在 **您已激活的产品/服务** 里点 **Global Acceleration Plus**。", "vpn-step1-products.jpg"),
    ("进入产品页会弹出「重要提示」，点 **关闭** 即可。", "vpn-step2-notice.jpg"),
    ("向下滚动到 **订阅链接**，链接被一个「订阅更新开关已关闭」的弹框挡住，点里面的 **打开订阅更新开关**。",
     "vpn-step3-switch.jpg"),
    (f"右上角提示 **订阅开启成功**，链接不再模糊。接下来 **{SWITCH_MINUTES} 分钟内** 到客户端里更新订阅："
     "小火箭在首页把订阅向左滑、点「更新」；Clash Verge / FlClash 在「订阅」页点刷新。"
     "超过 10 分钟没更新成功，重新点一次开关就行。", "vpn-step4-done.jpg"),
]


def _tutorial():
    with st.expander("图文教程：怎么打开订阅更新开关", icon=":material/menu_book:"):
        for n, (text, img) in enumerate(TUTORIAL, start=1):
            st.html(f'<div class="vpn-tut-step">第 {n} 步</div>')
            st.markdown(text)
            if img and (ASSETS / "vpn" / img).exists():
                st.image(str(ASSETS / "vpn" / img), width="stretch")


def _switch_buttons(portal):
    direct = switch_url(portal)
    if direct:
        st.link_button("一键打开开关", url=direct, type="primary", icon=":material/toggle_on:", width="stretch")
        st.link_button("进入产品页", url=portal, icon=":material/open_in_new:", width="stretch")
    else:  # 地址里认不出产品编号时，退回到进入产品页手动点
        st.link_button("前往打开开关", url=portal, type="primary", icon=":material/toggle_on:", width="stretch")


def _switch_card(portal, account, account_password):
    with st.container(key="vpn-switch"):
        st.subheader("打开订阅更新开关", anchor=False)
        st.write(f"出于安全考虑，订阅更新默认关闭。点 **一键打开开关**，新页面显示 `success` 即已打开，"
                 f"之后 **{SWITCH_MINUTES} 分钟内** 到客户端里更新订阅。")
        if account or account_password:
            left, right = st.columns([2, 3], gap="medium", vertical_alignment="center")
            with left:
                _switch_buttons(portal)
            with right:
                if account:
                    st.html(copy_box_html("vpn-acc", account, "账号"), unsafe_allow_javascript=True)
                if account_password:
                    st.html(copy_box_html("vpn-pwd", account_password, "密码", mask=True), unsafe_allow_javascript=True)
        else:
            _switch_buttons(portal)
        st.caption("需要在本浏览器里登录过 flower.yt；没登录时会先跳到 Cloudflare 验证和登录页，登录后再点一次。"
                   "已下载的配置不会失效，只有需要更新节点时才要打开开关。")
    _tutorial()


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


# ---------------------------------------------------------------------------
# 03 合租分摊
# ---------------------------------------------------------------------------
def _to_date(v):
    """data_editor 日期单元格转 date；空值或无法识别返回 None。"""
    if v is None:
        return None
    try:
        if pd.isna(v):
            return None
    except (TypeError, ValueError):
        pass
    if isinstance(v, dt.datetime):  # 含 pandas.Timestamp
        return v.date()
    if isinstance(v, dt.date):
        return v
    try:
        return dt.date.fromisoformat(str(v)[:10])
    except ValueError:
        return None


def _cell(v):
    """data_editor 单元格转字符串；空值（None / NaN）返回空字符串。"""
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return ""
    return str(v).strip()


def _current_username():
    try:
        from modules import auth
        user = auth.current_user()
        return user["username"] if user else ""
    except Exception:  # 单独测试页面时没有登录上下文
        return ""


def _split_form(state):
    """左侧编辑表单；点「保存并计算」后写入服务器，返回新数据（未保存返回 None）。"""
    rev = state["rev"]  # 每次保存后 rev 变化，表格控件换新 key，避免旧的编辑记录叠加到新数据上
    start0 = vpn_split._date(state["start"])
    end0 = vpn_split._date(state["end"])
    with st.form(f"vpn-split-form-{rev}", border=False):
        total = st.number_input("一年总价（元）", min_value=0.0, step=0.01, format="%.2f",
                                value=float(state["total"] or 0))
        c1, c2 = st.columns(2)
        start = c1.date_input("开始日期", value=start0, format="YYYY-MM-DD")
        end = c2.date_input("到期日期", value=end0, format="YYYY-MM-DD")

        st.markdown("**一开始的成员**（含你自己，名字留空的行不计入）")
        members = st.data_editor(
            pd.DataFrame({"名字": pd.Series(state["members"], dtype="string")}), key=f"vpn-members-{rev}",
            num_rows="dynamic", hide_index=True, width="stretch",
            column_config={"名字": st.column_config.TextColumn("名字", max_chars=20)})

        st.markdown("**中途加入**（加入当天算新人的）")
        joiners = st.data_editor(
            # 显式指定列类型：没有中途加入的人时空表格会被推断成数字列，文本 / 日期列会报错
            pd.DataFrame({"名字": pd.Series([j["name"] for j in state["joiners"]], dtype="string"),
                          "加入日期": pd.to_datetime(pd.Series([j["date"] for j in state["joiners"]],
                                                               dtype="string"))}),
            key=f"vpn-joiners-{rev}", num_rows="dynamic", hide_index=True, width="stretch",
            column_config={"名字": st.column_config.TextColumn("名字", max_chars=20),
                           "加入日期": st.column_config.DateColumn("加入日期", format="YYYY-MM-DD")})
        submitted = st.form_submit_button("保存并计算", type="primary", icon=":material/save:", width="stretch")

    if not submitted:
        return None
    new = {
        "total": f"{total:.2f}", "start": start.isoformat(), "end": end.isoformat(),
        "members": [_cell(v) for v in members["名字"].tolist()],
        "joiners": [{"name": _cell(n) or "新人", "date": _to_date(d).isoformat()}
                    for n, d in zip(joiners["名字"].tolist(), joiners["加入日期"].tolist())
                    if _to_date(d) is not None],
    }
    return vpn_split.save(new, by=_current_username())


def _split_results(state):
    r = vpn_split.compute(state)
    if "err" in r:
        st.warning(r["err"], icon=":material/error:")
        return
    yuan = vpn_split.yuan
    st.html(
        '<div class="vpn-chips">'
        f'<span>有效期 <b>{r["D"]}</b> 天</span>'
        f'<span>每天 <b>{r["C"] / r["D"] / 100:.4f}</b> 元</span>'
        f'<span>最终 <b>{len(r["people"])}</b> 人</span></div>')

    st.markdown("**开局每人应付**")
    if len(set(r["init"])) == 1:
        st.html(f'<div class="vpn-pay"><span class="big">{yuan(r["init"][0])}</span> 元 / 人，'
                f'共 {r["n0"]} 人（{yuan(r["C"])} ÷ {r["n0"]}）</div>')
    else:
        st.html('<div class="vpn-tr">' + "".join(
            f'<span>{html.escape(p["name"])} <b>{yuan(p["initial"])}</b></span>'
            for p in r["people"][:r["n0"]]) + "</div>")

    st.markdown("**每次加人怎么转账**")
    if not r["events"]:
        st.caption("还没有人中途加入。在左边「中途加入」表里添加名字和加入日期，保存后这里会列出新人付多少、转给谁。")
    for k, e in enumerate(r["events"]):
        same = len({t["amt"] for t in e["transfers"]}) == 1
        each = f'，每人收 <b>{yuan(e["transfers"][0]["amt"])}</b> 元' if same else ""
        st.html(
            '<div class="vpn-event">'
            f'<div class="head"><strong>{html.escape(e["who"])}</strong>'
            f'<span>{html.escape(e["date"])} 加入 · 剩余 {e["R"]} 天 · 加入前 {e["n"]} 人</span></div>'
            f'<div class="vpn-pay">应付 <span class="big">{yuan(e["pay"])}</span> 元，平分给原来的 {e["n"]} 人{each}</div>'
            '<div class="vpn-tr">' + "".join(
                f'<span>{html.escape(t["name"])} <b>+{yuan(t["amt"])}</b></span>' for t in e["transfers"])
            + "</div></div>")
        st.html(notice_html(f"vpn-notice-{state['rev']}-{k}", vpn_split.notice_text(e)),
                unsafe_allow_javascript=True)

    st.markdown("**到期时每个人实际花了多少**")
    rows = "".join(
        f'<tr><td>{html.escape(p["name"])}'
        + (f'<span class="tag">{html.escape(p["date"])} 加入</span>' if p["is_new"] else "")
        + f'</td><td>{yuan(p["join_pay"] if p["is_new"] else p["initial"])}</td>'
        f'<td>{"-" + yuan(p["refund"]) if p["refund"] else "—"}</td>'
        f'<td><b>{yuan(p["net"])}</b></td><td>{float(p["exact"]) / 100:.4f}</td></tr>'
        for p in r["people"])
    total_net = sum(p["net"] for p in r["people"])
    st.html('<div class="vpn-table"><table><thead><tr><th>成员</th><th>付出</th><th>收回</th><th>实际花费</th>'
            f'<th>按天精确值</th></tr></thead><tbody>{rows}</tbody><tfoot><tr><td>合计</td><td></td><td></td>'
            f'<td>{yuan(total_net)}</td><td>{r["C"] / 100:.2f}</td></tr></tfoot></table></div>')
    with st.expander("算法说明"):
        st.markdown(
            "- 每天的费用 = 总价 ÷ 总天数，当天在群里的人平分这一天的费用。\n"
            "- 有人在第 X 天加入、剩余 R 天、加入前有 n 人时：新人付 总价 × R ÷ 总天数 ÷ (n+1)，"
            "这笔钱平均分给原来的 n 个人。这样每人最终花费正好等于按天平摊的结果，上表最后一列可以核对。\n"
            "- 金额精确到分，除不尽的几分钱依次分给排在前面的人，差额最多 1 分。")


def _split_section():
    st.caption("按天平摊年费。中途有人加入时，新人只付剩余天数的钱，这笔钱平均退给已在群里的人。"
               "数据保存在服务器上，所有能打开本页的人看到同一份。")
    state = vpn_split.load()
    with st.container(key="vpn-split"):
        left, right = st.columns([2, 3], gap="large")
        with left:
            saved = _split_form(state)
            if saved:
                state = saved
                st.toast("合租信息已保存", icon=":material/check_circle:")
                st.rerun()  # 用新的 rev 重新渲染表单
            if state["updated"]:
                st.caption(f"上次保存：{state['updated']}" + (f" · {state['by']}" if state["by"] else ""))
        with right:
            _split_results(state)


def render_ui():
    st.html(ASSETS / "vpn.css")
    portal, password, links = load_config()
    account, account_password = load_account()

    with st.container(key="vpn-hero"):
        st.html('<div class="vpn-eyebrow">Network</div>')
        st.title("VPN 订阅", anchor=False)
        st.write("FlowerCloud · 打开订阅开关，复制最新订阅链接")

    if not portal and not links:
        st.info("尚未配置：在 Secrets 中添加 [vpn] 段（portal 与 links 列表）。", icon=":material/info:")
        return
    if not _unlocked(password):
        return

    tab = _current_tab()
    nav_col, pane = st.columns([1, 3.6], gap="large")
    with nav_col:
        _nav(tab)
    with pane:  # 不再重复大标题：左侧导航已标明当前是哪一部分
        if tab == "switch":
            if portal:
                _switch_card(portal, account, account_password)
            else:
                st.info("尚未配置产品页地址：在 Secrets 的 [vpn] 中添加 portal。", icon=":material/info:")
        elif tab == "links":
            _links_section(links)
        else:
            _split_section()


# 左侧竖排导航：键 → (编号, 标题, 说明)。选中项写进网址 ?tab=，可直接收藏某一部分
SECTIONS = {
    "switch": ("01", "订阅开关", "一键打开，10 分钟内更新订阅"),
    "links": ("02", "订阅链接", "复制、一键导入、二维码"),
    "split": ("03", "合租分摊", "按天平摊年费，算转账"),
}


def _current_tab():
    tab = st.query_params.get("tab") or st.session_state.get("vpn_tab") or "switch"
    return tab if tab in SECTIONS else "switch"


def _select_tab(key):
    st.session_state.vpn_tab = key
    st.query_params["tab"] = key


def _nav(current):
    with st.container(key="vpn-nav"):
        for key, (num, title, desc) in SECTIONS.items():
            st.button(f"**{num}**　{title}", key=f"vpn-nav-{key}", width="stretch",
                      type="primary" if key == current else "secondary",
                      on_click=_select_tab, args=(key,))


def _links_section(links):
    if not links:
        st.info("尚未配置订阅链接：在 Secrets 的 [vpn] 中添加 [[vpn.links]]。", icon=":material/info:")
        return
    st.caption("订阅链接固定不变，请勿外传。SS 与 Trojan 是两套节点，任选其一；Trojan 在部分网络环境下更稳定。")
    groups = group_links(links)
    cols = st.columns(min(len(groups), 2), gap="medium")
    for i, (name, desc, items) in enumerate(groups):
        with cols[i % len(cols)]:
            _client_card(i, name, desc, items)

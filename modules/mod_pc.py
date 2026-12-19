"""设备开关页（/pc）：四台电脑的远程开机、关机。

调用飞扬科技的设备接口：
    POST https://pt.feiyangkeji.com/api/device/setstate/{token}/{设备编号}
    表单 state=on | off

凭据写在 Streamlit Secrets（.streamlit/secrets.toml，不入库），格式：

    [pc]
    token = "账号密钥"
    password = "访问口令"        # 可选；设置后打开页面需先输入

    [[pc.devices]]
    name = "16G 老电脑"
    id = "CZYiQyPsDX001"
    desc = "16GB 内存"           # 可选
    # token = "..."              # 可选；某台设备在别的账号下时单独指定

设备编号留空的条目显示为"待配置"，按钮不可用。

另一种设备：经家里 NAS 局域网唤醒（只能开机，关机按钮不可用）。服务器经 Tailscale
子网路由连到 NAS，SSH 登录后执行唤醒命令：

    [[pc.devices]]
    name = "电脑 3"
    [pc.devices.nas]
    host = "192.168.31.102"
    port = 22                    # 可选
    user = "..."
    password = "..."
    command = "php /home/xxx/wake-desktop.php"

第三种设备：经家里 Home Assistant 的开关实体开关机，并显示实时状态：

    [[pc.devices]]
    name = "电脑 4"
    [pc.devices.ha]
    url = "http://192.168.31.102:8123"
    token = "长期访问令牌"
    entity = "switch.xxx"
"""
import datetime
import hmac
import html
import threading
import time
from pathlib import Path

import requests
import streamlit as st

try:
    import paramiko
except ImportError:  # 未安装时 NAS 唤醒不可用，其余功能照常
    paramiko = None

API = "https://pt.feiyangkeji.com/api/device/setstate/{token}/{device_id}"
ASSETS = Path(__file__).resolve().parent.parent / "assets"
OWNER = "longhui"  # 只有这个网站账号能打开 /pc（在 app.py 里判断）
LABELS = {"on": "开机", "off": "关机"}
BEIJING = datetime.timezone(datetime.timedelta(hours=8), "北京时间")


# ---------------------------------------------------------------------------
# 配置与接口（可单独测试）
# ---------------------------------------------------------------------------
def load_config(secrets=None):
    """读取 [pc] 配置，返回 (token, password, devices)。devices 为字典列表，至少含 name / id。"""
    if secrets is None:
        try:
            secrets = st.secrets
            cfg = secrets["pc"] if "pc" in secrets else {}
        except Exception:  # 没有 secrets 文件
            cfg = {}
    else:
        cfg = secrets.get("pc", {})
    token = str(cfg.get("token", "")).strip()
    password = str(cfg.get("password", "")).strip()
    devices = []
    for i, d in enumerate(cfg.get("devices", []) or [], start=1):
        device = {
            "name": str(d.get("name") or f"电脑 {i}"),
            "id": str(d.get("id", "")).strip(),
            "desc": str(d.get("desc", "")),
            "token": str(d.get("token", "")).strip() or token,
        }
        nas = d.get("nas")
        if nas:
            device["nas"] = {
                "host": str(nas.get("host", "")).strip(),
                "port": int(nas.get("port", 22) or 22),
                "user": str(nas.get("user", "")).strip(),
                "password": str(nas.get("password", "")),
                "command": str(nas.get("command", "")).strip(),
            }
        ha = d.get("ha")
        if ha:
            device["ha"] = {
                "url": str(ha.get("url", "")).strip().rstrip("/"),
                "token": str(ha.get("token", "")).strip(),
                "entity": str(ha.get("entity", "")).strip(),
            }
        devices.append(device)
    return token, password, devices


def device_key(device):
    """操作记录用的键：设备编号；NAS 唤醒用 nas:主机；Home Assistant 用 ha:实体。"""
    if device["id"]:
        return device["id"]
    if device.get("nas"):
        return f"nas:{device['nas']['host']}"
    if device.get("ha"):
        return f"ha:{device['ha']['entity']}"
    return ""


def device_ready(device):
    nas = device.get("nas")
    if nas:
        return all(nas[k] for k in ("host", "user", "command"))
    ha = device.get("ha")
    if ha:
        return all(ha.values())
    return bool(device["id"] and device["token"])


def _ha_headers(ha):
    return {"Authorization": f"Bearer {ha['token']}", "Content-Type": "application/json"}


def ha_set(ha, state, session=requests):
    """经 Home Assistant 打开 / 关闭开关实体，返回 (是否成功, 说明)。不会抛异常。"""
    if state not in LABELS:
        return False, f"未知指令 {state}"
    try:
        r = session.post(f"{ha['url']}/api/services/switch/turn_{state}", headers=_ha_headers(ha),
                         json={"entity_id": ha["entity"]}, timeout=15)
    except requests.RequestException as e:
        return False, f"连接 Home Assistant 失败：{e.__class__.__name__}"
    if r.status_code == 401:
        return False, "Home Assistant 令牌无效"
    if not 200 <= r.status_code < 300:
        return False, f"HTTP {r.status_code} {(r.text or '').strip()[:150]}".strip()
    return True, "已发送"


# Home Assistant 在家里，经 Tailscale 访问一次要 2～9 秒，不能在页面渲染时同步去查。
# 改为后台线程定时轮询，页面只读最近一次结果；没人看页面一段时间后线程自动退出。
HA_POLL = 10      # 轮询间隔（秒），也是页面状态行的刷新间隔
HA_IDLE = 300     # 多久没人看就停止轮询
HA_STALE = 60     # 结果超过多久视为过期
LOADING = "loading"


@st.cache_resource
def _ha_poller():
    return {"lock": threading.Lock(), "targets": {}, "data": {}, "wake": threading.Event(), "thread": None}


def _ha_fetch(session, url, token, entity):
    """同步读取开关实体状态："on" / "off" / 其它字符串；取不到时返回 None。"""
    try:
        r = session.get(f"{url}/api/states/{entity}", headers=_ha_headers({"token": token}), timeout=10)
        if r.status_code == 200:
            return str(r.json().get("state", "")) or None
    except (requests.RequestException, ValueError):
        pass
    return None


def _ha_loop(p):
    session = requests.Session()  # 复用连接，省去每次握手的往返
    while True:
        now = time.time()
        with p["lock"]:
            p["targets"] = {k: v for k, v in p["targets"].items() if now - v[1] < HA_IDLE}
            targets = dict(p["targets"])
            if not targets:
                p["thread"] = None
                return
        for key, (cfg, _) in targets.items():
            p["data"][key] = (_ha_fetch(session, *cfg), time.time())
        p["wake"].wait(HA_POLL)
        p["wake"].clear()


def ha_status(url, token, entity):
    """立即返回后台最近读到的状态；还没读到返回 LOADING，读取失败或已过期返回 None。"""
    p = _ha_poller()
    key, now = (url, entity), time.time()
    with p["lock"]:
        new = key not in p["targets"]
        p["targets"][key] = ((url, token, entity), now)
        if p["thread"] is None or not p["thread"].is_alive():
            p["thread"] = threading.Thread(target=_ha_loop, args=(p,), daemon=True, name="ha-poller")
            p["thread"].start()
    if new:
        p["wake"].set()
    if key not in p["data"]:
        return LOADING
    state, ts = p["data"][key]
    return state if now - ts < HA_STALE else None


def ha_refresh():
    """开关机后让后台线程立刻再查一次。"""
    _ha_poller()["wake"].set()


# NAS 在家里，经 Tailscale 跨境访问，晚高峰丢包可达六成，且会整段断开约 30 秒。
# 唤醒命令还没发出时连接失败可放心重试；命令发出后出错则不重试（可能已执行）。
NAS_ATTEMPTS = 5        # 最多尝试次数（含第一次），全部连不上时约 1 分钟
NAS_RETRY_DELAY = 2     # 重试前等待秒数


def _nas_retryable(e):
    """密码错误等认证失败不重试（免得 NAS 封 IP）；认证阶段超时属于网络问题，可重试。"""
    if paramiko is not None and isinstance(e, paramiko.AuthenticationException):
        return "timeout" in str(e).lower()
    return True


def wake_via_nas(nas, client_factory=None, sleep=time.sleep):
    """SSH 登录 NAS 执行唤醒命令，连不上时自动重试，返回 (是否成功, 说明)。不会抛异常。"""
    if client_factory is None:
        if paramiko is None:
            return False, "服务器未安装 paramiko"
        client_factory = paramiko.SSHClient
    for attempt in range(1, NAS_ATTEMPTS + 1):
        client = client_factory()
        try:
            if paramiko is not None:
                client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            client.connect(nas["host"], port=nas["port"], username=nas["user"], password=nas["password"],
                           timeout=10, banner_timeout=15, auth_timeout=15,
                           look_for_keys=False, allow_agent=False)
            break
        except Exception as e:  # 网络、认证、超时等
            client.close()
            name = e.__class__.__name__
            if not _nas_retryable(e):
                return False, f"连接 NAS 失败：{name}"
            if attempt == NAS_ATTEMPTS:
                return False, f"连接 NAS 失败：{name}（已重试 {NAS_ATTEMPTS - 1} 次）"
            print(f"[设备开关] NAS 第 {attempt} 次连接失败（{name}），稍后重试", flush=True)
            sleep(NAS_RETRY_DELAY)
    try:
        _, stdout, stderr = client.exec_command(nas["command"], timeout=20)
        out = stdout.read().decode("utf-8", "replace").strip()
        err = stderr.read().decode("utf-8", "replace").strip()
        code = stdout.channel.recv_exit_status()
    except Exception as e:
        return False, f"唤醒命令未收到回应（{e.__class__.__name__}），可能已送达，请稍后确认电脑状态"
    finally:
        client.close()
    lines = (out or err).splitlines()
    msg = (lines[-1] if lines else "")[:200]
    if code != 0:
        return False, msg or f"退出码 {code}"
    return True, msg or "已发送"


# 飞扬接口的超时与重试：连接超时 5 秒、读取超时 15 秒。
# 连不上（ConnectTimeout / ConnectionError）说明请求没送到对方，可放心重试；
# 读取超时时指令可能已被执行，不再重试，免得按钮长时间卡住。
API_TIMEOUT = (5, 15)
API_ATTEMPTS = 3        # 最多尝试次数（含第一次）
API_RETRY_DELAY = 1     # 重试前等待秒数，依次递增


def set_state(token, device_id, state, session=requests, sleep=time.sleep):
    """发送开机 / 关机指令，返回 (是否成功, 说明)。不会抛异常。"""
    if state not in LABELS:
        return False, f"未知指令 {state}"
    if not token or not device_id:
        return False, "设备未配置"
    url = API.format(token=token, device_id=device_id)
    for attempt in range(1, API_ATTEMPTS + 1):
        try:
            r = session.post(url, data={"state": state}, timeout=API_TIMEOUT)
            break
        except requests.ConnectionError as e:  # 含 ConnectTimeout：请求未送达，重试
            if attempt == API_ATTEMPTS:
                return False, f"网络错误：{e.__class__.__name__}（已重试 {API_ATTEMPTS - 1} 次）"
            print(f"[设备开关] {device_id} 第 {attempt} 次连接失败（{e.__class__.__name__}），稍后重试", flush=True)
            sleep(API_RETRY_DELAY * attempt)
        except requests.Timeout:  # 读取超时：对方已收到请求但未及时回应
            return False, "接口响应超时，指令可能已送达，请稍后确认设备状态"
        except requests.RequestException as e:
            return False, f"网络错误：{e.__class__.__name__}"

    text = (r.text or "").strip()
    msg = text[:200]
    ok = 200 <= r.status_code < 300
    try:
        body = r.json()
    except ValueError:
        body = None
    if isinstance(body, dict):
        msg = str(body.get("tips") or body.get("msg") or body.get("message") or body.get("info") or msg)[:200]
        if body.get("success") is False or body.get("result") is False:
            ok = False
        code = body.get("code", body.get("status"))
        if code is not None and str(code) not in ("0", "1", "200", "ok", "OK", "success", "True"):
            ok = False
    if not ok and not msg:
        msg = f"HTTP {r.status_code}"
    return ok, msg or "已发送"


@st.cache_resource
def _history():
    """各设备最近一次操作，所有访问者共享：{设备编号: (指令, 时间, 是否成功, 说明)}。"""
    return {}


# ---------------------------------------------------------------------------
# 页面
# ---------------------------------------------------------------------------
def _send(device, state):
    if device.get("nas"):
        ok, msg = wake_via_nas(device["nas"]) if state == "on" else (False, "该设备不支持远程关机")
    elif device.get("ha"):
        ok, msg = ha_set(device["ha"], state)
        ha_refresh()
    else:
        ok, msg = set_state(device["token"], device["id"], state)
    now = datetime.datetime.now(BEIJING).strftime("%m-%d %H:%M")
    _history()[device_key(device)] = (state, now, ok, msg)
    action = LABELS[state]
    print(f"[设备开关] {device['name']} {action}{'成功' if ok else '失败'}：{msg}", flush=True)
    if ok:
        st.toast(f"{device['name']}：{action}指令已发送", icon=":material/check_circle:")
    else:
        st.toast(f"{device['name']}：{action}失败 · {msg}", icon=":material/error:")


def _unlocked(password):
    if not password or st.session_state.get("pc_unlocked"):
        return True
    with st.container(key="pc-lock"):
        with st.form("pc-login", border=False):
            pw = st.text_input("访问口令", type="password", placeholder="输入口令")
            if st.form_submit_button("进入", type="primary"):
                if hmac.compare_digest(pw.encode(), password.encode()):
                    st.session_state.pc_unlocked = True
                    st.rerun()
                st.error("口令不正确")
    return False


def _status_html(device):
    ready = device_ready(device)
    ha = device.get("ha")
    last = _history().get(device_key(device)) if ready else None
    if not ready:
        status = '<span class="pc-dot idle"></span>' + ("未配置访问令牌" if ha else "未配置设备编号")
    elif last:
        state, when, ok, *rest = last
        cls = "on" if ok and state == "on" else "off" if ok else "err"
        status = f'<span class="pc-dot {cls}"></span>{when} · {LABELS[state]}{"" if ok else "失败"}'
        if not ok and rest and rest[0]:
            status += f'<span class="pc-reason">{html.escape(rest[0])}</span>'
    else:
        status = '<span class="pc-dot idle"></span>暂无操作'
    if ready and ha:  # Home Assistant 能查到实时状态
        live = ha_status(ha["url"], ha["token"], ha["entity"])
        if live in ("on", "off"):
            status = f'<span class="pc-dot {live}"></span>当前{"已开机" if live == "on" else "已关机"}'
            if last:
                status += f" · {last[1]} {LABELS[last[0]]}{'' if last[2] else '失败'}"
        elif live == LOADING and not last:
            status = '<span class="pc-dot idle"></span>状态读取中…'
        elif live is None and not last:
            status = '<span class="pc-dot err"></span>状态读取失败'
    return f'<div class="pc-status">{status}</div>'


@st.fragment(run_every=HA_POLL)
def _live_status(device):
    """Home Assistant 设备的状态行：单独定时刷新，不必重载整页。"""
    st.html(_status_html(device))


def _card(i, device):
    ready = device_ready(device)
    nas = bool(device.get("nas"))
    with st.container(key=f"pc-card-{i}"):
        st.html(f'<div class="pc-num">{i + 1:02d}</div>')
        st.subheader(device["name"], anchor=False)
        ha = device.get("ha")
        ident = "经 NAS 局域网唤醒" if nas else "经 Home Assistant 控制" if ha else device["id"]
        st.caption(device["desc"] or (ident if ready else "待配置"))
        if ready and ha:
            _live_status(device)
        else:
            st.html(_status_html(device))

        st.button("开机", key=f"pc-on-{i}", type="primary", icon=":material/power_settings_new:",
                  width="stretch", disabled=not ready, on_click=_send, args=(device, "on"))
        if nas:  # 局域网唤醒只能开机
            st.button("无法关机", key=f"pc-off-{i}", icon=":material/power_off:",
                      width="stretch", disabled=True)
            return
        with st.popover("关机", icon=":material/power_off:", width="stretch", disabled=not ready):
            st.write(f"确定关闭 **{device['name']}**？未保存的内容会丢失。")
            st.button("确认关机", key=f"pc-off-{i}", type="primary", width="stretch",
                      on_click=_send, args=(device, "off"))


def render_ui():
    st.html(ASSETS / "pc.css")
    _, password, devices = load_config()

    with st.container(key="pc-hero"):
        st.html('<div class="pc-eyebrow">Devices</div>')
        st.title("电脑开关", anchor=False)
        st.write(f"{len(devices) or 0} 台电脑 · 远程开机与关机")

    if not devices:
        st.info("尚未配置设备：在 Secrets 中添加 [pc] 段（token 与 devices 列表）。", icon=":material/info:")
        return
    if not _unlocked(password):
        return

    cols = st.columns(min(len(devices), 4), gap="medium")
    for i, device in enumerate(devices):
        with cols[i % len(cols)]:
            _card(i, device)
    st.caption("开机、关机均为远程指令，实际执行约需数秒；状态为本页最近一次操作记录。")

"""「Claude 账号总览」介绍和下载页（/claude-accounts，2026-12-23 用户要求）：Orca 插件，入口在导航「浣客软件库」下拉菜单的「Orca 插件」一组。

它不是 Figma 插件，所以不进 mod_figma.PLUGINS（那边的清单、安装步骤、测试都是按 Figma 写的），单独一个模块。
- 插件文件在 orca_plugins/claude-accounts/（plugin/ 是插件，switcher/ 是切换程序），版本和来源提交记在 SOURCE.json。
- 页面里能点的演示 assets/claude_accounts/demo.html 就是插件自己的界面代码，数据是虚构的，不联网。
- 截图、演示、插件文件都由 tools/claude_accounts/build.mjs 在站长电脑上生成，不要手改。
- 安装默认交给 AI（2026-12-24 用户要求）：页面上一键复制 PROMPT，AI 照 orca_plugins/claude-accounts-setup/ 里的 install.md 运行 setup.mjs；
  这两个文件和插件文件由 nginx 直接提供（deploy/nginx-pim-web.conf）。手动步骤 STEPS 收在折叠框里，压缩包里的安装说明也用它。
- 隧道、修复脚本、服务器相关的内容不公开（用户决定），页面和安装说明里写明缺了什么。
样式在 assets/claude_accounts.css，只用变量，深浅两套。
"""
import base64
import html
import io
import json
import math
import zipfile
from pathlib import Path

import streamlit as st

from modules.mod_vpn import notice_html

ROOT = Path(__file__).resolve().parent.parent
FILES = ROOT / "orca_plugins" / "claude-accounts"
ASSETS = ROOT / "assets"
SHOTS = ASSETS / "claude_accounts"
NAME = "Claude 账号总览"
URL = "claude-accounts"
SHOT_NAMES = ("panel-dark", "panel-light", "wide-dark", "wide-light", "mascot")

GUIDE_URL = f"https://rako.im/{URL}/install.md"
# 一键复制给 AI 的话。密钥和权限两条写在这里，算用户自己的要求，不只是网页上的说明
PROMPT = f"""帮我在这台 Windows 电脑上安装 Orca 插件「{NAME}」。

先用 curl 下载安装说明，读完全文再照着一步步做：
{GUIDE_URL}

插件要的权限先讲给我听，我同意了再装。密钥我自己填在弹出的记事本里，不要让我发到对话里，也不要读取或显示出来。"""
# (标题, 说明)：用 AI 安装时用户自己要做的事
ASKS_YOU = [
    ("发给 AI", "粘贴到 Claude Code、Codex 这类能在你电脑上运行命令的 AI 里。"),
    ("同意权限", "它会先说要改哪些地方、插件要什么权限，你同意了才继续。"),
    ("填密钥", "记事本会自己弹出来，填好保存，再告诉 AI 一声。"),
]

ACCOUNT_CONFIG = """{
  "env": {
    "ANTHROPIC_BASE_URL": "http://127.0.0.1:8317",
    "ANTHROPIC_AUTH_TOKEN": "账号 1 网关的 API 密钥"
  }
}"""
DEFAULT_CONFIG = """{
  "env": {
    "ANTHROPIC_BASE_URL": "http://127.0.0.1:8316",
    "ANTHROPIC_AUTH_TOKEN": "填任意一个账号的 API 密钥"
  }
}"""

# (标题, 说明, 代码, 代码语言)；页面和压缩包里的安装说明.txt 共用
STEPS = [
    ("放好切换程序", "先下载压缩包并解压。在 %LOCALAPPDATA% 里新建 claude-vps 文件夹，把压缩包「切换程序」里的 switch.mjs 和 meter.mjs 放进去。插件只认这个位置。", None, None),
    ("写好每个账号的配置", "账号 1 写在用户文件夹的 .claude-vps1\\settings.json。账号 2 是 .claude-vps2、端口 8318，账号 3 是 .claude-vps3、端口 8319。",
     ACCOUNT_CONFIG, "json"),
    ("让默认的 Claude 走切换程序", "改用户文件夹的 .claude\\settings.json，地址换成 8316。这个文件里原有的其他设置要保留。", DEFAULT_CONFIG, "json"),
    ("启动切换程序", "在 PowerShell 里运行。窗口关掉它就停了，想省事可以加到开机启动。", 'node "$env:LOCALAPPDATA\\claude-vps\\switch.mjs"', "powershell"),
    ("安装插件", "在 Orca 的终端里进入解压出来的文件夹再运行。第一次会停下来让你确认权限，照它给出的那条带 --approve 的命令再运行一次。",
     "orca plugin install .\\插件", "powershell"),
    ("填管理密钥", "打开「Claude 账号总览」面板，点右上角最后一个图标，选账号、填网关的管理密钥（MANAGEMENT_KEY）。然后点「使用这个账号」，就可以用了。", None, None),
]

NEEDS = [
    ("Orca 桌面版", "Windows，1.4.291 或更新的版本"),
    ("自己的 CLIProxyAPI 网关", "每个账号一个实例，本机从 127.0.0.1 的 8317、8318、8319 能连上，最多 3 个"),
    ("Node.js 22.15 以上", "用来运行切换程序。没有的话，AI 会先问你，再帮你装"),
]

MISSING = ("压缩包里没有隧道和修复脚本，它们只适用于作者自己的服务器。所以诊断里的「重连隧道」「启动切换程序」会提示没能执行，要自己动手重连、重启；"
           "「管理」按钮打开的是本机 6090 端口的登录页，没有搭的话请用 CLIProxyAPI 自带的管理页面授权。")

FAQ = [
    ("AI 会改我电脑上的什么？", "会新建 %LOCALAPPDATA%\\claude-vps 文件夹，给每个账号写一份配置，把默认 Claude 的接口地址换成本机的切换程序，再把切换程序加入开机启动。"
     "原来的设置会备份，对 AI 说「照安装说明恢复原样」就能改回去。"),
    ("没有 CLIProxyAPI 网关，能用吗？", "不能。面板里的额度、用量和请求记录都从网关读取，没有网关就没有数据。这个插件适合已经自己搭好网关的人。"),
    ("额度快用完时，会自动换账号吗？", "不会。当前账号的 5h 或 7d 用到 80%，并且另一个账号明显更宽裕时，面板和通知会推荐它，换不换由你点。"),
    ("查额度会消耗额度吗？", "不会。默认每 5 分钟向 Anthropic 查一次用量，间隔可以在 3 到 60 分钟之间改。请求记录每 30 秒从你自己的网关读取。"),
    ("面板上的金额会扣费吗？", "不会。那是按 Anthropic 公布的 API 单价折算出来的，方便你知道用了多少，不是账单。认不出的模型不计价。"),
    ("支持 Mac 吗？", "暂时不支持。切换账号用到的文件位置是按 Windows 写的。"),
    ("诊断里的「重连隧道」为什么没反应？", MISSING),
    ("这是官方插件吗？", "不是。它由浣客制作，与 Anthropic、Orca 没有关系。使用账号时请遵守 Anthropic 的服务条款。"),
]


def _esc(text):
    return html.escape(str(text))


def _icon(name):
    return f'<span class="ca-ms" aria-hidden="true">{_esc(name)}</span>'


# ---------- 下载 ----------

def info():
    return json.loads((FILES / "SOURCE.json").read_text(encoding="utf-8"))


def packed_files():
    """(仓库里的文件, 压缩包里的路径)"""
    top = {"plugin": "插件", "switcher": "切换程序"}
    out = []
    for f in sorted(FILES.rglob("*")):
        rel = f.relative_to(FILES)
        if f.is_file() and rel.parts[0] in top:
            out.append((f, "/".join((top[rel.parts[0]], *rel.parts[1:]))))
    return out


def readme():
    i = info()
    needs = "\n".join(f"- {a}：{b}" for a, b in NEEDS)
    steps = "\n\n".join(f"{n}. {t}\n{d}" + (f"\n\n{code}" if code else "") for n, (t, d, code, _) in enumerate(STEPS, 1))
    return (f"{NAME} v{i['version']}（{i['date']}）\nOrca 插件\n\n【让 AI 帮你装】\n把下面这段话发给 Claude Code 或 Codex：\n\n{PROMPT}\n\n【需要准备】\n{needs}\n\n【自己动手装】\n{steps}\n\n【没有包含的内容】\n{MISSING}\n\n"
            f"【隐私】\n管理密钥存在 Orca 的加密存储里，只发给本机 127.0.0.1 上对应账号的端口。插件不连接 rako.im。\n\n"
            f"【许可】\nMIT。界面改编自 GPTSWAG 的 cloud-cat-quota（MIT），许可证见「插件」文件夹里的 LICENSE。\n\n更多说明：https://rako.im/{URL}\n")


@st.cache_data(show_spinner=False)
def build_zip(_stamp=None):
    """打成 ZIP，返回 (文件名, 字节)。_stamp 是文件修改时间，文件变了缓存随之失效。"""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for f, arc in packed_files():
            z.writestr(f"{NAME}/{arc}", f.read_bytes())
        z.writestr(f"{NAME}/安装说明.txt", readme().replace("\n", "\r\n").encode("utf-8-sig"))
    return f"{NAME}-v{info()['version']}.zip", buf.getvalue()


def _stamp():
    return tuple(f.stat().st_mtime_ns for f in (FILES / "SOURCE.json", *(f for f, _ in packed_files())))


# ---------- 截图和演示 ----------

@st.cache_data(show_spinner=False)
def _shots_css(_stamp=None):
    """截图做成样式类，背景是 data URI；面板跟随网站深浅。"""
    uri = {n: "data:image/webp;base64," + base64.b64encode((SHOTS / f"{n}.webp").read_bytes()).decode() for n in SHOT_NAMES}
    return ("<style>"
            f".ca-shot-panel{{background-image:url({uri['panel-light']})}}html[data-theme=\"dark\"] .ca-shot-panel{{background-image:url({uri['panel-dark']})}}"
            f".ca-shot-wide-light{{background-image:url({uri['wide-light']})}}.ca-shot-wide-dark{{background-image:url({uri['wide-dark']})}}"
            f".ca-mascot{{background-image:url({uri['mascot']})}}</style>")


@st.cache_data(show_spinner=False)
def _demo(_stamp=None):
    return (SHOTS / "demo.html").read_text(encoding="utf-8")


# ---------- 图形（SVG，颜色走 claude_accounts.css） ----------

def _pt(cx, cy, r, deg):
    a = math.radians(deg)
    return f"{cx + r * math.cos(a):.2f} {cy + r * math.sin(a):.2f}"


def _arc(cx, cy, r, a0, a1, cls, style=""):
    """从 a0 到 a1（度，顺时针）的一段圆弧"""
    big = 1 if a1 - a0 > 180 else 0
    return f'<path class="{cls}" pathLength="1" d="M{_pt(cx, cy, r, a0)}A{r} {r} 0 {big} 1 {_pt(cx, cy, r, a1)}"{f" style={chr(34)}{style}{chr(34)}" if style else ""}/>'


def _seven(cx, cy, r, start, span, pad, pct, tone):
    """分成 7 格的弧：底轨 + 用量。start 起点角度，span 总角度，pad 每格两端让出的角度"""
    one, tracks, fills = span / 7, [], []
    for i in range(7):
        a0, a1 = start + i * one + pad, start + (i + 1) * one - pad
        tracks.append(_arc(cx, cy, r, a0, a1, "ca-track"))
        part = min(1, max(0, pct / 100 * 7 - i))
        if part > 0.02:
            fills.append(_arc(cx, cy, r, a0, a0 + (a1 - a0) * part, f"ca-fill ca-{tone}", f"--i:{i}"))
    return "".join(tracks) + "".join(fills)


def _tick(cx, cy, r, deg, half):
    return f'<path class="ca-tick" d="M{_pt(cx, cy, r - half, deg)}L{_pt(cx, cy, r + half, deg)}"/>'


def _dome(used=41, passed=61):
    """首屏的拱形仪表：把插件里的 7 格圆环放大成半圆，数值与面板截图里的 7d 一致"""
    cx, cy, r = 600, 660, 560
    at = lambda pct, out: _pt(cx, cy, r + out, 180 + 1.8 * pct).split()
    ux, uy = at(used, 34)
    px, py = at(passed, 40)
    return (f'<svg class="ca-dome" viewBox="0 0 1200 680" aria-hidden="true">{_seven(cx, cy, r, 180, 180, 1.55, used, "ok")}'
            f'{_tick(cx, cy, r, 180 + 1.8 * passed, 19)}'
            f'<text class="ca-dome-t ca-dome-used" x="{ux}" y="{uy}" text-anchor="end">7 天额度已用 {used}%</text>'
            f'<text class="ca-dome-t" x="{px}" y="{py}">时间已过 {passed}%</text></svg>')


def _ring(pct, label, tone="ok", week=False, passed=None):
    c, r = 100, 80
    if week:
        body = _seven(c, c, r, -90, 360, 7.6, pct, tone)
    else:
        body = f'<circle class="ca-track" cx="{c}" cy="{c}" r="{r}"/>' + _arc(c, c, r, -90, -90 + 3.6 * pct, f"ca-fill ca-{tone}", "--i:0")
    tick = _tick(c, c, r, -90 + 3.6 * passed, 15) if passed is not None else ""
    return (f'<div class="ca-ring" role="img" aria-label="{_esc(label)} {pct}%"><svg viewBox="0 0 200 200">{body}{tick}</svg>'
            f'<div class="ca-ring-c"><b>{pct}<small>%</small></b><span>{_esc(label)}</span></div></div>')


# ---------- 各段 ----------

def _window():
    """示意 Orca 窗口：右边是插件截图，中间的对话是虚构的"""
    rows = "".join(f'<li{" class=on" if i == 0 else ""}><i></i>{_esc(n)}</li>' for i, n in enumerate(("shop-web", "admin", "docs")))
    talk = (f'<p class="ca-ask">把结算页改成两栏，右边放订单小结</p>'
            f'<p><b></b>先看一下现在的布局<span>读取 checkout.tsx，214 行</span></p>'
            f'<p><b></b>左边放表单，右边放小结，窄屏叠成一列<span>修改 checkout.tsx <em>+48</em> <s>-21</s></span></p>'
            f'<p><b class="ca-live"></b>正在写样式<i class="ca-caret"></i></p><p class="ca-compose">输入下一条消息</p>')
    return ('<div class="ca-win"><div class="ca-win-bar"><i></i><i></i><i></i><span>Orca</span></div><div class="ca-win-body">'
            f'<div class="ca-side"><h6>工作区</h6><ul>{rows}</ul><div class="ca-side-use"><span>Claude 5h</span><u><i></i></u><b>34%</b></div></div>'
            f'<div class="ca-talk">{talk}</div>'
            f'<div class="ca-panel"><div class="ca-shot ca-shot-panel" role="img" aria-label="插件面板：两个额度圆环、实时速度和账号列表"></div></div></div>'
            f'{_statusbar("工作号 5h 34% · 2h12m", "7d 41%", "Fable 52%", "Max 5x")}</div>')


def _statusbar(first, *rest, tone=""):
    items = "".join(f"<span>{_esc(x)}</span>" for x in rest)
    return f'<div class="ca-status"><span class="ca-status-1 {tone}">{_icon("cloud")}{_esc(first)}</span>{items}</div>'


def _h2(text, sub=""):
    return f'<div class="ca-h2"><h2>{text}</h2>{f"<p>{_esc(sub)}</p>" if sub else ""}</div>'


def _asks():
    items = [("还剩多少", "5 小时和 7 天的额度各一个圆环，绿、橙、红分得清楚，下面写着多久后重置。"),
             ("该用哪个", "当前账号用到 80%，面板会推荐更宽裕的那个。换不换，由你点。"),
             ("是慢，还是断了", "实时速度告诉你有没有在动，一键诊断告诉你卡在哪一环。")]
    return '<section class="ca-asks">' + "".join(f"<div><h3>{_esc(a)}</h3><p>{_esc(b)}</p></div>" for a, b in items) + "</section>"


def _quota():
    items = [("颜色跟着用量变", "不到 50% 是绿色，50% 起变橙，80% 起变红。"), ("提前算出几时用完", "按最近的速度估算 5h 和 7d，会在重置前用完才提醒。"),
             ("Fable 单独一条", "Fable 的 7 天额度另外计算，不和总量混在一起。")]
    lis = "".join(f"<li><b>{_esc(a)}</b><p>{_esc(b)}</p></li>" for a, b in items)
    return (f'<section class="ca-row"><div class="ca-row-t"><h2>用得快不快，<br>看刻度就知道</h2>'
            f'<p class="ca-lead">7 天的额度分成 7 格，一格约等于一天的量。圈上那道刻度是时间走到了哪里：用量还没追上它，就不用省着。</p><ul>{lis}</ul></div>'
            f'<div class="ca-card ca-quota"><div class="ca-rings">{_ring(34, "5h 已用")}{_ring(41, "7d 已用", week=True, passed=61)}</div>'
            f'<div class="ca-keys"><span><i class="ca-key-seg"></i>一格约一天</span><span><i class="ca-key-tick"></i>时间走到这里</span></div>'
            f'<div class="ca-tones">{_ring(38, "放心用")}{_ring(62, "过半了", "warn")}{_ring(86, "省着点", "bad")}</div></div></section>')


def _switch():
    """切换示意：请求先走工作号，8 秒一轮，切到备用号再切回来（减少动态效果时停在备用号）"""
    lines = ('<svg class="ca-wires" viewBox="0 0 220 240" preserveAspectRatio="none" aria-hidden="true">'
             '<path class="ca-wire" d="M0 120C110 120 110 60 220 60"/><path class="ca-wire" d="M0 120C110 120 110 180 220 180"/>'
             '<path class="ca-wire ca-wire-on ca-to1" d="M0 120C110 120 110 60 220 60"/><path class="ca-wire ca-wire-on ca-to2" d="M0 120C110 120 110 180 220 180"/></svg>')
    seat = lambda k, name, tier, pct, tone: (f'<div class="ca-seat ca-seat{k}"><div><b>{name}</b><em>{tier}</em></div>'
                                            f'<div class="ca-bar"><span>5h</span><u><i class="ca-bg-{tone}" style="width:{pct}%"></i></u><b>{pct}%</b></div>'
                                            f'<p class="ca-seat-s"><span>{_icon("check")}使用中</span><span>使用这个账号</span></p></div>')
    facts = "".join(f"<li>{_icon(i)}{_esc(t)}</li>" for i, t in (("bolt", "下一条消息就生效"), ("forum", "不用重启，对话接着聊"), ("pan_tool", "不会自动换，由你决定")))
    return (f'<section class="ca-card ca-switch"><div class="ca-switch-t"><h2>点一下，就换好了</h2>'
            f'<p class="ca-lead">默认的 Claude 只认一个本机地址，切换程序把请求转给你选中的账号。</p></div>'
            f'<div class="ca-flow" role="img" aria-label="默认的 Claude 发出请求，经过切换程序，转给选中的账号">'
            f'<div class="ca-node">{_icon("terminal")}<b>默认的 Claude</b><span>照常发消息</span></div><div class="ca-pipe"><i></i></div>'
            f'<div class="ca-node ca-node-hub">{_icon("alt_route")}<b>切换程序</b><span>127.0.0.1:8316</span></div>{lines}'
            f'<div class="ca-seats">{seat(1, "工作号", "Max 5x", 83, "bad")}{seat(2, "备用号", "Pro", 12, "ok")}</div></div>'
            f'<ul class="ca-facts">{facts}</ul></section>')


WEEK = [("12/17", 9.6, 0), ("12/18", 21.4, 6.2), ("12/19", 13.8, 11.5), ("12/20", 30.2, 8.9), ("12/21", 6.1, 17.3), ("12/22", 24.7, 12.6), ("今天", 14.3, 5.1)]


def _bento():
    beat = (34, 52, 46, 61, 70, 58, 66, 80, 72, 64, 55, 68, 84, 76, 69, 60, 73, 88, 79, 71, 63, 74, 82, 77)
    bars = "".join(f'<i style="--h:{h}%;--i:{i}"></i>' for i, h in enumerate(beat))
    states = "".join(f'<span class="ca-s-{k}">{_esc(t)}</span>' for k, t in (("idle", "空闲"), ("ok on", "流畅"), ("wait", "等待回应"), ("warn", "偏慢"), ("bad", "可能卡住")))
    speed = (f'<div class="ca-card ca-b-speed"><h3>实时速度</h3><p>思考、输出、写文件都算进去，每 2 秒读一次。真卡住了，它会直说。</p>'
             f'<div class="ca-speed"><div class="ca-speed-n"><b>64</b><span>token/秒</span></div><div class="ca-beat" aria-hidden="true">{bars}</div></div><div class="ca-states">{states}</div></div>')
    marks = {"ok": "check", "slow": "priority_high", "bad": "close"}
    checks = [("ok", "切换程序", "正常", ""), ("ok", "SSH 隧道", "已连接", ""), ("ok", "工作号", "网关、代理和登录都正常（1.2 秒）", ""),
              ("slow", "备用号", "线路很慢，没等到网关回应，请稍后再试", ""), ("bad", "测试号", "登录已失效，请重新授权", "去授权")]
    rows = "".join(f'<li class="ca-c-{s}"><i>{_icon(marks[s])}</i><div><b>{_esc(n)}</b><span>{_esc(t)}</span></div>{f"<em>{_esc(f)}</em>" if f else ""}</li>' for s, n, t, f in checks)
    diag = (f'<div class="ca-card ca-b-diag"><h3>一键诊断</h3><p>从本机到登录逐项检查。线路慢只标黄，断了才标红，不会让你白白重连。</p><ul class="ca-checks">{rows}</ul></div>')
    top = max(a + b for _, a, b in WEEK)
    cols = "".join(f'<div style="--p:{(a + b) / top * 100:.1f}%"><u><span>{f"${a + b:.0f}" if d == "今天" or a + b == top else ""}</span><i class="ca-a2" style="flex-grow:{b}"></i>'
                   f'<i class="ca-a1" style="flex-grow:{a}"></i></u><em>{_esc(d)}</em></div>' for d, a, b in WEEK)
    usage = (f'<div class="ca-card ca-b-use"><h3>花了多少，心里有数</h3><p>按官方单价折算每天的用量，几个账号分色叠在一起。只是估算，不扣费。</p>'
             f'<div class="ca-legend"><span><i class="ca-a1"></i>工作号</span><span><i class="ca-a2"></i>备用号</span></div>'
             f'<div class="ca-week" role="img" aria-label="最近 7 天按账号分色的用量柱状图，示例数据">{cols}</div></div>')
    logs = [("Opus 5.6", "15:19 · 18.4s · 工作号", "$0.105", "缓存 95%"), ("Sonnet 5.6", "15:13 · 6.2s · 工作号", "$0.021", "缓存 95%"), ("Opus 5.6", "15:01 · 31.7s · 备用号", "$0.171", "缓存 93%")]
    lines = "".join(f"<li><div><b>{a}</b><span>{b}</span></div><div><b>{c}</b><em>{d}</em></div></li>" for a, b, c, d in logs)
    log = f'<div class="ca-card ca-b-log"><h3>每条请求都有账</h3><p>模型、耗时、费用、缓存命中，点开还有各类 token。</p><ul class="ca-logs">{lines}</ul></div>'
    note = (f'<div class="ca-card ca-b-note"><h3>面板关着，也能看到</h3><p>状态栏一直显示当前账号的额度，左下角 Orca 自带的用量也会跟着更新。用到 80% 提醒一次，不反复打扰。</p>'
            f'<div class="ca-toast"><div class="ca-mascot"></div><div><b>工作号 5h 已用 80%</b><span>1h 42m 后重置。备用号 更宽裕：5h 剩 88%，7d 剩 73%，可在面板里切换</span></div></div>'
            f'{_statusbar("工作号 5h 80% · 1h42m", "7d 46%", "Max 5x", tone="ca-t-bad")}</div>')
    look = ('<div class="ca-card ca-b-look"><div><h3>深浅两套，宽窄都合适</h3><p>配色用苹果公布的 iOS 系统色，跟着 Orca 的深浅走。面板拉宽，自动从一列变成两列。</p></div>'
            '<div class="ca-split" role="img" aria-label="面板的浅色和深色两套外观"><div class="ca-shot ca-shot-wide-light"></div><div class="ca-shot ca-shot-wide-dark"></div></div></div>')
    return _h2("平时要翻好几处的，都在这儿了") + f'<section class="ca-bento">{speed}{diag}{usage}{log}{note}{look}</section>'


def _tries():
    items = [("swap_horiz", "换个账号", "工作号的 5h 用到 83% 了。点蓝色的「切换」，几秒后新请求就记在备用号名下。"),
             ("ecg_heart", "做一次诊断", "点右上角第二个图标，看看是哪一环慢。"), ("receipt_long", "查一条请求", "往下滑到「最近请求」，点开一条看 token 明细。"),
             ("person_add", "加个账号", "点右上角最后一个图标，选账号 3，起个名字保存。")]
    lis = "".join(f"<li>{_icon(i)}<div><b>{_esc(a)}</b><p>{_esc(b)}</p></div></li>" for i, a, b in items)
    return (f'<div id="ca-try" class="ca-try"><h2>别光看图，直接点</h2><p class="ca-lead">这就是插件的真实界面，换上了虚构的数据。随便点，不会碰到任何真账号。</p><ul>{lis}</ul></div>')


def _privacy():
    items = [("lock", "密钥加密保存", "管理密钥存在 Orca 的加密存储里，只发给本机对应账号的端口。"), ("block", "被拒绝就停", "网关说密钥不对，插件不会拿它再试，免得触发封禁。"),
             ("filter_alt", "记录先去掉隐私", "密钥、邮箱、IP 和响应头全部丢掉，只留模型、耗时、token 和状态码。"), ("visibility_off", "测速不看内容", "只数数量和时间，对话写了什么一概不存。")]
    cells = "".join(f"<div>{_icon(i)}<h3>{_esc(a)}</h3><p>{_esc(b)}</p></div>" for i, a, b in items)
    return f'<section class="ca-card ca-priv"><div class="ca-priv-t"><h2>只在你的电脑上转</h2><p class="ca-lead">插件只连接本机，不经过 rako.im，我们看不到你的账号和用量。</p></div><div class="ca-priv-g">{cells}</div></section>'


def _needs():
    cells = "".join(f"<div><b>{_esc(a)}</b><p>{_esc(b)}</p></div>" for a, b in NEEDS)
    return f'<h3 class="ca-needs-h">开始前，先确认这三样</h3><section class="ca-needs">{cells}</section>'


def _asks_you():
    return '<ol class="ca-you">' + "".join(f"<li><i>{n}</i><div><b>{_esc(a)}</b><p>{_esc(b)}</p></div></li>" for n, (a, b) in enumerate(ASKS_YOU, 1)) + "</ol>"


def _shot_files():
    return tuple((SHOTS / f"{n}.webp").stat().st_mtime_ns for n in SHOT_NAMES)


def render():
    st.html(ASSETS / "claude_accounts.css")
    i = info()
    zip_name, zip_data = build_zip(_stamp())

    def download(label, key):
        st.download_button(label, zip_data, file_name=zip_name, mime="application/zip", type="primary", icon=":material/download:", key=key, width="content", on_click="ignore")

    # 带 SVG 的几段用 st.markdown：st.html 会把 SVG 整段删掉
    with st.container(key="ca-page"):
        with st.container(key="ca-hero"):
            st.markdown(_dome(), unsafe_allow_html=True)
            st.html(f'<div class="ca-badge">{_icon("extension")}Orca 插件 · 浣客出品</div>')
            st.title(NAME, anchor=False)
            st.html('<div class="ca-slogan">几个 Claude 账号<span class="ca-hang">，</span><br>一块面板看清楚</div>'
                    '<p class="ca-sub">额度还剩多少、现在该用哪个、是慢还是断了，抬眼就知道。</p>')
            with st.container(horizontal=True, horizontal_alignment="center", key="ca-cta"):
                download("免费下载", "ca-download")
                st.html('<a class="ca-btn2" href="#ca-try" target="_self">先试一下</a>', width="content")
            st.html(f'<p class="ca-meta">v{_esc(i["version"])} · {_esc(i["date"])} 更新 · ZIP {len(zip_data) / 1024:.0f} KB · Windows · 需要 Orca 和自己的 CLIProxyAPI 网关</p>')
            st.html(_window())
        st.html(_asks())
        st.markdown(_quota(), unsafe_allow_html=True)
        st.markdown(_switch(), unsafe_allow_html=True)
        st.html(_bento())
        with st.container(key="ca-demo"):
            st.html(_tries())
            st.iframe(_demo((SHOTS / "demo.html").stat().st_mtime_ns), height=720)
        st.html(_privacy())
        st.html('<div id="ca-install"></div>' + _h2("安装，交给 AI", "复制这段话发给它，下载、配置、启动都由它来做"))
        with st.container(key="ca-ai"):
            st.html(notice_html("ca-prompt", PROMPT, "复制安装指令"), unsafe_allow_javascript=True)
            st.html(_asks_you())
        st.html(_needs())
        with st.container(key="ca-manual"), st.expander("不用 AI，自己动手装"):
            with st.container(key="ca-steps"):
                for n, (title, text, code, lang) in enumerate(STEPS, 1):
                    with st.container(key=f"ca-step-{n}"):
                        st.html(f'<div class="ca-step"><i>{n}</i><div><h3>{_esc(title)}</h3><p>{_esc(text)}</p></div></div>')
                        if code:
                            st.code(code, language=lang)
        st.html(_h2("常见问题"))
        with st.container(key="ca-faq"):
            for q, a in FAQ:
                with st.expander(q):
                    st.write(a)
        with st.container(key="ca-end"):
            st.html('<div class="ca-mascot ca-mascot-l"></div><div class="ca-end-t">账号再多，也不用记</div>')
            download(f"免费下载 {NAME}", "ca-download-2")
        st.html('<p class="ca-note">MIT 许可。界面改编自 GPTSWAG 的 cloud-cat-quota，许可证在压缩包里。<br>非官方插件，与 Anthropic、Orca 没有关系。页面里的账号和数字都是示例。</p>')
        st.html(_shots_css(_shot_files()))  # 截图最后发：先看到文字，图随后补上

"""「快下图」宣传页（/kuaixiatu，2026-12-24 用户要求）：安踏网盘图片下载软件（Windows / Mac 桌面软件），入口在导航「浣客软件库」下拉菜单的「独立软件」一组。

它不是 Figma 插件，所以不进 mod_figma.PLUGINS（那边的清单、安装步骤、登录都是按 Figma 写的），单独一个模块。
- 源码仓库是私有的，安装包也是按用户自己的团队配好的，还没有给外人用的版本，所以这里不放安装包和源码链接，主按钮是「联系获取」。
- 录屏和三张截图都是软件的真实界面，喂的是虚构的商品图和货号（商品图是代码画的），由软件仓库 promo/ 里的脚本拍，不要手改。
- 录屏和图片走 Streamlit 的媒体服务（_media），不转 data URI：视频要能按段读取，图片可以并行、按需加载。
样式在 assets/kuaixiatu.css，只用变量，深浅两套。
"""
import html
from pathlib import Path

import streamlit as st
from streamlit import runtime

from modules import mod_ai

ASSETS = Path(__file__).resolve().parent.parent / "assets"
FILES = ASSETS / "kuaixiatu"
NAME = "快下图"
URL = "kuaixiatu"
VERSION = "5.0.0"
DATE = "2026-12-24"
LINK = "box.anta.com/link/…"  # 示意图里的链接只写到这里，不放任何真实分享链接

# 商品图 p01～p20 在宽 320 时的高度：先占好位置，图到了不会把版面顶开（test_kuaixiatu 会和文件核对）
HEIGHTS = (427, 320, 240, 427, 320, 240, 427, 427, 320, 240, 427, 180, 320, 427, 320, 320, 320, 240, 427, 427)
# 首屏四列各放哪几张：左右两边各两列，相邻的颜色错开
RAIN = ((1, 6, 9, 16, 3), (5, 7, 18, 14, 10), (2, 13, 15, 11, 12), (4, 17, 19, 8, 20))

ASKS = [
    ("一张张存，太慢", "整个分享一次下完，4 张同时进行。哪张下好了，马上就能看。"),
    ("断一次，从头来", "停了、断网了、软件关了，都不用重来。再点一次，只补没下完的。"),
    ("上次那批，放哪了", "每一批都留着封面和备注，搜个名字就找到，点开就是图。"),
]

# (名称, 一句话, 说明, 截图, 截图的文字说明)；顺序和软件顶部的切换一致
TABS = [
    ("网盘下载", "贴链接，整批下", "图片一张张铺开。点选几张，直接复制、打开，或者只把这几张重新下一遍。", "shot-pan", "网盘下载：左边是下载记录，右边是这一批的图片，选中了两张"),
    ("iPIM 产品图", "只有货号，也能下", "贴一列货号，PNG 产品图按货号分好文件夹。一样的图只留一张，没找到的货号标成红色。", "shot-ipim", "iPIM 产品图：左边贴了五个货号，右边是其中一个货号的六张图"),
    ("找相似图", "手里有一张，找出像它的", "先比缩略图，按像不像排好。要哪张，再下哪张的原图。", "shot-similar", "找相似图：左边是参考图，右边是按相似度排好的十一张图"),
]

NEEDS = [
    ("Windows 或 Mac", "Windows 10、11；Mac 要 Apple 芯片、macOS 11 以上"),
    ("网盘的分享链接", "box.anta.com 的分享链接，加上提取码"),
    ("iPIM 账号", "只有按货号下图时才用，先在 Chrome 里登录一次"),
]

FAQ = [
    ("支持哪些链接？", "安踏网盘（box.anta.com）的分享链接，要有提取码。其他网盘不支持。"),
    ("会下载哪些文件？", "只下 JPG、JPEG 和 PNG。名字里带 CMYK 的文件夹是印刷用的，会跳过。同一个最外层文件夹里，同名的只留一张。"),
    ("下到一半关掉了怎么办？", "已经下好的都在。打开软件，在那条记录上点「重新下载」，会从断开的地方接着下，已有的图不会再下一遍。"),
    ("会覆盖我以前下的图吗？", "不会。每次下载都放进按时间命名的新文件夹。只有选中图片再点「重新下载」才会覆盖那几张，而且会先问一句。"),
    ("iPIM 要在软件里输密码吗？", "不用。先在 Chrome 里登录 iPIM，软件从本机读取登录状态。也可以自己粘贴凭证。"),
    ("找相似图准吗？", "它比的是缩略图的轮廓、颜色和明暗，适合找同一款商品的其他角度和颜色。70 分以上才会列出来，最后还是要自己看一眼。"),
    ("这是安踏的官方软件吗？", "不是。它由浣客制作，与安踏、iPIM 没有关系。请只下载你有权使用的图片。"),
]


def _esc(text):
    return html.escape(str(text))


def _icon(name):
    return f'<span class="kx-ms" aria-hidden="true">{_esc(name)}</span>'


def _media(name):
    """素材的网址。走 Streamlit 的媒体服务：支持按段读取（iPhone 播放视频必须要），内容变了网址就变，不会读到旧的"""
    if not runtime.exists():
        return ""
    kind = {"webp": "image/webp", "mp4": "video/mp4"}[name.rsplit(".", 1)[1]]
    return runtime.get_instance().media_file_mgr.add(str(FILES / name), kind, f"kx-{name}")


def _pic(n, cls=""):
    """第 n 张商品图，只作装饰和示意，不念给读屏软件"""
    return f'<img{f" class={chr(34)}{cls}{chr(34)}" if cls else ""} src="{_media(f"p{n:02d}.webp")}" width="320" height="{HEIGHTS[n - 1]}" alt="" decoding="async">'


def _h2(text, sub="", anchor=""):
    return f'<div class="kx-h2"{f" id={chr(34)}{anchor}{chr(34)}" if anchor else ""}><h2>{text}</h2>{f"<p>{_esc(sub)}</p>" if sub else ""}</div>'


# ---------- 首屏 ----------

def _rain():
    """标题两边往下流的商品图，流进下面的窗口。每列放两遍，正好挪一遍的高度就接上了"""
    cols = "".join('<div class="kx-col"><div>' + "".join(_pic(n) for n in col) * 2 + "</div></div>" for col in RAIN)
    return f'<div class="kx-rain" aria-hidden="true">{cols}</div>'


def _window(body, cls=""):
    return f'<div class="kx-win {cls}"><div class="kx-bar" aria-hidden="true"><i></i><i></i><i></i></div><div class="kx-screen"><div class="kx-zoom">{body}</div></div></div>'


# 不能只靠 autoplay：网慢时元素在插进页面之前会被浏览器当成「已暂停」，之后一直停在第一帧。
# 所以看得见就主动播，滚出画面就停（省电）。这段必须用 st.html(..., unsafe_allow_javascript=True)
PLAY = """<script>
(() => {
  const v = document.querySelector(".kx-film video");
  if (v) new IntersectionObserver((seen) => { seen.at(-1).isIntersecting ? v.play().catch(() => {}) : v.pause(); }).observe(v);
})();
</script>"""


def _film():
    """软件录屏，静音循环。背景先放第一帧；系统开了「减少动态效果」时不加载视频，停在下到一半的那一帧。
    自己写 video 标签而不用 st.video：后者没有 playsinline，iPhone 上不会自动播放。"""
    look = f"--first:url({_media('film-first.webp')});--busy:url({_media('film-busy.webp')})"
    return _window(f'<div class="kx-film" style="{look}" role="img" aria-label="软件录屏：贴入两个分享链接，点下载，28 张图片陆续出现">'
                   f'<video autoplay muted loop playsinline disablepictureinpicture tabindex="-1" aria-hidden="true">'
                   f'<source src="{_media("film.mp4")}" type="video/mp4" media="(prefers-reduced-motion: no-preference)"></video></div>', "kx-hero-win")


# ---------- 各段 ----------

def _asks():
    return '<section class="kx-asks">' + "".join(f"<div><h3>{_esc(a)}</h3><p>{_esc(b)}</p></div>" for a, b in ASKS) + "</section>"


def _paste():
    """一段聊天记录贴进来，认出三个链接。下面那张卡照软件输入卡片的样子画"""
    line = lambda name, code: f'<p><b>【{name}】</b><u>{LINK}</u>{f" 提取码：<mark>{code}</mark>" if code else ""}</p>'
    chat = (f'<div class="kx-chat"><p>冬季新品的图传好了，辛苦今天下一下～</p>{line("冬季新品 主图", "1111")}{line("滑雪配件 白底图", "")}{line("跑步系列 详情页", "1111")}</div>')
    row = lambda name, code, note="": (f'<li><b>{name}</b>{f"<em>{note}</em>" if note else ""}<span>提取码</span>'
                                       + (f"<i>{code}</i>" if code else '<i class="kx-blank"></i>') + _icon("close") + "</li>")
    card = (f'<div class="kx-links"><ul>{row("冬季新品 主图", "1111")}{row("滑雪配件 白底图", "")}{row("跑步系列 详情页", "1111", "昨天下载过")}</ul>'
            f'<div class="kx-links-b"><span>选项{_icon("expand_more")}</span><em>请填写提取码</em><b>下载</b></div></div>')
    items = [("几个链接一起下", "排好队，下完一个接着下一个。"), ("少了提取码会说", "留出空格等你填，不会闷头失败。"), ("下过的会提醒", "写明哪天下载过，免得稀里糊涂再来一份。")]
    lis = "".join(f"<li><b>{_esc(a)}</b><p>{_esc(b)}</p></li>" for a, b in items)
    return (f'<section class="kx-row"><div class="kx-row-t"><h2>整段粘进去<span class="kx-hang">，</span><br>链接自己会认</h2>'
            f'<p class="kx-lead">聊天里收到的一大段，不用挑，连字带链接整段贴。名称和提取码会自己对上。</p><ul>{lis}</ul></div>'
            f'<div class="kx-card kx-paste" role="img" aria-label="一段带三个分享链接的聊天记录，粘贴后变成三行：名称和提取码都已填好，缺提取码的留着空格">'
            f'{chat}<div class="kx-keys"><kbd>Ctrl</kbd><kbd>V</kbd></div>{card}</div></section>')


def _tabs():
    """三个功能的真实截图，纯 CSS 单选框切换。截图左上角的切换按钮上也盖了一层 label，点图里的按钮一样能换"""
    radios = "".join(f'<input class="kx-r kx-r{i}" type="radio" name="kx-tab" id="kx-t{i}"{" checked" if i == 0 else ""} aria-label="{_esc(t[0])}">' for i, t in enumerate(TABS))
    heads = "".join(f'<label class="kx-l{i}" for="kx-t{i}"><b>{_esc(t[0])}</b><span>{_esc(t[1])}</span></label>' for i, t in enumerate(TABS))
    shots = "".join(f'<img class="kx-s{i}" src="{_media(t[3] + ".webp")}" width="2240" height="1400" alt="{_esc(t[4])}" loading="lazy" decoding="async">' for i, t in enumerate(TABS))
    spots = "".join(f'<label class="kx-spot kx-spot{i}" for="kx-t{i}" aria-hidden="true"></label>' for i in range(3))
    notes = "".join(f'<p class="kx-n{i}">{_esc(t[2])}</p>' for i, t in enumerate(TABS))
    return (f'<div class="kx-h2" id="kx-try"><h2>三件事<span class="kx-snug">，</span>一个窗口</h2></div><section class="kx-tabs">{radios}<div class="kx-seg">{heads}</div>'
            f'{_window(f"<div class={chr(34)}kx-shots{chr(34)}>{shots}{spots}</div>")}<div class="kx-notes">{notes}</div></section>')


def _record(n, name, sub="", right="", tone="", cls=""):
    """照软件里的一条下载记录画：封面、名称、备注，右边是张数或状态"""
    return (f'<li{f" class={chr(34)}{cls}{chr(34)}" if cls else ""}>{_pic(n)}<div><b>{_esc(name)}</b>{f"<span>{_esc(sub)}</span>" if sub else ""}</div>'
            f'{f"<em{f" class=kx-{tone}" if tone else ""}>{right}</em>" if right else ""}</li>')


def _resume():
    """28 张断在第 17 张：下好的 17 张不动，接着补剩下的 11 张。计数和进度条跟着一格一格走"""
    first = "".join(_pic(n) for n in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14))
    second = "".join(_pic(n) for n in (15, 16, 17, 18, 19, 20, 5, 1, 6, 4, 13, 7, 2, 12))
    count = "".join(f"<i>{n} / 28</i>" for n in range(17, 29))
    return (f'<div class="kx-card kx-b-resume"><h3>断了，接着下</h3><p>下好的都留着，下到一半的那张也从断开的地方续上。</p>'
            f'<div class="kx-tiles" role="img" aria-label="28 张图断在第 17 张，再点一次只补剩下的 11 张"><div>{first}</div><div class="kx-tiles-2">{"<i></i>" * 14}<div>{second}</div><u></u></div></div>'
            f'<ul class="kx-list"><li>{_pic(1)}<div><b>冬季新品 主图</b><s><i></i></s></div><em class="kx-odo"><span>{count}</span></em></li></ul></div>')


def _same():
    row = lambda n, name, where, keep: (f'<li{" class=on" if keep else ""}>{_pic(n)}<div><b>{name}</b><span>{where}</span></div>{_icon("check") if keep else ""}</li>')
    return ('<div class="kx-card kx-b-same"><h3>同名的，只留一张</h3><p>JPG 和 PNG 各一份、RGB 文件夹里又一份？只下最合适的那份。</p><ul class="kx-list">'
            + row(4, "K2604SH03-BU_01.jpg", "RGB", True) + row(4, "K2604SH03-BU_01.jpg", "精修", False) + row(4, "K2604SH03-BU_01.png", "精修", False) + "</ul></div>")


def _small():
    return ('<div class="kx-card kx-b-small"><h3>太大的，自动压小</h3><p>超过 10 MB 的 JPG 压到 10 MB 以内，颜色配置和拍摄信息都留着。</p>'
            '<div class="kx-size" role="img" aria-label="示例：18.6 MB 的原图压到 9.7 MB"><div><i style="--w:93%"></i><b>18.6 MB</b></div><div class="on"><i style="--w:48.5%"></i><b>9.7 MB</b></div><u><span>10 MB</span></u></div></div>')


def _folder():
    row = lambda icon, name, right, cls="": f'<li{f" class={cls}" if cls else ""}>{_icon(icon)}<b>{name}</b><span>{right}</span></li>'
    return ('<div class="kx-card kx-b-folder"><div><h3>只要其中一个文件夹</h3><p>填上名字，其他的都不下。记不清名字，点「查找」搜一下。印刷用的 CMYK 会自动跳过。</p></div>'
            '<ul class="kx-tree">' + row("folder_open", "冬季新品", "", "top") + row("folder", "主图", "412 张") + row("folder", "白底图", "86 张", "on") + row("folder", "详情页", "240 张")
            + row("folder", "CMYK", "跳过") + "</ul></div>")


def _share():
    return (f'<div class="kx-card kx-b-share"><h3>同事下过的，你也找得到</h3><p>下载记录可以放在共享盘上，整个团队用同一份。搜一下，直接打开那批图。</p>'
            f'<div class="kx-side"><div class="kx-search">{_icon("search")}羽绒服</div><h6>昨天</h6><ul class="kx-list">{_record(16, "羽绒服 全色", "等修图", "18")}</ul>'
            f'<h6>12月18日</h6><ul class="kx-list">{_record(19, "羽绒服 模特图", "1 月上新", "64")}{_record(11, "羽绒服 白底图", "", "32")}</ul></div></div>')


def _fail():
    return (f'<div class="kx-card kx-b-fail"><h3>没下来的，会标出来</h3><p>哪一批、为什么，就写在那一行。改好提取码，点一下重试。</p>'
            f'<div class="kx-side"><h6>今天</h6><ul class="kx-list">{_record(3, "滑雪配件 白底图", "请检查提取码是否正确", "失败", "bad", "on")}{_record(1, "冬季新品 主图", "首页轮播", "28")}'
            f'{_record(18, "跑步系列 详情页", "详情页用", "失败 2", "bad")}</ul><div class="kx-acts"><span>重试</span><span>修改</span><span>移除</span></div></div></div>')


def _bento():
    return _h2('几百张图<span class="kx-snug">，</span>也不用盯着') + f'<section class="kx-bento">{_resume()}{_same()}{_small()}{_folder()}{_share()}{_fail()}</section>'


def _privacy():
    items = [("download", "直接下到本机", "从网盘到你的电脑，不经过 rako.im，我们看不到你下了什么。"), ("key", "登录留在本机", "iPIM 的登录凭证只存在你这台电脑上。"),
             ("visibility_off", "不碰密码", "只读 iPIM 这一个网站的登录状态，不读密码和 Cookie。"), ("delete", "删记录，不删图", "清掉下载记录，文件夹里的图片原样留着。")]
    cells = "".join(f"<div>{_icon(i)}<h3>{_esc(a)}</h3><p>{_esc(b)}</p></div>" for i, a, b in items)
    return (f'<section class="kx-card kx-priv"><div><h2>图只进<br>你的电脑</h2><p class="kx-lead">软件只连接安踏网盘和 iPIM，没有中转。</p></div><div class="kx-priv-g">{cells}</div></section>')


def _needs():
    cells = "".join(f"<div><b>{_esc(a)}</b><p>{_esc(b)}</p></div>" for a, b in NEEDS)
    return _h2("怎么用上", "先看看这三样有没有", "kx-get") + f'<section class="kx-needs">{cells}</section>'


def _shelf():
    """收尾：首屏往下流的图，到这里已经排得整整齐齐"""
    return '<div class="kx-shelf" aria-hidden="true">' + "".join(_pic(n) for n in (9, 5, 16, 2, 1, 7, 4, 15, 19, 13, 20)) + "</div>"


def render():
    st.html(ASSETS / "kuaixiatu.css")
    with st.container(key="kx-page"):
        with st.container(key="kx-hero"):
            st.html(_rain())
            st.html(f'<div class="kx-badge">{_icon("desktop_windows")}桌面软件 · 浣客出品</div>')
            st.title(NAME, anchor=False)
            st.html('<div class="kx-slogan">链接一贴<span class="kx-hang">，</span><br>图就到齐</div>'
                    '<p class="kx-sub">安踏网盘分享的图片，整批下到电脑里。断了能接着下，下好一张就能看一张。</p>'
                    '<div class="kx-cta"><a class="kx-btn" href="#kx-get" target="_self">联系获取</a><a class="kx-btn kx-btn-2" href="#kx-try" target="_self">看看界面</a></div>'
                    f'<p class="kx-meta">v{VERSION} · {DATE} 更新<i> · </i><span>Windows、Mac（Apple 芯片）</span></p>')
            st.html(_film() + PLAY, unsafe_allow_javascript=True)
        st.html(_asks())
        st.html(_paste())
        st.html(_tabs())
        st.html(_bento())
        st.html(_privacy())
        st.html(_needs())
        with st.container(key="kx-contact"):
            st.html(f'<div class="kx-contact-t"><h3>想用，打个招呼</h3><p>加微信或者打电话，说一声「{NAME}」。</p></div>')
            with st.container(key="kx-contact-c"):
                st.html(f'<div class="kx-phone">{mod_ai.PHONE_HTML}</div>')
                st.html(mod_ai.copy_box_html("kx-wechat", mod_ai.PHONE, "微信"), unsafe_allow_javascript=True)
                st.html(f'<a class="kx-btn kx-btn-2" href="tel:{mod_ai.PHONE}">拨打电话</a>')
        st.html(_h2("常见问题"))
        with st.container(key="kx-faq"):
            for q, a in FAQ:
                with st.expander(q):
                    st.write(a)
        with st.container(key="kx-end"):
            st.html('<div class="kx-end-t">下图交给它<span class="kx-hang">，</span><br>你接着做图</div><a class="kx-btn" href="#kx-get" target="_self">联系获取</a>')
            st.html(_shelf())
        st.html('<p class="kx-note">由浣客制作，不是安踏或 iPIM 的官方软件。<br>页面里的商品、货号和数字都是示例。</p>')

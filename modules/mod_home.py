"""首页：分屏滚动介绍各工具，背景为随滚动变化的粒子画布（第一屏为 AI 服务，第二屏为浣熊 Logo）（assets/particles.js）。"""
from pathlib import Path

import streamlit as st

ASSETS = Path(__file__).resolve().parent.parent / "assets"
WORK_URL = "https://work.rako.im"  # 工作台（独立站点），导航「Rako 工作台」和首页第二屏按钮共用；所有人可见，使用要邀请码

# (跳转的页面标题或网址, 首页上的名字, 一句话说明)；按顶部导航排序（用户要求），第一屏 AI 服务、第二屏网站标题不动。
# 每一屏对应一个粒子形态（assets/particles.js 的 POINTS / VIEWS，顺序要一致）：
# 对话气泡 /（浣熊 Logo）/ 雷达 / 图片 / 球体 / 圆环 / 拼图 / 卡片 / 网格 / 字形 / 柱状图
# 不放的导航项：账号、电脑开关（只限站长）、VPN 订阅（凭口令）
SECTIONS = [
    ("AI 服务", "AI 服务", "AI 生图、智能扩图，Claude / ChatGPT 配置，一站搞定。"),  # 第一屏小字是全站 slogan（用户要求）
    ("Claude 检测", "Claude / ChatGPT 检测", "Claude、ChatGPT 网络环境与分流，打开就自检。"),
    ("素材生成", "浣客生图", "素材生成、一键抠图、图层拆分、高清放大，一站出图。"),
    ("图片压缩", "图片压缩", "批量压缩图片与 ZIP，保留目录结构。"),
    ("智能扩图", "智能扩图", "AI 扩展图片背景，一次生成多张。"),
    ("浣客·图层搬家", "Figma 插件", "图层搬家、妙笔排图、表格转稿、切图命名，四款插件免费下载。"),
    ("https://rako.im/cv", "作品集", "设计作品与项目经历，一页看全。"),
    ("表格转化", "表格转化", "上传运营 Excel，自动生成标准清单。"),
    ("品牌字体", "品牌字体", "Helvetica Neue 与 NowText，一键下载。"),
    ("数据统计", "数据统计", "浣客生图、压缩、表格的使用数据，按日追溯。"),
]

# 首页上显示的名字与页面标题不同的（用户要求）；:rainbow 只是把「AI」单独包起来，流光效果在 home.css
DISPLAY = {"AI 服务": "浣客 :rainbow[AI]"}  # 不带「服务」两个字（用户要求，2026-12-03）

# 每屏按钮的文字，按首页上的名字取（ui-ux-pro-max：按钮写清去处，不要都叫「打开」）；没写的用「打开」
CTA = {
    "AI 服务": "了解 AI 服务",
    "Claude / ChatGPT 检测": "开始检测",
    "浣客生图": "开始出图",
    "图片压缩": "压缩图片",
    "智能扩图": "开始扩图",
    "Figma 插件": "查看插件",
    "作品集": "查看作品集",
    "表格转化": "开始转化",
    "品牌字体": "查看字体",
    "数据统计": "查看数据",
}
TRIAL = ("素材生成", "免费试用生图")  # 第一屏的次按钮（用户要求，2026-12-23）：访客本来就能免费体验一次（modules/trial.py）


def _section(i, section, pages):
    target, title, desc = section
    with st.container(key=f"home-sec-{i}"):
        st.header(DISPLAY.get(title, title), anchor=False)
        st.write(desc)
        # 网址（作品集是 nginx 的静态页）在新标签页打开
        link = lambda: st.page_link(target if target.startswith("https://") else pages[target], label=CTA.get(title, "打开"), icon=":material/arrow_forward:")
        if i:
            link()
        else:  # 第一屏两个按钮并排，窄到放不下才换行；静态首屏 assets/splash.html 里有同样两个，要一起改
            with st.container(key="home-cta", horizontal=True):
                link()
                st.page_link(pages[TRIAL[0]], label=TRIAL[1], icon=":material/arrow_forward:")


def render_ui(pages):
    """pages: {页面标题: st.Page}，用于跳转链接。"""
    st.html(ASSETS / "home.css")

    # 第一屏是 SECTIONS[0]（AI 服务），第二屏是网站标题，之后依次是其他工具
    _section(0, SECTIONS[0], pages)
    with st.container(key="home-sec-1"):
        st.title("Rako 工作台", anchor=False)
        st.write("设计与运营的自动化工具。")
        st.page_link(WORK_URL, label="开始使用", icon=":material/arrow_forward:")
    for i, section in enumerate(SECTIONS[1:], start=2):
        _section(i, section, pages)

    js = (ASSETS / "particles.js").read_text(encoding="utf-8")
    st.html(f"<script>{js}</script>", unsafe_allow_javascript=True)

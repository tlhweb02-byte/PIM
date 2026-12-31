from pathlib import Path

import streamlit as st

from modules import auth, carry, expand_api, trial, mod_home, mod_07_excel, mod_05_compress, mod_fonts, mod_stats, mod_pc, mod_gen_log, mod_vpn, mod_ai, mod_claude, mod_gpt, mod_split, mod_figma, mod_kuaixiatu, mod_claude_accounts, users_sheet, site_footer
from modules.baozun_expand import app as mod_baozun_expand
from modules.baozun_dam import app as mod_baozun_dam
from modules.baozun_dam import tools as mod_dam_tools
from tools import brand_frontend

st.set_page_config(page_title="Rako 工作台", page_icon="assets/logo.svg", layout="wide")
st.logo("assets/logo-wide.svg", size="large")
st.html(Path(__file__).parent / "assets" / "motion.css")
st.html(Path(__file__).parent / "assets" / "glass.css")  # 液态玻璃：导航、下拉菜单、弹窗、首页按钮（折射滤镜由 assets/glass.js 计算）
st.html(Path(__file__).parent / "assets" / "layout.css")  # 全站布局：参考线、页边距、页顶留白、标题层级、点击区（Apple HIG 的 Layout）
site_footer.style()  # 页脚样式放在页面最前面常驻：切换页面时不会被清掉，过期的旧页脚才能被隐藏（assets/footer.css）

users_sheet.start()  # 后台把注册用户同步到 Google 表格；没配置表格 ID 时什么也不做
expand_api.start(mod_baozun_expand.get_api, mod_baozun_dam.get_dam_api)  # 智能扩图对外接口 127.0.0.1:8503（给 AI 用，见 modules/expand_api.py）

# 登录 / 退出时把令牌写进浏览器 Cookie
auth.sync_cookie()
user = auth.current_user()

# 未登录的访客可以浏览首页、每项工具免费体验一次（modules/trial.py）；
# 品牌字体、数据统计、账号仍要登录：保留原网址，登录后直接进入
# /vpn 不需要网站账号，只凭口令进入；没有配置口令时仍然要登录，避免内容公开
if user:
  # 有人登录网站后就在后台预热宝尊 DAM（换凭据、保持连接），不等到打开素材生成页才现场登录
  mod_baozun_dam.get_dam_api()
else:
  trial.sync_cookie()


def members_only(render):
  return render if user else auth.render_login


# 每个页面有独立网址，可直接访问，例如 /compress
excel = st.Page(mod_07_excel.render_ui, title="表格转化", icon=":material/table:", url_path="excel")
compress = st.Page(mod_05_compress.render_ui, title="图片压缩", icon=":material/compress:", url_path="compress")
expand = st.Page(mod_baozun_expand.render_ui, title="智能扩图", icon=":material/expand_content:", url_path="expand")
dam = st.Page(mod_baozun_dam.render_ui, title="素材生成", icon=":material/image:", url_path="dam")
# 宝尊 DAM 的图像处理工具：都扣宝尊额度，只给登录用户
cutout = st.Page(members_only(mod_dam_tools.render_cutout), title="一键抠图", icon=":material/content_cut:", url_path="cutout")
layer_split = st.Page(members_only(mod_dam_tools.render_layers), title="图层拆分", icon=":material/layers:", url_path="layers")
upscale = st.Page(members_only(mod_dam_tools.render_upscale), title="高清放大", icon=":material/zoom_in:", url_path="upscale")
carry.register({"cutout": cutout, "upscale": upscale, "expand": expand})  # 素材生成的结果可以直接送去这几页接着改
# Figma 插件介绍和下载页是公开页，不需要登录；收在导航「浣客软件库」下拉菜单的「Figma 插件」一组
figma_psd = st.Page(mod_figma.render_psd, title=mod_figma.PLUGINS["figma2psd"]["nav"], icon=":material/drive_file_move:", url_path="figma")
figma_product = st.Page(mod_figma.render_product, title=mod_figma.PLUGINS["product-image"]["nav"], icon=":material/grid_view:", url_path="figma-product")
figma_table = st.Page(mod_figma.render_table, title=mod_figma.PLUGINS["table-to-figma"]["nav"], icon=":material/table_view:", url_path="figma-table")
figma_slice = st.Page(mod_figma.render_slice, title=mod_figma.PLUGINS["slice-naming"]["nav"], icon=":material/label:", url_path="figma-slice")
# 桌面软件（安踏网盘图片下载），不是 Figma 插件；在「浣客软件库」菜单的「独立软件」一组
kuaixiatu = st.Page(mod_kuaixiatu.render, title=mod_kuaixiatu.NAME, icon=":material/download:", url_path=mod_kuaixiatu.URL)
# Orca 插件，不是 Figma 插件；在「浣客软件库」菜单的「Orca 插件」一组
claude_accounts = st.Page(mod_claude_accounts.render, title=mod_claude_accounts.NAME, icon=":material/switch_account:", url_path=mod_claude_accounts.URL)
fonts = st.Page(members_only(mod_fonts.render_ui), title="品牌字体", icon=":material/text_fields:", url_path="fonts")
stats = st.Page(members_only(mod_stats.render_ui), title="数据统计", icon=":material/bar_chart:", url_path="stats")
# 电脑开关只给站长用：站长在「更多」里能看到；未登录访问 /pc 只显示登录页；其他账号没有这个页面
is_owner = bool(user) and user["username"] == mod_pc.OWNER
pc = st.Page(mod_pc.render_ui if is_owner else auth.render_login, title="电脑开关", icon=":material/power_settings_new:",
             url_path="pc", visibility="visible" if is_owner else "hidden")
# 生图记录（所有人的图和描述）同样只给站长用，规则与电脑开关一致
gen_log = st.Page(mod_gen_log.render_ui if is_owner else auth.render_login, title="生图记录", icon=":material/gallery_thumbnail:",
                  url_path="gen-log", visibility="visible" if is_owner else "hidden")
vpn_render = mod_vpn.render_ui if mod_vpn.is_public() else members_only(mod_vpn.render_ui)
vpn = st.Page(vpn_render, title="VPN 订阅", icon=":material/key:", url_path="vpn")

# AI 服务是对外的介绍页，不需要登录
ai = st.Page(mod_ai.render_ui, title="AI 服务", icon=":material/auto_awesome:", url_path="ai")
# 检测类页面全部在访客浏览器里完成，不需要登录；网址区分大小写，小写 /claude 也能打开同一页
claude = st.Page(mod_claude.render_ui, title="Claude 检测", icon=":material/network_check:", url_path="Claude")
claude_lower = st.Page(mod_claude.render_ui, title="Claude 检测", icon=":material/network_check:", url_path="claude", visibility="hidden")
gpt = st.Page(mod_gpt.render_ui, title="ChatGPT 检测", icon=":material/network_ping:", url_path="gpt")
split = st.Page(mod_split.render_ui, title="分流测试", icon=":material/alt_route:", url_path="split")
# 站外网址，点了在新标签页打开（地址直接写在这里会和 mod_ai 重复，统一用它的常量）
fingerprint = st.Page(mod_ai.FINGERPRINT_URL, title="模型指纹检测", icon=":material/fingerprint:")
arena = st.Page(mod_ai.ARENA_URL, title="Agent 编程榜", icon=":material/trophy:")
# 作品集是 nginx 直接提供的静态页，不是 Streamlit 页面，只能放完整网址跳转；入口所有人可见（用户要求）
cv = st.Page("https://rako.im/cv", title="作品集", icon=":material/badge:")

# 工作台是独立站点（work.rako.im，有自己的登录），新标签页打开；放在首页右边（用户要求，2026-12-22）
# 所有人可见，包括未登录的访客（用户要求，2026-12-23 晚，当天曾改成只给站长看）；能不能用由工作台自己的登录页把关
work = st.Page(mod_home.WORK_URL, title="Rako 工作台", icon=":material/space_dashboard:")


def home():
  st.set_page_config(page_title=brand_frontend.HOME_TITLE)  # 只有首页用带关键词的标题
  mod_home.render_ui({p.title: p for p in (ai, dam, figma_psd, excel)})


account = (st.Page(auth.render_account, title=user["username"], icon=":material/account_circle:", url_path="account")
           if user else st.Page(auth.render_login, title="登录 / 注册", icon=":material/login:", url_path="account"))

main = [st.Page(home, title="首页", icon=":material/home:", url_path="home", default=True), work, excel, account]  # 表格转化放顶层、作品集收进「更多」（2026-12-16 用户要求对调）
services = [ai, claude, claude_lower, gpt, split, fingerprint, arena]  # AI 服务和检测类页面：收进「更多」最前面（2026-12-23 用户要求，原来是单独的「AI 服务」下拉菜单）
create = [expand, dam, cutout, layer_split, upscale, compress]  # 「浣客生图」下拉菜单（智能扩图排第一，用户要求）：鼠标移上去展开、点一下进素材生成（assets/nav.js），位置由 motion.css 调整
plugins = [figma_psd, figma_product, figma_table, figma_slice, claude_accounts, kuaixiatu]  # 「浣客软件库」下拉菜单（2026-12-24 用户要求，原来叫「Figma 插件」）：悬停展开，点按钮保持展开（没有自己的页面）；按 Figma 插件、Orca 插件、独立软件分组，组名和 logo 在 motion.css，改顺序要同步
more = [*services, cv, fonts, stats, *([gen_log, pc] if is_owner or not user else []), vpn]  # 收进「更多」下拉菜单
# 导航图标统一用线性（描边）风格、互不重复（用户要求）：不要用 hd、font_download 这类实心字块图标
st.navigation({"": main, ":material/photo_library: 浣客生图": create, ":material/extension: 浣客软件库": plugins, ":material/apps: 更多": more}, position="top").run()
site_footer.render()  # 全站页脚：每个页面底部（modules/site_footer.py）

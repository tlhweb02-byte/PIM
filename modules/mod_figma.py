"""Figma 插件页：导航「浣客软件库」下拉菜单里的四个 Figma 插件，各一页介绍和下载，不需要登录。
（页面和下载不用登录；浣客·图层搬家 v1.8.0 起、浣客·妙笔排图 v1.3.0 起、浣客·表格转稿 v1.1.0 起、浣客·切图命名 v1.1.0 起插件本身要登录 rako.im 账号，文案见 PLUGINS 的 login。）

- /figma          浣客·图层搬家（原 Figma2PSD-Pro，Figma 画板导出分层 PSD），GitHub 公开仓库 tlhweb02-byte/FigmaPSD
- /figma-product  浣客·妙笔排图（原 商品图片生成器，Google 表格填商品卡），GitHub 私有仓库 tlhweb02-byte/ProductImageGenerator-order-fixed
- /figma-table    浣客·表格转稿（由 /excel 表格转化改造的通用表格 → Figma 插件，v1.1.0 起要登录、可热更新），GitHub 公开仓库 tlhweb02-byte/TableToFigma
- /figma-slice    浣客·切图命名（按切图规范给页面模块命名、做规范检查，v1.1.0 起要登录、可热更新），GitHub 私有仓库 tlhweb02-byte/FigmaSliceNaming

插件文件放在 figma_plugins/<插件>/，是各仓库里构建好的产物，用 tools/sync_figma_plugins.py 更新；
版本和来源提交记在 SOURCE.json。下载时在内存里打成 ZIP（解压后是一个文件夹，Figma 桌面版导入其中的 manifest.json）。
浣客·妙笔排图的 ui.html 原本预填了 Google 表格 ID 和 API Key，入库和打包前都用 scrub() 清空（本仓库是公开的）；
热更新（plugin_api.py）下发的也是这里清空后的那份。
"""
import html
import io
import json
import re
import zipfile
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
PLUGINS_DIR = ROOT / "figma_plugins"

# name 是插件 manifest.json 里的名字（Figma 菜单里显示的名字、压缩包文件夹名），插件改名后要同步，test_figma 会检查
# 插件里登录 rako.im 账号的说明（图层搬家 v1.8.0 起、妙笔排图 v1.3.0 起，同一套 plugin_api.py 接口）
LOGIN = "插件打开后先用 rako.im 的账号登录，和本站是同一个账号；还没有账号的，在插件里或本站「登录 / 注册」页凭邀请码注册。登录一次 30 天内不用再登。"


def _login_faq(since, work):
    """常见问题前两条：为什么要登录、连不上 rako.im。since 是开始要登录的版本，work 是网络不通时不受影响的操作。"""
    return [
        ("为什么要登录？用哪个账号？",
         f"从 {since} 起，插件要登录 rako.im 账号后才能使用，账号和本站是同一个：在本站注册过的直接登录；"
         "还没有的，在插件的登录页点「注册」，或到本站「登录 / 注册」页，凭邀请码注册。"
         "登录一次 30 天内不用再登；在本站改了密码，插件里要重新登录。登录只核对账号，设计稿仍在 Figma 里本地处理，不会上传。"),
        ("登录时提示「无法连接 rako.im」？",
         f"插件要能访问 https://rako.im 才能登录，换个网络或打开代理后再试。已经登录过的，网络暂时不通时插件会先用本机记住的登录，不影响{work}。"),
    ]


PLUGINS = {
    "figma2psd": {
        "url": "figma",
        "nav": "浣客·图层搬家",
        "name": "浣客·图层搬家",
        "repo": "tlhweb02-byte/FigmaPSD",
        "public": True,
        "version_in": "ui.html",
        "lead": "<b>浣客·图层搬家</b>（原名 Figma2PSD-Pro）：把 Figma 画板导出成分层 PSD，文字保持可编辑，设计稿交给只用 Photoshop 的同事也不用重做。",
        "needs": "需要 Figma 桌面版和 rako.im 账号",
        # 插件要登录 rako.im 账号才能用（v1.8.0 起，接口是 plugin_api.py）：安装步骤、首屏说明、安装说明.txt 都取这一句
        "login": LOGIN,
        # (figma_plugins/<插件>/ 里的文件名, 压缩包里的路径)；repo_files 是插件仓库里对应的路径，顺序一致
        "files": [("manifest.json", "manifest.json"), ("code.js", "code.js"), ("ui.html", "ui.html"),
                  ("update-text-layers.jsx", "photoshop-scripts/update-text-layers.jsx")],
        "repo_files": ["manifest.json", "code.js", "ui.html", "photoshop-scripts/update-text-layers.jsx"],
        # 热更新下发的主线程代码（v1.9.0 起，plugin_api.py 的 /api/plugin/update/）：(存放的文件名, 插件仓库里的路径)，
        # 只同步、不打进压缩包（code.js 里已经包含同一份）
        "update_files": [("app.js", "app.js")],
        "prepare": [],
        "use": "选中要导出的画板，菜单 → Plugins → Development → 浣客·图层搬家，选好倍率和图层结构，点「导出画板」（Ctrl / ⌘ + Enter）。",
        "faq": [
            *_login_faq("v1.8.0", "导出"),
            ("Photoshop 打开时提示「更新文字图层」？",
             "这是正常的，点「更新」即可。插件写不出 Photoshop 自己的排版缓存，所以每个导出文件都会提示一次；更新后位置按 Figma 计算的结果重排。"
             "文件多的话，在 Photoshop 里用「文件 → 脚本 → 浏览…」运行压缩包里的 photoshop-scripts/update-text-layers.jsx，"
             "选中存放 PSD 的文件夹，会把更新好的文件存到其中的「已更新」子文件夹，原文件不变。"),
            ("提示缺少字体，或文字更新后位置偏了？",
             "多半是打开 PSD 的电脑没有装这款字体，Photoshop 用了替代字体排版。Figma 里用的云字体要先下载安装到本机。"),
            ("面板一直空白，或导出时报错？",
             "插件生成 PSD 时要从 cdn.jsdelivr.net 加载组件，这个地址打不开就会失败。换个网络或打开代理后重新运行插件。"),
            ("选了多个画板，只下载到一个文件？",
             "浏览器或 Figma 拦截了连续下载。打开面板里的「打包为 ZIP」开关再导出。"),
            ("某一层被导成了图片，没有拆开？",
             "组件实例插槽里再嵌套的图层，Figma 插件接口有时读不对，插件会把那一层容器整体导成一张图，保证内容不丢。"
             "导出后点「下载诊断日志」可以看到插件实际读到的图层。"),
        ],
        # 介绍页文案，版式见 modules/figma_page.py：visual 是那里的示意图名字，标题写成几段就分几行，bento 的数字是占 12 栏里的几栏
        "page": {
            "short": "Figma 画板导出成分层 PSD，文字双击就能改。",
            "hero": ("把 Figma 设计稿，", "原样搬进 Photoshop"),
            "sub": "画板一键导出成分层 PSD，文字还是能改的文字。只用 Photoshop 的同事，拿到就能接着做。",
            "visual": "layers",
            "asks": [("交过去只剩一张图", "导成 JPG，图层全压平了。对方想挪个位置，都得回头找你。"),
                     ("改个价格也要重做", "文字变成了图片，少一个零，也要回 Figma 重新导一遍。"),
                     ("画板一多，导半天", "主图、详情、海报一张张导，再一张张改文件名。")],
            "row": {"title": ("双击，", "就能改字"), "lead": "导出的是 Photoshop 自己的文字图层，不是压平的图片。", "visual": "type", "items": [
                ("样式都带过去", "字体、字号、行距、字距，还有同一段里的几种样式，都会保留。"),
                ("位置对得上", "文字基线在 Figma 里实测后写入，Photoshop 更新文字图层后和设计稿对齐。"),
                ("字号不用换算", "PSD 里的字号就是 Figma 里的 px 数值，放大导出，比例也不变。")]},
            "big": {"title": ("图层结构，原样保留",), "lead": "画板、组、组件实例和插槽，都展开成 Photoshop 的图层组，名字和层级不变。", "visual": "tree",
                    "facts": [("account_tree", "组和组件都能展开"), ("vignette", "裁剪变成图层蒙版"), ("layers", "「-合并」结尾的组导成一张图")]},
            "bento": {"title": "导出前后的事，也想到了", "cells": [
                (7, "一次导出整批画板", "每个画板一个 PSD，可以打包成 ZIP。中途能取消，有一个失败了，其余的接着导。", "files"),
                (5, "要多大，选多大", "三种倍率，放大以后文字还是文字，不会糊。", "scale"),
                (5, "PSD 也能搬回来", "同事在 Photoshop 里改完，拖进插件，就变回 Figma 的图层。", "import"),
                (7, "几十个 PSD，一次更新", "Photoshop 打开时会提示更新文字图层。压缩包里带了脚本，选中文件夹，一次全部更新好。", "update"),
                (12, "什么画板都能搬", "", "boards")]},
            "canvas": "artboards",
            # tabs 的第一项是截图状态（ps 是页面自己画的 Photoshop 图层面板）
            "tabs": [("select", "选择画板", "select_all"), ("export", "批量导出", "download"), ("ps", "PS 里的效果", "layers")],
            "privacy": {"title": ("设计稿，", "留在你的电脑上"), "lead": "PSD 在你自己的 Figma 里生成，不会传到 rako.im。", "items": [
                ("account_circle", "登录只核对账号", "用 rako.im 账号登录，一次管 30 天，设计稿不会跟着上传。"),
                ("lan", "只连三个地址", "rako.im 用来登录和更新，cdn.jsdelivr.net 和 unpkg.com 用来加载生成 PSD 的组件。"),
                ("computer", "导入也在本机", "拖进来的 PSD 只在本机解析，同样不上传。"),
                ("code", "源码公开", "代码就放在 GitHub 上，随时能看。")]},
            "cta": ("下次交接，", "直接给 PSD"),
        },
        "readme_extra": "Photoshop 打开时提示「更新文字图层」是正常的，点「更新」即可；批量更新可运行 photoshop-scripts/update-text-layers.jsx。",
    },
    "product-image": {
        "url": "figma-product",
        "nav": "浣客·妙笔排图",
        "name": "浣客·妙笔排图",
        "repo": "tlhweb02-byte/ProductImageGenerator-order-fixed",
        "public": False,
        "version_in": "dist/ui.html",
        "lead": "<b>浣客·妙笔排图</b>（原名商品图片生成器）：从 Google 表格或本地 .xlsx / .csv 读取商品信息，一键填进 Figma 商品卡——切换变体、改名称价格卖点、换商品图，整面排墙按表格顺序批量完成。",
        "needs": "需要 Figma 桌面版、一份商品表格和 rako.im 账号",
        # v1.3.0 起插件要登录 rako.im 账号（与图层搬家同一套接口），介绍页同样补上登录说明（2026-12-07 用户要求）
        "login": LOGIN,
        "files": [("manifest.json", "manifest.json"), ("code.js", "dist/code.js"), ("ui.html", "dist/ui.html"),
                  ("CHANGELOG.md", "更新日志.md")],
        "repo_files": ["manifest.json", "dist/code.js", "dist/ui.html", "CHANGELOG.md"],
        "scrub": ["ui.html"],
        # 热更新下发的主线程代码（v1.3.0 起，与浣客·图层搬家相同）：插件构建输出在 dist/，只同步、不打进压缩包
        "update_files": [("app.js", "dist/app.js")],
        "prepare": [
            ("商品表格", "本地的 .xlsx / .csv 直接导入，旧版 .xls 先另存为 .xlsx；也可以贴 Google 表格链接，要设为「知道链接的任何人可查看」。"
                        "表头写上 SKU、中文名称、组件示例、到手价、原价、商品图、卖点，先后随意。"),
            ("API Key（可选）", "多数情况用不到。只有 Google 表格读不到，或同一列数字和文字混填读成空时，"
                              "再到 Google Cloud 控制台开启 Google Sheets API、创建 API Key，填进插件「表格设置 › 高级设置」。"),
            ("Figma 商品卡", "做成组件，名字里带「商品卡」；要换的文字和图片图层命名为 # 加列名，例如 #中文名称、#到手价、#商品图。要切换版式，就做成组件集，变体名与「组件示例」列对应。"),
        ],
        "use": "选中商品卡或整个「跑价格」组，菜单 → Plugins → Development → 浣客·妙笔排图，点「导入本地表格」选文件，或粘贴 Google 表格链接后点「获取 Google 表格」，再点「批量处理（全部）」或「只跑价格/文案」。",
        "faq": [
            *_login_faq("v1.3.0", "使用"),
            ("读 Google 表格报错？",
             "也可以下载成 .xlsx，用「导入本地表格」读。报错多半是表格没有设为「知道链接的任何人可查看」，插件会说明具体原因。找不到数据时检查工作表名是不是 Products，"
             "或表格链接是不是指向放商品的那个工作表。不用 API Key 时，同一列数字和文字混填，少数的那种可能读成空："
             "把那几列设成「纯文本」格式，或在「高级设置」里填 API Key（要开通 Google Sheets API）。Google 接口在国内需要代理。"),
            ("文字没有换掉？",
             "检查文字图层名是否带 #中文名称、#到手价 等关键字；用到的字体要在本机能加载，Figma 提示缺字体时插件改不了那段文字。"),
            ("商品图没有换上？",
             "图层要命名为 #商品图；图片地址要能直接在浏览器打开，并且允许跨域读取（部分图床、网盘链接不行）。"
             "表格里写的是共享盘路径时，插件会列出这些商品，点「选择图片文件夹」选中那个文件夹，按 SKU 自动配上。"),
            ("商品卡数量和表格行数不一样？",
             "插件会提示，并按两者中较少的数量依次填充，多出来的不动。"),
            ("每次都要重新填表格链接？",
             "不用。网站提供的版本不带任何预填的表格和 API Key，第一次打开时填自己的；从 v1.3.1 起插件会把表格链接（和填过的 API Key）记在这台电脑上，"
             "下次打开、自动更新后都会自动带出（从 v1.3.0 更新上来的要再填这一次）。"),
            ("已经装了旧版，怎么换到 1.5 的新界面？",
             "v1.3.0 及以后的版本会自动更新：打开插件时自动下载，下次打开就是新版，也可以点「立即重启」马上换上。更早的版本要在本页重新下载安装一次。"),
            ("顶栏和底栏看不到玻璃效果？",
             "系统开了「降低透明度」或「提高对比度」时，插件会自动换成不透明的底，方便看清，功能不受影响。关掉这两项，玻璃效果就会回来。"),
        ],
        "page": {
            "short": "读表格，把整面商品卡的文案和图一次填好。",
            "badge": "1.5 新版 · 液态玻璃界面",
            "hero": ("表格一改，", "商品卡跟着变"),
            "sub": "读 Google 表格或本地 Excel，自动填好名称、价格和卖点，换好商品图。整面排墙，一次跑完。",
            "visual": "glass",
            "asks": [("改价要一张张改", "大促前改一轮，临开场又改一轮，每张卡都要点开。"),
                     ("换图怕贴错", "几十个款号对着文件夹找，贴串一张，就是一次事故。"),
                     ("款式不同，版式也不同", "单图、双图、场景图，手动切换变体，切完图还没了。")],
            "row": {"title": ("一行表格，", "一张商品卡"), "lead": "图层名写成 # 加列名，插件就知道哪一列填到哪里。", "visual": "fill", "items": [
                ("按表头认列", "列的先后随意，「现价」「售价」「到手价」都认得。"),
                ("名字带「商品卡」就能认", "不用重做组件，现成的商品卡直接拿来跑。"),
                ("按画布顺序填", "从上到下、从左到右，依次对上表格的每一行。")]},
            # v1.5.0（2026-12-23）换了液态玻璃界面，用户要求宣传页跟着重做；文案只写更新日志里有的事实
            "look": {"title": ("新界面，", "换上了玻璃"), "lead": "顶栏和底栏浮在内容上面，往下滚，商品从玻璃底下经过。底栏一直都在，随时能关掉插件。", "visual": "macro", "cells": [
                ("开关，按住会变玻璃", "点一下试试，价格前面的 ¥ 跟着出现。", "switch"),
                ("跟着 Figma 变深浅", "Figma 用浅色它就浅，用深色它就深。", "theme"),
                ("要看清楚，就不透明", "系统开了「降低透明度」或「提高对比度」，玻璃自动换成实底。", "solid")]},
            "big": {"title": ("版式和商品图，一起换好",), "lead": "表格里写「双图款」，商品卡就切到双图款。嵌在卡片里的标签、素材图，也按同名的列切换。", "visual": "variant",
                    "facts": [("swap_horiz", "按表格切换变体"), ("texture", "透明底保留"), ("history", "切换后产品图还在")]},
            "bento": {"title": "改价、配图、查错，都省事", "cells": [
                (7, "只改价格，图不动", "用「只跑价格/文案」，已经换好的商品图原样留着。", "reprice"),
                (5, "立省多少，自动算", "按原价减到手价算好，填进 #立省价，不用按计算器。", "save"),
                (5, "哪里没填上，说清楚", "处理时一直显示进度，跑完告诉你哪几行要看一眼。", "why"),
                (7, "只改一张，也顺手", "搜商品名，用 ↑ ↓ 键上下选，点一下就填到选中的卡片。", "pick"),
                (12, "图在共享盘里，按款号配好", "选中图片文件夹，插件按文件名里的 SKU 一张张对上。表格里直接嵌了图的，就用嵌的那张。", "sku")]},
            "canvas": "cards",
            "tabs": [("data", "读入表格", "table"), ("batch", "批量排图", "grid_view"), ("list", "单个应用", "ads_click")],
            "privacy": {"title": ("表格是你的，", "我们看不到"), "lead": "插件在你的电脑上直接读表格和图片，不经过 rako.im。", "items": [
                ("account_circle", "登录只核对账号", "用 rako.im 账号登录，一次管 30 天，表格和设计稿不会跟着上传。"),
                ("draft", "本地表格只在本机读", "选文件或拖进来都行，不用先传到网上。"),
                ("key_off", "没有预填的内容", "下载的版本是空的，表格链接填你自己的。"),
                ("computer", "只记在这台电脑", "填过的链接下次自动带出，换台电脑要再填一次。")]},
            "cta": ("改价的时候，", "只改表格就好"),
        },
        "readme_extra": "使用前请准备好商品表格：本地 .xlsx / .csv 直接导入，或粘贴 Google 表格链接（设为知道链接的任何人可查看）；API Key 可选，详见网页说明。",
    },
    # 2026-12-07 用户要求：把 /excel 表格转化做成通用、可自定义规则的 Figma 插件。
    # 2026-12-08 用户要求：v1.1.0 起界面与另外两款统一，照搬妙笔排图的 rako.im 账号登录和热更新
    "table-to-figma": {
        "url": "figma-table",
        "nav": "浣客·表格转稿",
        "name": "浣客·表格转稿",
        "repo": "tlhweb02-byte/TableToFigma",
        "public": True,
        "version_in": "dist/ui.html",
        "lead": "<b>浣客·表格转稿</b>：把 Excel / CSV / Google 表格按自己定的规则整理好，一键生成 Figma 表格，或批量填进商品卡等设计模板。",
        "needs": "需要 Figma 桌面版和 rako.im 账号",
        "login": LOGIN,
        "files": [("manifest.json", "manifest.json"), ("code.js", "dist/code.js"), ("ui.html", "dist/ui.html"),
                  ("CHANGELOG.md", "更新日志.md")],
        "repo_files": ["manifest.json", "dist/code.js", "dist/ui.html", "CHANGELOG.md"],
        # 热更新下发的主线程代码（v1.1.0 起，与妙笔排图相同）：插件构建输出在 dist/，只同步、不打进压缩包
        "update_files": [("app.js", "dist/app.js")],
        "prepare": [
            ("一份表格", "Excel（.xlsx / .xls）、CSV，或设为「知道链接的任何人可查看」的 Google 表格；也可以直接从表格里复制一块区域粘贴进插件。"),
            ("整理规则", "表头在哪一行、要哪些列、改什么列名、要算出哪些新列。本站「表格转化」的运营线框规则已内置成预设，其他表格从「通用」预设改起，存成自己的预设。"),
            ("Figma 模板（可选）", "只生成表格不用准备。要批量填卡片时，把模板里要换的文字、图片图层命名为「#列名」，例如 #名称、#到手价、#商品图；做成组件集还能按某一列自动切换变体。"),
        ],
        "use": "菜单 → Plugins → Development → 浣客·表格转稿，在「① 数据」读入表格，「② 规则」调整整理方式并看预览，「③ 输出」选生成表格、填充模板或导出 Excel，点下方按钮（Ctrl / ⌘ + Enter）。",
        "faq": [
            *_login_faq("v1.1.0", "整理表格和生成"),
            ("和本站「表格转化」是什么关系？",
             "插件由「表格转化」改造而来：选内置预设「运营线框提取」，读同一份运营表得到的中文名称、组件示例和列顺序与网页一致（标红的品类未识别也一样）。"
             "区别是插件不只认这一种表：表头位置、列名、新增列的规则都能自己改，整理好的结果可以直接生成到 Figma。"),
            ("表格会上传吗？",
             "不会。登录只核对账号，表格在插件里本地读取和整理，不经过本站；只有读 Google 表格链接、下载表格里的图片地址时，会直接访问对应的网址。"),
            ("提示「未在表格中找到包含…的单元格」？",
             "当前预设按关键词找表头，这张表里没有这个词。到「② 规则 › 表头和范围」改成「第一个非空行」或「指定行号」，或者把关键词换成这张表表头里有的词。"),
            ("「新增列」的规则怎么写？",
             "关键词映射一行一条，写成「关键词A|关键词B & 关键词C => 输出值」：| 是任选其一，& 是两边都要有，从上往下第一条命中的生效，最后可写「* => 其他」兜底。"
             "模板拼接写「{名称} · {颜色}」，花括号里是列名。内置的组件示例规则可以一键转成关键词映射再改。"),
            ("模板里的文字或图片没有换掉？",
             "图层名要带「#列名」，列名和预览表头完全一致（插件会把模板里找到、但表格里没有的列标出来）。用到的字体要在本机能加载；"
             "图片地址要能直接在浏览器打开并允许跨域读取，WebP 等格式插件会自动转成 PNG。"),
            ("读 Google 表格失败？",
             "表格要设为「知道链接的任何人可查看」，国内网络需要代理。同一列数字和文字混填时，少数的那种可能读成空，把这些列设成「纯文本」格式，或下载成 .xlsx 再读。"),
            ("规则能分享给同事吗？",
             "可以。在预设菜单里「导出预设」得到一个 .json 文件，同事在插件里「导入预设」即可；预设存在本机的 Figma 里，换电脑要导入一次。"),
        ],
        "page": {
            "short": "把乱表整理好，生成 Figma 表格或填进模板。",
            "hero": ("再乱的表格，", "也能变成设计稿"),
            "sub": "读 Excel、CSV 或 Google 表格，按你定的规则整理好，一键生成 Figma 表格，或者填进设计模板。",
            "visual": "wipe",
            "asks": [("表头不在第一行", "上面压着大标题，中间夹着分组，最后还有一行合计。"),
                     ("列名每次都不一样", "这次叫「产品图」，下次叫「图片链接」，说的是同一样东西。"),
                     ("一格一格往 Figma 里贴", "贴到一半，运营发来了新版。")],
            "row": {"title": ("规则定一次，", "表格自己变整齐"), "lead": "告诉插件怎么看这张表，剩下的它来做。改规则时，预览会跟着变。", "visual": "clean", "items": [
                ("表头自动找", "第一个非空行、带某个词的那一行，或者直接写行号。"),
                ("列名随你改", "几种叫法合成一个，不要的列直接去掉。"),
                ("没内容的行跳过", "分组标题、合计、空行，都不会混进结果。")]},
            "big": {"title": ("整理一次，三种用法",), "lead": "同一份结果，可以变成表格、填进卡片，也可以再导出去。", "visual": "outputs",
                    "facts": [("height", "同一行自动等高"), ("palette", "字体、颜色、列宽都能调"), ("swap_horiz", "按某一列切换组件变体")]},
            "bento": {"title": "难整理的部分，交给规则", "cells": [
                (7, "表里没有的列，算出来", "七种规则可以搭着用，这是最常用的四种。", "columns"),
                (5, "从哪来的表都能读", "文件、复制的一块区域，或者一个链接。", "sources"),
                (5, "认不准的，标红给你看", "不会悄悄填个错的，标红会一起带进 Figma。", "flag"),
                (7, "图片链接，直接变成图", "填了图片地址的列，生成时换成缩略图。WebP 会自动转成 PNG。", "images"),
                (12, "存成预设，换张表接着用", "整理方式存成预设，下次一点就好。导出一个文件给同事，大家用同一套规则。", "preset")]},
            "canvas": "table",
            "tabs": [("data", "读入表格", "upload_file"), ("rules", "定规则", "tune"), ("output", "生成到 Figma", "grid_view")],
            "privacy": {"title": ("表格，", "只在你的电脑上整理"), "lead": "读取和整理都在插件里完成，不经过 rako.im。", "items": [
                ("account_circle", "登录只核对账号", "用 rako.im 账号登录，一次管 30 天，表格不会跟着上传。"),
                ("link", "链接直接访问", "读 Google 表格、下载图片时，插件直接连对应的网址。"),
                ("bookmark", "预设存在本机", "规则存在你的 Figma 里，只有你导出时才会离开。"),
                ("code", "源码公开", "代码就放在 GitHub 上，随时能看。")]},
            "cta": ("下一张乱表，", "交给插件"),
        },
        "readme_extra": "表格只在本机处理，登录只核对账号。v1.1.0 起有新版本时插件会自动更新。源码：https://github.com/tlhweb02-byte/TableToFigma",
    },
    # 2026-12-17 用户要求：浣客·切图命名（按切图教学手册给 Figma 页面模块命名，导出给 utools plus ai 解析、用于天猫装修）
    # 发布到本站，v1.1.0 起照搬妙笔排图的 rako.im 账号登录和热更新；GitHub 私有仓库，页面上不放源码链接
    "slice-naming": {
        "url": "figma-slice",
        "nav": "浣客·切图命名",
        "name": "浣客·切图命名",
        "repo": "tlhweb02-byte/FigmaSliceNaming",
        "public": False,
        "version_in": "dist/ui.html",
        "lead": "<b>浣客·切图命名</b>：选中 Figma 页面模块，按切图规范一键整理成 base_ / cut_ / hotspot_ / TAB / 长图滑动结构并命名，再逐条规范检查，交给 utools plus ai 解析后用于天猫装修。",
        "needs": "需要 Figma 桌面版和 rako.im 账号",
        "login": LOGIN,
        "files": [("manifest.json", "manifest.json"), ("code.js", "dist/code.js"), ("ui.html", "dist/ui.html"),
                  ("CHANGELOG.md", "更新日志.md")],
        "repo_files": ["manifest.json", "dist/code.js", "dist/ui.html", "CHANGELOG.md"],
        # 热更新下发的主线程代码（v1.1.0 起，与妙笔排图相同）：插件构建输出在 dist/，只同步、不打进压缩包
        "update_files": [("app.js", "dist/app.js")],
        "prepare": [
            ("页面模块画板", "每个页面模块做成一个画板（Frame），宽度按视口 726；一个模块对应一个 base_，插件以选中的画板为根节点；同一组画板放进一个分区（Section），选中分区就能一次处理全部。"),
            ("TAB 做成组件变体", "TAB 按钮做成组件集，用一个属性区分选中 / 未选中（如「选择 = yes / no」），插件才能自动认出 TAB；普通 Frame 做的按钮要手动命名。"),
            ("命名规范", "前缀固定（base_、cut_、hotspot_、tab_、LongSlider_ 等）；自定义名称只用中英文和数字，不超过 20 字，不能有空格、符号、下划线。"),
        ],
        "use": "在画布上选中一个页面模块（画板），或选中整个分区批量处理，菜单 → Plugins → Development → 浣客·切图命名，点「生成命名预览」核对名字，再点「应用命名」；已经命名好的稿子切到「规范检查」逐条检查。",
        "faq": [
            *_login_faq("v1.1.0", "命名和检查"),
            ("应用命名后不满意，能撤销吗？",
             "能。先在预览里逐项改名、取消不想处理的项，再点「应用命名」；应用后整个操作可以用 Ctrl / ⌘ + Z 撤销，删除的隐藏图层也会回来。"),
            ("TAB 没有被认出来？",
             "插件只认「组件实例 + 变体」做的 TAB：同一组件集的实例至少 2 个，且有一个属性区分选中 / 未选中（yes / no、true / false、选中 / 未选中等）。"
             "用普通 Frame 做的按钮先做成组件变体，或者手动命名后用「规范检查」核对。"),
            ("规范检查报「-」「__」这类名字不规范？",
             "自定义名称只能用中英文和数字，「-」、下划线、空格都算符号。插件自己起的名字已经避开（如 cut_女子选中），手动起的按提示改掉再查一遍即可。"),
            ("热区的跳转链接在哪里设置？",
             "插件只负责生成和命名透明的 hotspot_ 热区；跳转链接按切图规范在 utools plus ai 里由 Excel 导入。"),
            ("组件实例里的隐藏图层删不掉？",
             "实例内部的图层只能在主组件里改。规范检查会把它们报成提醒，到主组件里删除或显示后再检查。"),
        ],
        "page": {
            "short": "切图图层按规范一键命名，交稿前逐条检查。",
            "hero": ("几百个切图，", "名字一键起好"),
            "sub": "选中页面模块，切图、热区、TAB 和长图滑动按规范整理好、命好名，交稿前再逐条检查一遍。",
            "visual": "module",
            "asks": [("图层全叫 Frame 2087", "一个页面几百层，名字要一个个双击，一个个敲。"),
                     ("热区要一个个画", "每张商品卡、每个按钮上面，都要盖一块透明的框。"),
                     ("交了稿才发现不对", "多一个符号、重一个名字，就要打回来重新导。")],
            "row": {"title": ("看得懂的名字，", "自动起好"), "lead": "名字取自图层里的文字，前缀按规范来，热区也一起加好。", "visual": "rename", "items": [
                ("热区自动盖上", "商品卡、「查看全部」、「立即购买」，上面都加好透明热区。"),
                ("背景合成一张", "头图、标题、装饰这些，合成一张 cut_bg。"),
                ("名字里带着分类", "女子、男子下面的商品各叫各的，不会重名。")]},
            "big": {"title": ("TAB 和长图滑动，自动搭好",), "lead": "最费手的两种结构，不用照着规范一层层套。", "visual": "struct",
                    "facts": [("toggle_on", "选中和未选中各切一套"), ("view_carousel", "每一页横着排开"), ("crop_free", "自动布局转成普通画板")]},
            "bento": {"title": "从命名到交稿，少返一次工", "cells": [
                (7, "交稿前，逐条检查", "前缀、符号、字数、重名、隐藏图层，一条条列出来。点一下，就跳到那个图层。", "report"),
                (5, "名字不会超长", "只留中英文和数字，重名的自动加编号。", "limit"),
                (5, "不满意，一步撤回", "先看预览，能逐个改名。应用以后按一次撤销，全部还原，Mac 上是 ⌘ + Z。", "undo"),
                (7, "选中分区，整批处理", "几个画板用同一套 TAB，只命名一次，分类页自动合到一起。", "batch"),
                (12, "十二个前缀，不用背", "写错了，检查时会提醒你想写的是哪一个。", "fields")]},
            "canvas": "module",
            "tabs": [("options", "命名选项", "tune"), ("preview", "确认命名", "label"), ("check", "规范检查", "fact_check")],
            "privacy": {"title": ("稿子，", "一直在你的 Figma 里"), "lead": "命名和检查都在本机完成，设计稿不会上传。", "items": [
                ("account_circle", "登录只核对账号", "用 rako.im 账号登录，一次管 30 天，设计稿不会跟着上传。"),
                ("lan", "只连 rako.im", "用来登录和检查更新，别的网址一概不连。"),
                ("visibility", "先看，再动手", "每个新名字都先列给你看，点了「应用命名」才会改。"),
                ("undo", "随时能退回", "整个操作算一步，删掉的隐藏图层也会跟着回来。")]},
            "cta": ("名字的事，", "交给插件"),
        },
        "readme_extra": "插件只访问 rako.im（登录、检查更新），设计稿在 Figma 里本地处理，不会上传。v1.1.0 起有新版本时插件会自动更新。",
    },
}


def scrub(data: bytes) -> bytes:
    """清空界面里预填的表格 ID 和 API Key（输入框 value 置空），再兜底去掉任何 Google API Key。"""
    data = re.sub(rb'(<input\b[^>]*\bid="(?:spreadsheet-id|api-key)"[^>]*?\bvalue=")[^"]*(")', rb"\1\2", data)
    return re.sub(rb"AIza[0-9A-Za-z_-]{30,}", b"", data)


def _esc(text):
    return html.escape(text)


def plugin_info(slug):
    """读取 SOURCE.json：版本、来源提交、日期。"""
    return json.loads((PLUGINS_DIR / slug / "SOURCE.json").read_text(encoding="utf-8"))


def _install(p):
    return [
        ("下载解压", "点页面上的「免费下载」，解压到一个固定的位置。导入后不要移动或删除这个文件夹，否则 Figma 找不到插件。"),
        ("导入插件", "打开 Figma 桌面版，任意设计文件里点左上角菜单 → Plugins → Development → Import plugin from manifest…"),
        ("选择清单", f"选中解压出来的「{p['name']}」文件夹里的 manifest.json，导入完成。"),
        *([("登录账号", p["login"])] if p.get("login") else []),
        ("开始使用", p["use"]),
    ]


def _readme(slug):
    p, info = PLUGINS[slug], plugin_info(slug)
    ver = f" v{info['version']}" if info.get("version") else ""
    # 第 1 步在网页上是「点按钮下载」，压缩包里换成放好文件夹
    steps = [("放好文件夹", "把本文件夹放到一个固定的位置。导入后不要移动或删除，否则 Figma 找不到插件。"), *_install(p)[1:]]
    lines = "\n".join(f"{n}. {t}：{d}" for n, (t, d) in enumerate(steps, 1))
    alias = f"（{p['nav']}）" if p["nav"] != p["name"] else ""
    return (f"{p['name']}{ver}{alias}\n\n安装（{p['needs']}）\n{lines}\n\n{p['readme_extra']}\n\n"
            f"更多说明：https://rako.im/{p['url']}\n")


@st.cache_data(show_spinner=False)
def build_zip(slug, _stamp=None):
    """把插件打成 ZIP，返回 (文件名, 字节)。_stamp 是文件修改时间，文件变了缓存随之失效。"""
    p, info = PLUGINS[slug], plugin_info(slug)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for src, arc in p["files"]:
            data = (PLUGINS_DIR / slug / src).read_bytes()
            if src in p.get("scrub", ()):
                data = scrub(data)  # 入库前已清空，这里再保险一次
            z.writestr(f"{p['name']}/{arc}", data)
        z.writestr(f"{p['name']}/安装说明.txt", _readme(slug))
    tag = f"v{info['version']}" if info.get("version") else info["date"].replace("-", "")
    return f"{p['name']}-{tag}.zip", buf.getvalue()


def _stamp(slug):
    files = ["SOURCE.json", *(s for s, _ in PLUGINS[slug]["files"])]
    return tuple((PLUGINS_DIR / slug / f).stat().st_mtime_ns for f in files)


def render(slug):
    from modules import figma_page  # 版式单独一个文件
    p, info = PLUGINS[slug], plugin_info(slug)
    name, data = build_zip(slug, _stamp(slug))
    figma_page.render(slug, PLUGINS, info, name, data, _install(p))


def render_psd():
    render("figma2psd")


def render_product():
    render("product-image")


def render_table():
    render("table-to-figma")


def render_slice():
    render("slice-naming")


render_ui = render_psd  # 兼容旧引用

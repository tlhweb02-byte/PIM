"""Figma 插件页：导航「Figma 插件」下拉菜单里的四个插件，各一页介绍和下载，不需要登录。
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
        # 介绍页文案（版式见 modules/figma_page.py）；tabs 的第一项是截图状态（ps 是页面自己画的 Photoshop 图层面板）
        "page": {
            "short": "Figma 画板一键导出分层 PSD，文字可以直接改。",
            "hero": ("把 Figma 设计稿", "原样搬进", " Photoshop"),
            "sub": "一款 Figma 插件：画板一键导出为分层 PSD，文字是能直接改的原生文字图层，交给只用 Photoshop 的同事也不用重做。",
            "canvas": "artboards",
            "tabs": [("select", "选择画板", "select_all"), ("export", "批量导出", "download"), ("ps", "PS 里的效果", "layers")],
            "rows": [
                {"title": ("文字图层", "双击就能改"), "visual": "text", "items": [
                    ("原生文字图层", "导出的是 Photoshop 自己的文字图层，不是拍平的图片，双击就能改字。"),
                    ("位置对得上", "文字基线在 Figma 里实测后写入，Photoshop 更新文字图层后与设计稿对齐。"),
                    ("样式一个不丢", "字体、字号、行距、字距，以及同一段里的多种样式都会保留。")]},
                {"title": ("图层结构", "原样保留"), "visual": "tree", "items": [
                    ("组和组件展开", "画板、组、组件实例、插槽展开为 PS 图层组，层级和名字不变。"),
                    ("裁剪和蒙版", "「裁剪内容」和蒙版转成图层蒙版；容器的底色、描边单独成层。"),
                    ("「-合并」整组拍平", "名字以「-合并」结尾的组导出成一张图，复杂插画不会拆得太碎。")]},
                {"title": ("一次导出", "整批画板"), "visual": "files", "items": [
                    ("每个画板一个 PSD", "同时选中多个画板，逐个生成，画板再多也不会占满内存。"),
                    ("打包 ZIP，随时取消", "打开「打包为 ZIP」一次下载全部；批量导出中途可以取消。"),
                    ("1x / 2x / 3x 倍率", "PSD 字号与 Figma 的 px 数值一致，放大导出文字比例不变。")]},
            ],
            "banner": {"title": ("交接不用再重做", "设计稿直接给 PS 用"), "shot": "export",
                       "sub": "运营、外包、只用 Photoshop 的同事拿到的是分好层、能改字的 PSD，不是一张拍平的图。"},
            "scenes": [("电商主图", "MAIN IMAGE"), ("详情页", "DETAIL PAGE"), ("活动海报", "POSTER"),
                       ("店铺首页", "HOMEPAGE"), ("社媒图文", "SOCIAL POST"), ("界面设计", "UI DESIGN")],
            "stats_title": "省下的，都是重复劳动",
            "stats": [("0", "px", "文字位置偏差", "基线在 Figma 里实测，作者用真实画板逐段校准"),
                      ("3", "种", "导出倍率", "1x 原始、2x 高清、3x 超清，文字比例不变"),
                      ("{zip}", "KB", "安装包大小", "在 Figma 里本地运行，设计稿不上传")],
            "more": {"title": ("还有这些", "贴心细节"), "sub": "导出之外的小事，插件也替你想到了。", "items": [
                ("tune", "设置自动记忆"), ("keyboard", "快捷键导出"), ("bug_report", "诊断日志"),
                ("auto_fix_high", "PS 批量更新"), ("contrast", "跟随深浅主题"), ("playlist_remove", "失败不中断整批")]},
            "cta": "把时间留给设计本身",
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
        "lead": "<b>浣客·妙笔排图</b>（原名商品图片生成器）：从 Google 表格读取商品信息，一键填进 Figma 商品卡——切换变体、改名称价格卖点、换商品图，整面排墙按表格顺序批量完成。",
        "needs": "需要 Figma 桌面版、Google 表格和 rako.im 账号",
        # v1.3.0 起插件要登录 rako.im 账号（与图层搬家同一套接口），介绍页同样补上登录说明（2026-12-07 用户要求）
        "login": LOGIN,
        "files": [("manifest.json", "manifest.json"), ("code.js", "dist/code.js"), ("ui.html", "dist/ui.html"),
                  ("CHANGELOG.md", "更新日志.md")],
        "repo_files": ["manifest.json", "dist/code.js", "dist/ui.html", "CHANGELOG.md"],
        "scrub": ["ui.html"],
        # 热更新下发的主线程代码（v1.3.0 起，与浣客·图层搬家相同）：插件构建输出在 dist/，只同步、不打进压缩包
        "update_files": [("app.js", "dist/app.js")],
        "prepare": [
            ("Google 表格", "工作表命名为 Products（或者直接复制指向商品工作表的链接），第一行是表头：style（或 SKU）、名称、中文名称、组件示例、到手价、原价、商品图、卖点。"
                           "表格要设为「知道链接的任何人可查看」，否则读不到。"),
            ("API Key（可选）", "v1.3.2 起只要表格链接就能读，不用 API Key。读不到，或同一列数字和文字混填读成空时，"
                              "再到 Google Cloud 控制台开启 Google Sheets API、创建 API Key，填进插件「表格设置 › 高级设置」。"),
            ("Figma 商品卡", "商品卡做成名为「新的商品卡」的组件（或组件集，变体名与「组件示例」列对应）；要替换的文字和图片图层按上面的 # 名称命名。"),
        ],
        "use": "选中商品卡或整个「跑价格」组，菜单 → Plugins → Development → 浣客·妙笔排图，在表格设置里粘贴 Google 表格链接（只填表格 ID 也行），点「获取数据」，再点「批量处理（全部）」或「只跑价格/文案」。",
        "faq": [
            *_login_faq("v1.3.0", "使用"),
            ("点「获取数据」报错？",
             "多半是表格没有设为「知道链接的任何人可查看」，插件会说明具体原因。找不到数据时检查工作表名是不是 Products，"
             "或表格链接是不是指向放商品的那个工作表。不用 API Key 时，同一列数字和文字混填，少数的那种可能读成空："
             "把那几列设成「纯文本」格式，或在「高级设置」里填 API Key（要开通 Google Sheets API）。Google 接口在国内需要代理。"),
            ("文字没有换掉？",
             "检查文字图层名是否带 #中文名称、#到手价 等关键字；用到的字体要在本机能加载，Figma 提示缺字体时插件改不了那段文字。"),
            ("商品图没有换上？",
             "图层要命名为 #商品图；图片地址要能直接在浏览器打开，并且允许跨域读取（部分图床、网盘链接不行）。"),
            ("商品卡数量和表格行数不一样？",
             "插件会提示，并按两者中较少的数量依次填充，多出来的不动。"),
            ("每次都要重新填表格链接？",
             "不用。网站提供的版本不带任何预填的表格和 API Key，第一次打开时填自己的；从 v1.3.1 起插件会把表格链接（和填过的 API Key）记在这台电脑上，"
             "下次打开、自动更新后都会自动带出（从 v1.3.0 更新上来的要再填这一次）。"),
        ],
        "page": {
            "short": "Google 表格驱动，整面商品卡自动排好。",
            "hero": ("让商品卡", "自动排好", "的 Figma 插件"),
            "sub": "从 Google 表格读取商品信息，自动切换变体、填价格文案、换商品图，整面排墙一次跑完。",
            "canvas": "cards",
            "tabs": [("data", "连接表格", "table"), ("batch", "批量排图", "grid_view"), ("list", "单个应用", "ads_click")],
            "rows": [
                {"title": ("表格一改", "商品卡跟着变"), "visual": "sheet", "items": [
                    ("按表头认列", "读取 Products（或 Sheet1）工作表，按表头名认列，列的顺序随意。"),
                    ("文案自动填写", "#中文名称、#到手价、#原价、#卖点 这些文字图层自动替换。"),
                    ("立省价自动算", "#立省价 按原价减到手价算出；价格可以选择加 ￥ 符号。")]},
                {"title": ("整面排墙", "一次跑完"), "visual": "wall", "items": [
                    ("按顺序逐个填", "选中「跑价格」组，自动布局按子项顺序、自由布局按上到下左到右，依次填入表格各行。"),
                    ("只跑价格/文案", "只改价格时用这个模式：切换变体、更新文案，保留现有产品图。"),
                    ("进度一目了然", "处理时显示「第 N / 总数」进度；出错会说明原因和下一步怎么做。")]},
                {"title": ("变体和商品图", "自动换好"), "visual": "variant", "items": [
                    ("自动切换变体", "按「组件示例」列，把商品卡切换成组件集里对应的变体。"),
                    ("商品图自动替换", "下载「商品图」列的图片填进 #商品图 图层，透明底保留。"),
                    ("切换变体不丢图", "切换变体前先记下当前产品图，切完再放回去。")]},
            ],
            "banner": {"title": ("大促改价", "不用一张张改"), "shot": "batch",
                       "sub": "在表格里改好价格，回到 Figma 点一下，整面商品卡的价格和文案就都更新了。"},
            "scenes": [("大促排墙", "PRODUCT WALL"), ("日常改价", "PRICE UPDATE"), ("新品上架", "NEW ARRIVALS"),
                       ("活动会场", "CAMPAIGN"), ("详情页推荐", "RECOMMEND"), ("直播清单", "LIVE LIST")],
            "stats_title": "省下的，都是重复劳动",
            "stats": [("8", "列", "表头自动识别", "style、名称、中文名称、组件示例、价格、商品图、卖点"),
                      ("5", "种", "文字图层自动填写", "#中文名称、#到手价、#原价、#卖点、#立省价"),
                      ("2", "种", "批量模式", "全部处理，或只跑价格和文案")],
            "more": {"title": ("还有这些", "贴心细节"), "sub": "批量之外，日常改单个商品也顺手。", "items": [
                ("search", "商品搜索"), ("keyboard", "↑ ↓ 键切换"), ("hourglass_top", "处理进度条"),
                ("currency_yuan", "价格加 ￥"), ("contrast", "跟随深浅主题"), ("help", "出错说明原因")]},
            "cta": "把时间留给设计本身",
        },
        "readme_extra": "使用前请准备好 Google 表格（设为知道链接的任何人可查看），在插件里粘贴表格链接即可读取；API Key 可选，详见网页说明。",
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
            "short": "Excel 一键变 Figma 表格，或批量填好整面卡片。",
            "hero": ("让表格", "自动变成", "Figma 设计稿"),
            "sub": "读 Excel、CSV 或 Google 表格，按你定的规则整理好，一键生成 Figma 表格，或把每一行填进商品卡模板。",
            "canvas": "table",
            "tabs": [("data", "读入表格", "upload_file"), ("rules", "自定义规则", "tune"), ("output", "生成到 Figma", "grid_view")],
            "rows": [
                {"title": ("乱七八糟的表", "先整理干净"), "visual": "rules", "items": [
                    ("自动找表头", "第一个非空行、含关键词的那一行或指定行号，前面的标题、后面的合计都能去掉。"),
                    ("列名统一", "「图片链接」「产品图」都改叫「商品图」，多余的列一键排除。"),
                    ("算出新的列", "关键词映射、模板拼接、正则提取、截取字数；没命中的标红提醒确认。")]},
                {"title": ("一键生成", "Figma 表格"), "visual": "table", "items": [
                    ("每格都是图层", "自动布局的表格，行、格都能单独改样式，不是一张图。"),
                    ("样式随你调", "字体、字号、列宽、表头和边框颜色、隔行底色都能设，同一行自动等高。"),
                    ("图片列显示成图", "填了图片地址的列直接显示缩略图，标红的单元格也带进 Figma。")]},
                {"title": ("整面卡片", "一次填好"), "visual": "sheet", "items": [
                    ("按 # 图层名填", "模板里 #名称、#到手价 这些图层自动换字，#商品图 换成表格里的图片。"),
                    ("自动切换变体", "按某一列切换组件变体，「属性=值」或直接写变体名都行。"),
                    ("复制或依次填", "复制模板按网格排好，或者依次填进已经摆好的卡片。")]},
            ],
            "banner": {"title": ("规则存成预设", "下次一点就好"), "shot": "rules",
                       "sub": "每种表格的整理方式存成预设，换一份新表直接套用；导出给同事，大家用同一套规则。"},
            "scenes": [("运营排期", "SCHEDULE"), ("商品排墙", "PRODUCT WALL"), ("价格表", "PRICE LIST"),
                       ("活动清单", "CAMPAIGN"), ("数据报表", "REPORT"), ("名片价签", "BATCH CARDS")],
            "stats_title": "省下的，都是重复劳动",
            "stats": [("4", "种", "数据来源", "Excel、CSV、粘贴、Google 表格"),
                      ("7", "种", "新增列规则", "映射、模板、正则、截取、固定值等"),
                      ("3", "种", "输出方式", "生成表格、填充模板、导出 Excel")],
            "more": {"title": ("还有这些", "贴心细节"), "sub": "整理和生成之外的小事，插件也替你想到了。", "items": [
                ("bookmark", "预设导入导出"), ("visibility", "实时预览"), ("flag", "待确认标红"),
                ("image", "WebP 自动转换"), ("contrast", "跟随深浅主题"), ("lock", "本地处理不上传")]},
            "cta": "把时间留给设计本身",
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
             "自定义名称只能用中英文和数字，「-」、下划线、空格都算符号。插件自己起的名字已经避开（如 cut_篮球选中），手动起的按提示改掉再查一遍即可。"),
            ("热区的跳转链接在哪里设置？",
             "插件只负责生成和命名透明的 hotspot_ 热区；跳转链接按切图规范在 utools plus ai 里由 Excel 导入。"),
            ("组件实例里的隐藏图层删不掉？",
             "实例内部的图层只能在主组件里改。规范检查会把它们报成提醒，到主组件里删除或显示后再检查。"),
        ],
        "page": {
            "short": "切图图层按规范一键命名，交稿前逐条检查。",
            "hero": ("让切图图层", "一键命名", "的 Figma 插件"),
            "sub": "选中页面模块，按切图规范自动整理 base_、cut_、hotspot_、TAB 和长图滑动结构并命名，应用后自动做一遍规范检查。",
            "canvas": "slices",
            "tabs": [("options", "命名选项", "tune"), ("preview", "确认命名", "label"), ("check", "规范检查", "fact_check")],
            "rows": [
                {"title": ("切图热区", "名字一键起好"), "visual": "rename", "items": [
                    ("切图和热区", "每个分区命名 cut_；重复的商品卡、「查看全部」「立即购买」等按钮上方加透明 hotspot_ 热区。"),
                    ("名字按规范来", "取分区里的第一段文字当名字，只留中英文和数字、最多 20 字，重名自动编号。"),
                    ("多余包装框", "只包了一个子框的外层框会被去掉，内容提到 base_ 下。")]},
                {"title": ("TAB 和长图滑动", "结构自动搭好"), "visual": "tabs", "items": [
                    ("TAB 自动拆分", "认出组件变体做的 TAB 按钮，生成 tab_header_ 下的选中 active_ 和未选中 inactive_。"),
                    ("面板按需展开", "默认只保留画板里原来的内容，面板按当前选中的 TAB 命名；勾选「展开 TAB」时，画好的面板全部横向排开，只有一份就复制补齐。"),
                    ("长图滑动", "开了裁剪、里面的长图比框更宽时，包成 LongSlider_ › scroller_ › content_。")]},
                {"title": ("交稿之前", "逐条检查"), "visual": "report", "items": [
                    ("规范逐条查", "前缀、字符、字数、TAB 按钮和面板数量、长图滑动层级，一条条列出来。"),
                    ("团队要求一起查", "不能重复、不能有隐藏、不能双 tab，违规的直接报错误。"),
                    ("点问题就定位", "点检查结果直接跳到画布上的那个图层，改完再查一遍。")]},
            ],
            "banner": {"title": ("几百个图层", "不用一个个改名"), "shot": "preview",
                       "sub": "选中整个页面模块，或整个分区一次处理所有画板，名字按规范起好、热区加好；先预览再应用，不满意的逐项改。"},
            "scenes": [("店铺首页", "HOMEPAGE"), ("活动会场", "CAMPAIGN"), ("TAB 切换", "TAB SWITCH"),
                       ("长图滑动", "LONG SLIDER"), ("商品楼层", "PRODUCT FLOOR"), ("热区跳转", "HOTSPOT")],
            "stats_title": "省下的，都是重复劳动",
            "stats": [("12", "种", "约定字段自动识别", "base_、cut_、hotspot_、tab_ 一直到 LongSlider_、content_"),
                      ("20", "字", "自定义名称上限", "只留中英文和数字，超长自动截断"),
                      ("4", "条", "团队要求一起检查", "热区 / 图片前缀、不能重复、不能有隐藏、不能双 tab")],
            "more": {"title": ("还有这些", "贴心细节"), "sub": "命名之外的小事，插件也替你想到了。", "items": [
                ("edit", "预览里逐项改名"), ("my_location", "点问题定位图层"), ("visibility_off", "一键删隐藏图层"),
                ("undo", "一步撤销"), ("select_all", "选中分区批量处理"), ("lock", "本地处理不上传")]},
            "cta": "把时间留给设计本身",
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

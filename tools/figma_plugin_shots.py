"""给 Figma 插件介绍页拍插件界面截图：用无头 Chromium 打开插件自己的 ui.html，喂示例数据，截成 WebP。

用法（需要本机有 chromium 或 google-chrome，服务器上没有就在别的机器上跑，再把图片拷回）：
  python3 tools/figma_plugin_shots.py [--root /opt/pim]
输出到 assets/figma/<插件>-<状态>.webp，介绍页（modules/mod_figma.py）引用这些文件。
插件界面改版后重新跑一遍即可。示例数据是虚构的，不含任何真实表格或密钥。
截图用 Figma 深色主题（themeColors 注入的 --figma-color-* 变量按 Figma 深色取值）。
"""
import argparse
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

# Figma 深色主题的颜色变量（插件 manifest 开了 themeColors，Figma 会注入这些变量）
FIGMA_DARK = {
    "bg": "#2c2c2c", "bg-secondary": "#383838", "bg-hover": "#383838", "bg-pressed": "#444444",
    "bg-selected": "#394360", "bg-disabled": "#444444", "bg-brand": "#0c8ce9", "bg-brand-hover": "#0a6dc2",
    "bg-brand-pressed": "#0a5aa3", "bg-brand-tertiary": "#1e3a52", "bg-success-tertiary": "#1d3b2a",
    "bg-warning-tertiary": "#3d3420", "bg-danger-tertiary": "#4a2622",
    "text": "#ffffff", "text-secondary": "#b3b3b3", "text-tertiary": "#8c8c8c", "text-disabled": "#6b6b6b",
    "text-onbrand": "#ffffff", "text-brand": "#7cc4f8", "text-success": "#79d297", "text-warning": "#f7d15f",
    "text-danger": "#fca397", "border": "#444444", "border-strong": "#5c5c5c", "border-selected": "#0c8ce9",
    "icon": "#ffffff", "icon-secondary": "#b3b3b3",
}


def _thumb(c1, c2, shape):
    """示例商品图：渐变底 + 简单图形（SVG data URI），不用真实商品图。"""
    shapes = {
        "boot": '<path d="M70 40h40v70c0 10 30 14 50 18 14 3 20 12 20 22v10H60v-40c0-30 10-50 10-80z" fill="#fff" opacity=".92"/>',
        "bag": '<rect x="55" y="80" width="130" height="100" rx="14" fill="#fff" opacity=".92"/><path d="M90 80c0-30 60-30 60 0" stroke="#fff" stroke-width="10" fill="none"/>',
        "cup": '<rect x="80" y="50" width="80" height="140" rx="16" fill="#fff" opacity=".92"/><rect x="74" y="40" width="92" height="22" rx="8" fill="#fff"/>',
        "shoe": '<path d="M40 150c0-24 20-40 50-40l40-30c20 20 50 40 80 44 10 2 20 10 20 26v10H40z" fill="#fff" opacity=".92"/>',
        "glass": '<circle cx="85" cy="120" r="34" fill="#fff" opacity=".92"/><circle cx="160" cy="120" r="34" fill="#fff" opacity=".92"/><rect x="110" y="112" width="25" height="8" fill="#fff"/>',
        "shirt": '<path d="M80 50l40 14 40-14 40 30-20 30-16-10v100H76V100l-16 10-20-30z" fill="#fff" opacity=".92"/>',
    }
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 240"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
           f'<stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient></defs>'
           f'<rect width="240" height="240" fill="url(#g)"/>{shapes[shape]}</svg>')
    from urllib.parse import quote
    return "data:image/svg+xml;charset=utf-8," + quote(svg)


PRODUCTS = [
    ("A1001", "冬季羊毛短靴 经典款", "羊毛短靴", "单图款", "599", "899", "双面羊毛，轻暖防滑", ("#f6a35c", "#e8613c", "boot")),
    ("A1002", "城市通勤托特包 大容量", "通勤托特包", "单图款", "359", "499", "可放 14 寸电脑", ("#7c9cf5", "#5160e0", "bag")),
    ("A1003", "保温随行杯 500ml", "保温随行杯", "双图款", "129", "199", "12 小时保温", ("#57c7b2", "#2f8f86", "cup")),
    ("A1004", "轻量缓震跑鞋 男女同款", "缓震跑鞋", "单图款", "469", "699", "回弹中底，轻至 230g", ("#f08fb2", "#c0507e", "shoe")),
    ("A1005", "复古圆框墨镜 偏光", "圆框墨镜", "双图款", "199", "299", "UV400 偏光镜片", ("#c9a86a", "#8d6b33", "glass")),
    ("A1006", "纯棉宽松短袖 基础款", "纯棉短袖", "单图款", "89", "129", "240g 重磅纯棉", ("#9aa5b8", "#5d6880", "shirt")),
    ("A1007", "户外防晒衣 UPF50+", "防晒衣", "双图款", "259", "399", "冰感面料，可收纳", ("#7fd0f0", "#3a8fc7", "shirt")),
    ("A1008", "运动双肩包 25L", "运动双肩包", "单图款", "299", "459", "独立鞋仓，防泼水", ("#a98bf0", "#6d4fd1", "bag")),
]


def _products():
    return [{"id": s, "variant": s, "name": n, "fullName": f, "componentInstance": c, "price": p, "originalPrice": o,
             "sellingPoint": sp, "imageUrl": _thumb(*img)} for s, f, n, c, p, o, sp, img in PRODUCTS]


ARTBOARDS = [
    {"id": "1:2", "name": "主图 · 夏季上新", "width": 800, "height": 800},
    {"id": "1:3", "name": "详情页 · 首屏", "width": 750, "height": 1200},
    {"id": "1:4", "name": "活动海报 · 618", "width": 1080, "height": 1920},
    {"id": "1:5", "name": "店铺首页 Banner", "width": 1920, "height": 600},
]

# 插件打开后要先登录：断开 rako.im（核对令牌失败时插件按离线处理，用本机记住的登录），再发一份虚构的登录状态
LOGIN = """
window.fetch = () => Promise.reject(new Error('offline'));
window.postMessage({ pluginMessage: { type: 'acct:state', account: { token: 'x', user: { id: 1, username: '设计师' } } } }, '*');
"""
# 每个截图：(插件, 状态名, 窗口高度, 注入脚本)；脚本在插件自己的脚本之后运行
POST = LOGIN + "const send = (m) => window.postMessage({ pluginMessage: m }, '*');\n"
SHOTS = [
    ("figma2psd", "select", 640, POST + f"""
send({{ type: 'settings', settings: {{ scale: '2', mode: 'keep', zip: true }} }});
send({{ type: 'selection-changed', hasSelection: true, artboards: {json.dumps(ARTBOARDS, ensure_ascii=False)} }});
setTimeout(() => {{ if (typeof refreshUI === 'function') refreshUI(); }}, 100);
"""),
    ("figma2psd", "export", 640, POST + f"""
send({{ type: 'settings', settings: {{ scale: '2', mode: 'keep', zip: true }} }});
send({{ type: 'selection-changed', hasSelection: true, artboards: {json.dumps(ARTBOARDS, ensure_ascii=False)} }});
setTimeout(() => {{
  document.getElementById('export-btn').click();
  setTimeout(() => send({{ type: 'progress', current: 31, total: 48, layerName: '#到手价' }}), 50);
}}, 100);
"""),
    # 妙笔排图 v1.5.0 起顶栏、底栏是悬浮玻璃：窗口高 640，和介绍页里露出的高度一样，底栏才看得见；
    # 后两张让内容往上走一点，从玻璃顶栏下面透出来（无头 Chromium 滚动后截图会留白，所以用负边距，不真的滚动）
    ("product-image", "data", 640, POST + """
document.getElementById('settings').open = true;
document.getElementById('spreadsheet-id').value = '1aBcDeFgHiJkLmNoPqRsTuVwXyZ-示例表格';
document.getElementById('api-key').value = '••••••••••••••••••••••••';
document.getElementById('spreadsheet-id').dispatchEvent(new Event('input'));
document.getElementById('api-key').dispatchEvent(new Event('input'));
send({ type: 'ready', version: '' });
"""),
    ("product-image", "list", 640, POST + f"""
send({{ type: 'data-loaded', products: {json.dumps(_products(), ensure_ascii=False)} }});
setTimeout(() => {{
  const first = document.querySelector('#product-list [role=option], #product-list li, #product-list > *');
  if (first) first.click();
  // 只留商品列表和商品详情两块（数据源、批量处理先藏起来）
  ['sec-data', 'sec-batch'].forEach((id) => {{ const s = document.getElementById(id); const box = s && s.closest('section, .card'); if (box) box.style.display = 'none'; }});
  const st = document.getElementById('status'); if (st) st.style.display = 'none';
  // 示例图是 data URI，详情里显示的「图片：」地址换成短的示例网址
  setTimeout(() => {{ document.querySelectorAll('#detail *').forEach((n) => {{
    if (n.childElementCount === 0 && /^图片[：:]/.test(n.textContent)) n.textContent = '图片：https://img.example.com/A1001.jpg';
  }}); }}, 50);
}}, 100);
"""),
    ("product-image", "batch", 640, POST + f"""
document.getElementById('price-symbol').checked = true;
document.getElementById('plugin-main').style.marginTop = '-46px';
send({{ type: 'data-loaded', source: 'local', fileName: '12月大促.xlsx', sheet: 'Products', products: {json.dumps(_products(), ensure_ascii=False)} }});
setTimeout(() => {{
  document.getElementById('settings').open = false; // 导入的是本地表格，不用填链接
  document.getElementById('process-all').click();
  setTimeout(() => send({{ type: 'progress', current: 5, total: 8 }}), 50);
}}, 100);
"""),
]


# 浣客·表格转稿：粘贴一份虚构的运营排期表（会自动选用「运营线框提取」预设），再切到各页签。
# v1.1.0 起要先登录：断开 rako.im（核对令牌失败时插件按离线处理，用本机记住的登录），再发一份虚构的登录状态
TABLE_TSV = "\\n".join("\\t".join(r) for r in [
    ["模块", "坑位", "名称", "图片链接", "到手价", "商品卖点"],
    ["主推", "1", "男子速干透气跑步鞋", "https://img.example.com/a.jpg", "599", "轻便缓震"],
    ["主推", "2", "女子休闲宽松卫衣", "https://img.example.com/b.jpg", "359", "保暖"],
    ["新品", "3", "大童加绒保暖运动裤", "https://img.example.com/c.jpg", "199", ""],
    ["新品", "4", "运动水壶 750ml", "https://img.example.com/d.jpg", "89", "经典"],
    ["新品", "5", "女子羊毛衫", "https://img.example.com/e.jpg", "459", "速干透气"],
    ["新品", "6", "男子复古板鞋", "https://img.example.com/f.jpg", "529", "百搭"],
])
TABLE_LOAD = f"""
window.fetch = () => Promise.reject(new Error('offline'));
window.postMessage({{ pluginMessage: {{ type: 'acct:state', account: {{ token: 'x', user: {{ id: 1, username: '设计师' }} }} }} }}, '*');
setTimeout(() => {{
  const t = document.getElementById('paste'); t.value = "{TABLE_TSV}"; t.dispatchEvent(new Event('input'));
}}, 200);
"""
TABLE_TAB = lambda tab, extra="": TABLE_LOAD + f"""
setTimeout(() => {{ document.querySelector('.tabs button[data-tab={tab}]').click(); {extra} }}, 900);
"""
SHOTS += [
    ("table-to-figma", "data", 720, TABLE_LOAD + "setTimeout(() => document.querySelector('main').scrollTo(0, 0), 900);"),
    ("table-to-figma", "rules", 720, TABLE_TAB("rules")),
    ("table-to-figma", "output", 720, TABLE_TAB("output", """
document.querySelector('.seg button[data-mode=fill]').click();
window.postMessage({ pluginMessage: { type: 'selection', selection: { count: 1, name: '商品卡', kind: 'COMPONENT_SET',
  bound: ['中文名称', '到手价', '商品图', '卖点'], variants: ['类型：上装模特 / 下装模特 / 静物 / 鞋子静物A（男子）', '模式：跑图'] } } }, '*');
""")),
]


# 浣客·切图命名：注入虚构的登录状态（同表格转稿，先让 fetch 失败），再喂选区、命名预览、检查结果（图层名都是虚构的）
SLICE_LOGIN = """
window.fetch = () => Promise.reject(new Error('offline'));
window.postMessage({ pluginMessage: { type: 'acct:state', account: { token: 'x', user: { id: 1, username: '设计师' } } } }, '*');
window.postMessage({ pluginMessage: { type: 'selection', count: 1, root: { id: '1:1', name: '冬季上新', type: 'FRAME', w: 726, h: 1820 } } }, '*');
"""
SLICE_PLAN = {
    "rootId": "1:1", "rootName": "冬季上新", "warnings": [],
    "hidden": {"own": 3},
    "tab": {"setName": "TAB按钮", "prop": "选择", "active": "yes", "inactive": "no",
            "items": [{"id": "2:1", "label": "女子"}, {"id": "2:2", "label": "男子"}, {"id": "2:3", "label": "儿童"}]},
    "sliders": [{"scrollerId": "3:1", "label": "新品推荐"}],
    "steps": [{"kind": "rename", "id": "1:1", "role": "base_", "name": "base_冬季上新", "from": "Frame 2087"},
              {"kind": "rename", "id": "4:1", "role": "cut_", "name": "cut_女子热卖单品", "from": "Frame 2086"},
              {"kind": "rename", "id": "4:3", "role": "cut_", "name": "cut_女子人气榜单", "from": "Group 31"},
              {"kind": "hotspot", "targetId": "5:1", "role": "hotspot_", "name": "hotspot_女子羊毛短靴", "from": "商品卡"},
              {"kind": "hotspot", "targetId": "5:2", "role": "hotspot_", "name": "hotspot_女子通勤托特包", "from": "商品卡"},
              {"kind": "hotspot", "targetId": "5:3", "role": "hotspot_", "name": "hotspot_女子查看全部", "from": "按钮"}],
}
SLICE_REPORT = {"errors": 3, "warns": 1, "size": {"w": 726, "h": 1820}, "issues": [
    {"level": "error", "id": "6:1", "name": "cut_女子-选中", "msg": "自定义名称含不允许的字符「-」，只能用中英文和数字"},
    {"level": "error", "id": "6:2", "name": "hotspot_女子查看全部", "msg": "名字重复：团队要求不能重复"},
    {"level": "error", "id": "6:3", "name": "Rectangle 8", "msg": "隐藏图层：团队要求不能有隐藏"},
    {"level": "warn", "id": "6:4", "name": "cit_头图", "msg": "名称像是拼错的约定字段，可能想写 cut_"}]}
SHOTS += [
    ("slice-naming", "options", 640, SLICE_LOGIN),
    ("slice-naming", "preview", 640, SLICE_LOGIN + f"""
setTimeout(() => {{
  window.postMessage({{ pluginMessage: {{ type: 'plan', plan: {json.dumps(SLICE_PLAN, ensure_ascii=False)} }} }}, '*');
  // 只留命名预览（命名选项、选区先藏起来），不滚动页面（无头 Chromium 滚动后截图会留白）
  ['target'].forEach((id) => {{ document.getElementById(id).style.display = 'none'; }});
  document.querySelector('#pane-name > .card').style.display = 'none';
  document.getElementById('preview-card').style.marginTop = '0';
}}, 100);
"""),
    ("slice-naming", "check", 640, SLICE_LOGIN + f"""
setTimeout(() => {{
  const r = document.querySelector('input[name=mode][value=check]'); r.checked = true; r.dispatchEvent(new Event('change'));
  window.postMessage({{ pluginMessage: {{ type: 'report', report: {json.dumps(SLICE_REPORT, ensure_ascii=False)}, rootName: 'base_冬季上新' }} }}, '*');
}}, 100);
"""),
]


def _chrome():
    for name in ("chromium", "chromium-browser", "google-chrome"):
        if shutil.which(name):
            return shutil.which(name)
    raise SystemExit("找不到 chromium / google-chrome")


def shoot(root: Path, scale=2):
    out = root / "assets" / "figma"
    out.mkdir(parents=True, exist_ok=True)
    theme = ":root{" + "".join(f"--figma-color-{k}:{v};" for k, v in FIGMA_DARK.items()) + "}html{overflow:hidden}"  # 不能给 body 加：body 会变成滚动容器，吸底的底栏就跑到内容最下面去了
    # 无头 Chromium 的虚拟时间下过渡动画可能停在半路（表格转稿的页签下划线），截图时关掉
    theme += "*,*::before,*::after{transition:none!important}"
    with tempfile.TemporaryDirectory() as tmp:
        for slug, state, height, script in SHOTS:
            ui = (root / "figma_plugins" / slug / "ui.html").read_text(encoding="utf-8")
            ui = ui.replace("<html", '<html class="figma-dark"', 1).replace("</head>", f"<style>{theme}</style></head>", 1)
            # 在最后一个 </body> 前注入：内联的 SheetJS（浣客·表格转稿）代码里也有 "</body>" 字样
            cut = ui.rindex("</body>")
            ui = ui[:cut] + f"<script>{script}</script>" + ui[cut:]
            page, png = Path(tmp) / f"{slug}-{state}.html", Path(tmp) / f"{slug}-{state}.png"
            page.write_text(ui, encoding="utf-8")
            subprocess.run([_chrome(), "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                            f"--force-device-scale-factor={scale}", f"--window-size=420,{height}",
                            "--virtual-time-budget=4000", f"--screenshot={png}", page.as_uri()],
                           check=True, capture_output=True, timeout=120)
            dest = out / f"{slug}-{state}.webp"
            Image.open(png).convert("RGB").save(dest, "WEBP", quality=82, method=6)
            print(dest.relative_to(root), f"{dest.stat().st_size // 1024} KB")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(Path(__file__).resolve().parent.parent))
    shoot(Path(ap.parse_args().root))

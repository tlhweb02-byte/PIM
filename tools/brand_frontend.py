"""把 Streamlit 的入口页换成本站自己的标题、图标和中文提示。

pim.service 每次启动前运行（ExecStartPre），所以升级 / 重装 Streamlit 后会自动重新生效。
只改 static/index.html 和 static/favicon.png，原文件备份为同目录的 *.orig-streamlit；
页面源码里的 Apache 2.0 版权声明按许可证要求保留，不要删。
结构变化导致某处替换不上时只打印提示、跳过该处，不影响网站启动。
"""
import base64
import html
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TITLE = "Rako 工作台"
HOME_TITLE = "Rako 工作台 - AI 生图、智能扩图、Figma 插件"  # 首页和入口页的标题，给搜索和分享看；其他页面仍是 TITLE（app.py）
DESCRIPTION = "在线设计与运营工具：AI 生图、智能扩图、一键抠图、图片压缩、表格转化、Figma 插件下载，以及 Claude / ChatGPT 网络检测与配置服务。"
SITE = "https://rako.im"
MARK = "<!-- pim-brand -->"
SCRIPTS = ("zh-dialog.js", "nav.js", "glass.js", "logo-intro.js")  # 写进入口页的全站脚本


def meta(title: str = HOME_TITLE):
  """搜索和分享用的信息。所有网址共用同一个入口页，所以不写 canonical / og:url：写死首页会让搜索引擎不收录其他页面。"""
  rows = [("name", "description", DESCRIPTION), ("property", "og:type", "website"), ("property", "og:site_name", TITLE), ("property", "og:locale", "zh_CN"),
          ("property", "og:title", title), ("property", "og:description", DESCRIPTION), ("property", "og:image", f"{SITE}/og.png"),
          ("property", "og:image:width", "1200"), ("property", "og:image:height", "630"), ("name", "twitter:card", "summary_large_image")]
  return "".join(f'    <meta {kind}="{key}" content="{html.escape(value)}" />\n' for kind, key, value in rows)


def brand(page: str, js: str, title: str = HOME_TITLE, splash: str = ""):
  """返回 (新页面, 没替换上的项目)"""
  missed = []
  js = "\n".join(line for line in js.splitlines() if not line.lstrip().startswith("//"))  # 注释不发给访客
  head = (f"{MARK}\n{meta(title)}    <style>[data-testid=\"stStatusWidget\"]{{display:none !important}}"
          f"html[data-theme=\"dark\"],html[data-theme=\"dark\"] body{{background:#0B0B0C;color-scheme:dark}}"
          # Streamlit 连上服务器前用自带的蓝黑底，先盖成本站的底色，加载时颜色不跳
          f"html[data-theme=\"dark\"] [data-testid=\"stApp\"]{{background:#0B0B0C !important}}</style>\n"  # 深色下加载时不闪白
          f"    <script>{js}</script>\n  </head>")
  for old, new in (
      ('<html lang="en">', '<html lang="zh-CN">'),
      ("<title>Streamlit</title>", f"<title>{html.escape(title)}</title>"),
      ("You need to enable JavaScript to run this app.", "请在浏览器中启用 JavaScript 后再访问本站。"),
      ("</head>", head),
      ('<div id="root"></div>', f'{splash}<div id="root"></div>'),  # 首页准备好之前先藏着，放在 root 外面，React 不会动它
  ):
    if page.count(old) == 1:
      page = page.replace(old, new)
    else:
      missed.append(old)
  return page, missed


def scripts(assets: Path):
  """全站脚本拼成一段；加载动画里的 Logo 图片直接带上，加载时不用再等一次下载"""
  js = "\n".join((assets / name).read_text(encoding="utf-8") for name in SCRIPTS)
  logo = base64.b64encode((assets / "logo-wide.svg").read_bytes()).decode()
  return js.replace("__LOGO_WIDE__", f"data:image/svg+xml;base64,{logo}")


def apply(static: Path, assets: Path):
  """static: Streamlit 的 static 目录。可重复运行，每次都从原始文件重新生成。"""
  index, backup = static / "index.html", static / "index.html.orig-streamlit"
  current = index.read_text(encoding="utf-8")
  if MARK not in current:  # 首次运行，或 Streamlit 升级后换成了新文件
    backup.write_text(current, encoding="utf-8")
  page, missed = brand(backup.read_text(encoding="utf-8"), scripts(assets), splash=(assets / "splash.html").read_text(encoding="utf-8"))
  if page != current:
    index.write_text(page, encoding="utf-8")
  icon, icon_backup = static / "favicon.png", static / "favicon.png.orig-streamlit"
  ours = (assets / "favicon.png").read_bytes()
  if icon.read_bytes() != ours:
    icon_backup.write_bytes(icon.read_bytes())
    icon.write_bytes(ours)
  return missed


if __name__ == "__main__":
  import importlib.util
  spec = importlib.util.find_spec("streamlit")
  for item in apply(Path(spec.origin).parent / "static", ROOT / "assets"):
    print(f"[入口页] 未找到，跳过：{item}", file=sys.stderr)

"""把 Streamlit 的入口页换成本站自己的标题、图标和中文提示。

pim.service 每次启动前运行（ExecStartPre），所以升级 / 重装 Streamlit 后会自动重新生效。
只改 static/index.html 和 static/favicon.png，原文件备份为同目录的 *.orig-streamlit；
页面源码里的 Apache 2.0 版权声明按许可证要求保留，不要删。
结构变化导致某处替换不上时只打印提示、跳过该处，不影响网站启动。
"""
import html
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TITLE = "Rako 工作台"
MARK = "<!-- pim-brand -->"
SCRIPTS = ("zh-dialog.js", "nav.js", "glass.js", "logo-intro.js")  # 写进入口页的全站脚本


def brand(page: str, js: str, title: str = TITLE):
  """返回 (新页面, 没替换上的项目)"""
  missed = []
  js = "\n".join(line for line in js.splitlines() if not line.lstrip().startswith("//"))  # 注释不发给访客
  head = (f"{MARK}\n    <style>[data-testid=\"stStatusWidget\"]{{display:none !important}}"
          f"html[data-theme=\"dark\"],html[data-theme=\"dark\"] body{{background:#0B0B0C;color-scheme:dark}}"
          # Streamlit 连上服务器前用自带的蓝黑底，先盖成本站的底色，加载时颜色不跳
          f"html[data-theme=\"dark\"] [data-testid=\"stApp\"]{{background:#0B0B0C !important}}</style>\n"  # 深色下加载时不闪白
          f"    <script>{js}</script>\n  </head>")
  for old, new in (
      ('<html lang="en">', '<html lang="zh-CN">'),
      ("<title>Streamlit</title>", f"<title>{html.escape(title)}</title>"),
      ("You need to enable JavaScript to run this app.", "请在浏览器中启用 JavaScript 后再访问本站。"),
      ("</head>", head),
  ):
    if page.count(old) == 1:
      page = page.replace(old, new)
    else:
      missed.append(old)
  return page, missed


def apply(static: Path, assets: Path):
  """static: Streamlit 的 static 目录。可重复运行，每次都从原始文件重新生成。"""
  index, backup = static / "index.html", static / "index.html.orig-streamlit"
  current = index.read_text(encoding="utf-8")
  if MARK not in current:  # 首次运行，或 Streamlit 升级后换成了新文件
    backup.write_text(current, encoding="utf-8")
  js = "\n".join((assets / name).read_text(encoding="utf-8") for name in SCRIPTS)
  page, missed = brand(backup.read_text(encoding="utf-8"), js)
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

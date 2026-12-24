"""「Claude 账号总览」介绍页测试（离线）：python -m unittest test_claude_accounts"""
import io
import json
import re
import unittest
import zipfile
from pathlib import Path

from streamlit.testing.v1 import AppTest

from modules import mod_claude_accounts as page

ROOT = Path(__file__).resolve().parent
CSS = ROOT / "assets" / "claude_accounts.css"
SETUP = ROOT / "orca_plugins" / "claude-accounts-setup"
# 本仓库公开：不能带上密钥、邮箱、公网 IP、本机用户名
LEAKS = {
    "私钥": r"BEGIN [A-Z ]*PRIVATE KEY",
    "密钥": r"\b(?:sk-[A-Za-z0-9_-]{16,}|ghp_[A-Za-z0-9]{20,}|AIza[A-Za-z0-9_-]{20,}|rk_[A-Za-z0-9]{16,})",
    "邮箱": r"[\w.+-]+@(?!example\.com)[\w-]+\.(?:com|cn|im|net|org|io)\b",
    "IP": r"\b(?!127\.0\.0\.1\b|0\.0\.0\.0\b)(?:\d{1,3}\.){3}\d{1,3}\b",
    "本机路径": r"[A-Z]:[\\/]Users[\\/](?!<)\w+",
}


class PackageTests(unittest.TestCase):
    def setUp(self):
        name, data = page.build_zip(page._stamp())
        self.name, self.zip = name, zipfile.ZipFile(io.BytesIO(data))

    def test_contents(self):
        i = page.info()
        self.assertEqual(self.name, f"{page.NAME}-v{i['version']}.zip")
        names = set(self.zip.namelist())
        self.assertEqual(names, {f"{page.NAME}/{arc}" for _, arc in page.packed_files()} | {f"{page.NAME}/安装说明.txt"})
        for need in ("插件/orca-plugin.json", "插件/LICENSE", "插件/src/worker.ts", "切换程序/switch.mjs", "切换程序/meter.mjs"):
            self.assertIn(f"{page.NAME}/{need}", names)
        for f, arc in page.packed_files():
            self.assertEqual(self.zip.read(f"{page.NAME}/{arc}"), f.read_bytes())

    def test_version_matches_manifest(self):
        manifest = json.loads(self.zip.read(f"{page.NAME}/插件/orca-plugin.json"))
        self.assertEqual(manifest["version"], page.info()["version"])

    def test_readme(self):
        text = self.zip.read(f"{page.NAME}/安装说明.txt").decode("utf-8-sig")
        self.assertNotIn("\n", text.replace("\r\n", ""))  # 记事本要 CRLF
        for title, *_ in page.STEPS:
            self.assertIn(title, text)
        self.assertIn("cloud-cat-quota", text)  # MIT 要求保留出处
        self.assertIn(page.PROMPT.replace("\n", "\r\n"), text)

    def test_only_plugin_and_switcher(self):
        # 用户决定只公开插件和切换程序：隧道、修复、服务器相关脚本一律不放
        for f in page.FILES.rglob("*"):
            self.assertNotRegex(f.name, r"(?i)tunnel|repair|\.ps1$|\.env|settings\.json|README")

    def test_no_secrets(self):
        files = [f for d in (page.FILES, SETUP, page.SHOTS, ROOT / "tools" / "claude_accounts") for f in d.rglob("*") if f.suffix != ".webp" and f.is_file()]
        self.assertGreater(len(files), 15)
        for f in files:
            text = f.read_text(encoding="utf-8")
            for what, pattern in LEAKS.items():
                with self.subTest(file=f.name, what=what):
                    self.assertIsNone(re.search(pattern, text))


class SetupTests(unittest.TestCase):
    """交给 AI 安装：复制的话 → install.md → setup.mjs → 插件文件，一环扣一环。脚本本身的测试在 tools/claude_accounts/setup.test.mjs（只能在 Windows 上跑）"""
    def setUp(self):
        self.guide, self.script = ((SETUP / f).read_text(encoding="utf-8") for f in ("install.md", "setup.mjs"))

    def test_downloads_every_file(self):
        block = self.script[self.script.index("const FILES = ["):self.script.index("class Stop")]
        names = re.search(r"\.\.\.\[([^\]]+)\]\.map", block)
        listed = {f"plugin/src/{n}.ts" for n in re.findall(r"'([^']+)'", names[1])} | set(re.findall(r"'((?:switcher|plugin)/[^'$]+)'", block))
        self.assertEqual(listed, {f.relative_to(page.FILES).as_posix() for f, _ in page.packed_files()})

    def test_chain(self):
        self.assertIn(page.GUIDE_URL, page.PROMPT)
        nginx = (ROOT / "deploy" / "nginx-pim-web.conf").read_text(encoding="utf-8")
        for f in ("install.md", "setup.mjs"):
            self.assertIn(f"location = /{page.URL}/{f} {{ alias /opt/pim/orca_plugins/claude-accounts-setup/{f};", nginx)
        self.assertIn(f"location ^~ /{page.URL}/files/ {{\n    alias /opt/pim/orca_plugins/claude-accounts/;", nginx)
        self.assertIn(f"https://rako.im/{page.URL}/setup.mjs", self.guide)
        self.assertIn(f"https://rako.im/{page.URL}'", self.script)
        for what in ("prepare", "apply", "undo"):
            self.assertIn(f"node setup.mjs {what}", self.guide)
        plugin = json.loads((page.FILES / "plugin" / "orca-plugin.json").read_text(encoding="utf-8"))
        self.assertIn(f"orca plugin open local.{plugin['id']}", self.guide)
        want = plugin["engines"]["orca"].removeprefix(">=")
        self.assertIn(want, self.guide)
        self.assertIn(f"'{want}'", self.script)

    def test_user_stays_in_charge(self):
        # 密钥不进对话，权限由用户点头：复制的话和说明里都要写着
        for text in (page.PROMPT, self.guide):
            self.assertIn("记事本", text)
            self.assertRegex(text, r"不要让(我|用户)发到对话里")
            self.assertRegex(text, r"同意")


class PageTests(unittest.TestCase):
    def test_render(self):
        app = AppTest.from_string("from modules.mod_claude_accounts import render\nrender()").run(timeout=30)
        self.assertFalse(app.exception)
        self.assertEqual(app.title[0].value, page.NAME)
        self.assertEqual(len(app.expander), len(page.FAQ) + 1)  # 多一个「自己动手装」
        self.assertEqual(len(app.get("download_button")), 2)

    def test_svg_goes_through_markdown(self):
        # st.html 会把 SVG 整段删掉（拱形仪表、圆环、切换连线都会消失）
        src = (ROOT / "modules" / "mod_claude_accounts.py").read_text(encoding="utf-8")
        for name in ("_dome", "_quota", "_switch"):
            self.assertIn("<svg", getattr(page, name)())
            self.assertIn(f"st.markdown({name}(), unsafe_allow_html=True)", src)
            self.assertNotIn("\n\n", getattr(page, name)())  # 空行会让 markdown 提前结束 HTML
        for name in ("_window", "_asks", "_bento", "_tries", "_privacy", "_needs", "_asks_you"):
            self.assertNotIn("<svg", getattr(page, name)())

    def test_css(self):
        css = CSS.read_text(encoding="utf-8")
        self.assertNotRegex(css, r"<[a-zA-Z/!]")  # 出现标签时 st.html 会丢掉整段样式
        self.assertEqual(css.count("{"), css.count("}"))
        rules = css[css.index(".st-key-ca-page {"):]
        self.assertNotRegex(rules, r"#[0-9A-Fa-f]{3,8}\b(?![^{]*\{)")  # 颜色只写在顶部两段变量里

    def test_assets(self):
        for f in ("panel-dark", "panel-light", "wide-dark", "wide-light", "mascot"):
            self.assertTrue((page.SHOTS / f"{f}.webp").is_file(), f)
        demo = (page.SHOTS / "demo.html").read_text(encoding="utf-8")
        self.assertNotRegex(demo, r"<script[^>]+src=|<link[^>]+href=")  # 演示要能单独打开，不连外部

    def test_entry_points(self):
        url = "/" + page.URL
        self.assertIn(page.URL, (ROOT / "assets" / "nav.js").read_text(encoding="utf-8"))
        self.assertIn(f"https://rako.im{url}</loc>", (ROOT / "seo" / "sitemap.xml").read_text(encoding="utf-8"))
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertRegex(app, r"plugins = \[[^\]]*\bclaude_accounts\b[^\]]*\]")
        from modules import site_footer
        self.assertIn((page.NAME, url), dict(site_footer.COLUMNS)["浣客软件库"])


if __name__ == "__main__":
    unittest.main()

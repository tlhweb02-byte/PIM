"""「快下图」宣传页测试（离线）：python -m unittest test_kuaixiatu"""
import re
import unittest
from pathlib import Path

from PIL import Image
from streamlit.testing.v1 import AppTest

from modules import mod_figma, mod_kuaixiatu as page, site_footer
from test_claude_accounts import LEAKS

ROOT = Path(__file__).resolve().parent
CSS = ROOT / "assets" / "kuaixiatu.css"
MODULE = ROOT / "modules" / "mod_kuaixiatu.py"
# 本仓库公开、软件源码不公开：除了密钥、邮箱这些，也不能带上公司共享盘地址和真实的分享链接
PRIVATE = {**LEAKS, "共享盘地址": r"\\\\[A-Za-z0-9_.-]+\\", "分享链接": r"box\.anta\.com/link/[0-9A-Za-z]"}


def size(name):
    with Image.open(page.FILES / f"{name}.webp") as im:
        return im.size


class PageTests(unittest.TestCase):
    def test_render(self):
        app = AppTest.from_string("from modules.mod_kuaixiatu import render\nrender()").run(timeout=30)
        self.assertFalse(app.exception)
        self.assertEqual(app.title[0].value, page.NAME)
        self.assertEqual(len(app.expander), len(page.FAQ))

    def test_no_download(self):
        # 安装包还没有给外人用的版本，源码仓库是私有的：页面只留联系方式
        app = AppTest.from_string("from modules.mod_kuaixiatu import render\nrender()").run(timeout=30)
        self.assertEqual(len(app.get("download_button")), 0)
        self.assertNotIn("github.com", MODULE.read_text(encoding="utf-8"))

    def test_nothing_private(self):
        for f in (MODULE, CSS):
            text = f.read_text(encoding="utf-8")
            for what, pattern in PRIVATE.items():
                with self.subTest(file=f.name, what=what):
                    self.assertIsNone(re.search(pattern, text))

    def test_svg_is_not_used(self):
        # 整页都用 st.html，它会把 SVG 整段删掉，不报错
        self.assertNotIn("<svg", MODULE.read_text(encoding="utf-8"))

    def test_css(self):
        css = CSS.read_text(encoding="utf-8")
        self.assertNotRegex(css, r"<[a-zA-Z/!]")  # 出现标签时 st.html 会丢掉整段样式
        self.assertEqual(css.count("{"), css.count("}"))
        light, dark = (set(re.findall(r"(--kx-[a-z-]+):", part)) for part in css[:css.index(".st-key-kx-page {")].split('html[data-theme="dark"]'))
        self.assertEqual(light, dark)  # 两套颜色要一一对应
        rules = css[css.index(".st-key-kx-page {"):]
        self.assertNotRegex(rules, r"#[0-9A-Fa-f]{3,8}\b(?![^{]*\{)")  # 颜色只写在顶部两段变量里
        self.assertEqual(set(re.findall(r"var\((--kx-[a-z-]+)\)", css)), light)


class AssetTests(unittest.TestCase):
    def test_goods(self):
        # 高度写错会让图被拉变形，首屏往下流的图也会接不上
        sizes = [size(f"p{n:02d}") for n in range(1, len(page.HEIGHTS) + 1)]
        self.assertEqual(sizes, [(320, h) for h in page.HEIGHTS])
        self.assertEqual(len(list(page.FILES.glob("p[0-9]*.webp"))), len(page.HEIGHTS))
        for col in page.RAIN:
            self.assertTrue(all(1 <= n <= len(page.HEIGHTS) for n in col))

    def test_screens(self):
        # 截图左上角的可点区域是按 1120 × 700 的窗口量的
        for name in [t[3] for t in page.TABS] + ["film-busy"]:
            self.assertEqual(size(name), (2240, 1400), name)
        w, h = size("film-first")
        self.assertEqual(w * 5, h * 8)

    def test_film(self):
        data = (page.FILES / "film.mp4").read_bytes()
        self.assertLess(len(data), 1_000_000)
        self.assertLess(data.index(b"moov"), data.index(b"mdat"))  # 索引在前，边下边播
        film = page._film()
        for need in ("autoplay", "muted", "loop", "playsinline", 'media="(prefers-reduced-motion: no-preference)"'):  # 少了 muted 或 playsinline，手机上不会自动播放
            self.assertIn(need, film)
        self.assertIn("v.play()", page.PLAY)
        self.assertIn("st.html(_film() + PLAY, unsafe_allow_javascript=True)", MODULE.read_text(encoding="utf-8"))  # 少了它，网慢时录屏停在第一帧

    def test_total_size(self):
        self.assertLess(sum(f.stat().st_size for f in page.FILES.iterdir()), 2_000_000)


class EntryTests(unittest.TestCase):
    def test_entry_points(self):
        url = "/" + page.URL
        self.assertIn(page.URL, (ROOT / "assets" / "nav.js").read_text(encoding="utf-8"))
        self.assertIn(f"https://rako.im{url}</loc>", (ROOT / "seo" / "sitemap.xml").read_text(encoding="utf-8"))
        self.assertRegex((ROOT / "app.py").read_text(encoding="utf-8"), r"plugins = \[[^\]]*\bkuaixiatu\b[^\]]*\]")
        self.assertIn((page.NAME, url), dict(site_footer.COLUMNS)["Figma 插件"])

    def test_not_a_figma_plugin(self):
        # PLUGINS 那一套带 Figma 登录、热更新和安装步骤，桌面软件不能混进去
        self.assertNotIn("/" + page.URL, {p["url"] for p in mod_figma.PLUGINS.values()})


if __name__ == "__main__":
    unittest.main()

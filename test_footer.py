"""全站页脚测试（离线）：python -m unittest test_footer"""
import re
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

from modules import site_footer

ROOT = Path(__file__).resolve().parent


class FooterTests(unittest.TestCase):
    def test_internal_links_exist(self):
        # 页脚里的站内网址都要是 app.py 里真有的页面
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        paths = set(re.findall(r'url_path="([^"]+)"', app))
        from modules import mod_claude_accounts, mod_figma, mod_kuaixiatu
        paths |= {p["url"] for p in mod_figma.PLUGINS.values()} | {mod_claude_accounts.URL, mod_kuaixiatu.URL}
        for _, links in site_footer.COLUMNS:
            for text, url in links:
                if url.startswith("/"):
                    with self.subTest(link=text):
                        self.assertIn(url.lstrip("/"), paths)

    def test_no_private_pages(self):
        urls = [u for _, links in site_footer.COLUMNS for _, u in links]
        for private in ("/pc", "/vpn", "/account"):
            self.assertNotIn(private, urls)

    def test_css_has_no_tags(self):
        self.assertNotIn("<", (site_footer.ASSETS / "footer.css").read_text(encoding="utf-8"))

    def test_renders(self):
        app = AppTest.from_string("from modules import site_footer\nsite_footer.render(with_style=True)").run(timeout=30)
        self.assertEqual(len(app.exception), 0)
        body = "".join(h.proto.body for h in app.get("html"))
        self.assertIn('class="sf"', body)
        self.assertIn("rako.im 版权所有", body)
        self.assertIn(f"tel:{site_footer.PHONE}", body)


if __name__ == "__main__":
    unittest.main()

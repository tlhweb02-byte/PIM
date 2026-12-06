"""张歌作品集（/zg）：静态文件齐全、没有外部脚本和 Figma 临时地址（离线）。"""
import re
import unittest
from pathlib import Path

ZG = Path(__file__).resolve().parent / "zg"


class TestZg(unittest.TestCase):
    def setUp(self):
        self.html = (ZG / "index.html").read_text(encoding="utf-8")
        self.css = (ZG / "zg.css").read_text(encoding="utf-8")
        self.js = (ZG / "zg.js").read_text(encoding="utf-8")

    def test_资源都存在(self):
        refs = set(re.findall(r'(?:src|href)="zg/([\w./-]+?)(?:\?v=\w+)?"', self.html))
        refs |= {"font/" + f for f in re.findall(r"url\(font/([\w.-]+?)\?v=", self.css)}
        self.assertGreater(len(refs), 100)
        self.assertEqual([], sorted(r for r in refs if not (ZG / r).is_file()))

    def test_二十四屏且不被收录(self):
        self.assertEqual(24, len(re.findall(r'<section class="sl ', self.html)))
        self.assertIn('<meta name="robots" content="noindex,nofollow">', self.html)  # 页面上有电话、邮箱

    def test_没有外部脚本和临时地址(self):
        text = self.html + self.css + self.js
        self.assertNotIn("figma.com/api/mcp/asset", text)  # Figma 临时素材地址 7 天后失效
        self.assertNotIn("figd_", text)
        self.assertFalse(re.findall(r'<script[^>]+src="https?:', self.html))
        self.assertFalse(re.findall(r"https?://", self.css))

    def test_字体是子集且不含商业字体(self):
        fonts = list((ZG / "font").glob("*.woff2"))
        self.assertGreater(len(fonts), 8)
        self.assertLess(sum(f.stat().st_size for f in fonts), 700_000)
        self.assertTrue((ZG / "font" / "OFL.txt").is_file())
        for f in fonts:  # Gotham 等商业字体没有网页授权，不要上传
            self.assertIsNone(re.search(r"gotham|pingfang|sfpro", f.name, re.I))

    def test_减少动态效果(self):
        self.assertIn("prefers-reduced-motion", self.js)
        self.assertIn(".rm ", self.css)


if __name__ == "__main__":
    unittest.main()

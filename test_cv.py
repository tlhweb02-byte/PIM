"""作品集页面（/cv）：静态文件齐全、没有带上令牌之类的敏感内容（离线）。"""
import re
import unittest
from pathlib import Path

CV = Path(__file__).resolve().parent / "cv"


class TestCv(unittest.TestCase):
    def setUp(self):
        self.text = "".join((CV / n).read_text(encoding="utf-8") for n in ("index.html", "cv.css", "late.css", "cv.js"))

    def test_资源都存在(self):
        refs = set(re.findall(r"/cv/([\w./-]+\.(?:webp|svg|jpg|css|js|woff2))", self.text))
        self.assertGreater(len(refs), 200)
        self.assertEqual([], sorted(r for r in refs if not (CV / r).is_file()))

    def test_没有外部脚本和令牌(self):
        self.assertNotIn("figd_", self.text)
        self.assertFalse(re.findall(r'<script[^>]+src="https?:', self.text))

    def test_导航锚点都存在(self):
        ids = set(re.findall(r' id="([\w-]+)"', self.text))
        self.assertEqual([], [a for a in re.findall(r'href="#([\w-]+)"', self.text) if a not in ids])

    def test_字体是子集且不含专有字体(self):
        fonts = list((CV / "font").glob("*.woff2"))
        self.assertGreater(len(fonts), 10)
        self.assertLess(sum(f.stat().st_size for f in fonts), 400_000)  # 只放子集，不要传整套字体
        self.assertTrue((CV / "font" / "OFL.txt").is_file())
        for f in fonts:  # 苹方、SF Pro、Gotham 没有网页授权，不要上传
            self.assertIsNone(re.search(r"pingfang|sfpro|sf-pro|gotham", f.name, re.I))

    def test_索引有五张卡片且电话写法统一(self):
        self.assertEqual(5, len(re.findall(r'class="icard ', self.text)))
        self.assertNotIn("176 738 59827", self.text)


if __name__ == "__main__":
    unittest.main()

"""作品集页面（/cv）：静态文件齐全、没有带上令牌之类的敏感内容（离线）。"""
import re
import unittest
from pathlib import Path

CV = Path(__file__).resolve().parent / "cv"


class TestCv(unittest.TestCase):
    def setUp(self):
        self.text = "".join((CV / n).read_text(encoding="utf-8") for n in ("index.html", "cv.css", "cv.js"))

    def test_资源都存在(self):
        refs = set(re.findall(r"/cv/([\w./-]+\.(?:webp|svg|jpg|css|js))", self.text))
        self.assertGreater(len(refs), 200)
        self.assertEqual([], sorted(r for r in refs if not (CV / r).is_file()))

    def test_没有外部脚本和令牌(self):
        self.assertNotIn("figd_", self.text)
        self.assertFalse(re.findall(r'<script[^>]+src="https?:', self.text))

    def test_导航锚点都存在(self):
        ids = set(re.findall(r' id="([\w-]+)"', self.text))
        self.assertEqual([], [a for a in re.findall(r'href="#([\w-]+)"', self.text) if a not in ids])


if __name__ == "__main__":
    unittest.main()

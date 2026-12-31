"""作品集页面（/cv，2026-12-31 起是 /cv3 的内容）：静态文件齐全、版本号对得上、没有带上令牌之类的敏感内容（离线）。

cv/ 没有放进代码仓库（原因见 .gitignore），没有这个目录的机器上整组跳过。"""
import hashlib
import re
import unittest
from pathlib import Path

CV = Path(__file__).resolve().parent / "cv"


@unittest.skipUnless((CV / "index.html").is_file(), "这台机器上没有 cv/")
class TestCv(unittest.TestCase):
    def setUp(self):
        self.text = "".join((CV / n).read_text(encoding="utf-8") for n in ("index.html", "cv.css", "late.css", "cv.js", "ugg3d.js", "kit.js"))

    def test_资源都存在(self):
        refs = set(re.findall(r"/cv/([\w./-]+\.(?:webp|svg|jpg|css|js|woff2))", self.text))
        self.assertGreater(len(refs), 200)
        self.assertEqual([], sorted(r for r in refs if not (CV / r).is_file()))

    def test_版本号对得上且不混用别的版本(self):  # 浏览器缓存 7 天，改了文件没换版本号会看到旧的
        for name, ver in set(re.findall(r"(?<!rako\.im)/cv/([\w./-]+\.(?:webp|svg|jpg|css|js|woff2))(\?v=\w+)?", self.text)):
            self.assertEqual(ver, "?v=" + hashlib.sha1((CV / name).read_bytes()).hexdigest()[:8], name)
        self.assertEqual([], re.findall(r"""["'(]/cv[23]/[^"')]*""", self.text))
        self.assertIn('content="https://rako.im/cv"', self.text)

    def test_没有外部脚本和令牌(self):
        self.assertNotIn("figd_", self.text)
        self.assertFalse(re.findall(r'<script[^>]+src="https?:', self.text))

    def test_导航锚点都存在(self):
        ids = set(re.findall(r' id="([\w-]+)"', self.text))
        self.assertEqual([], [a for a in re.findall(r'href="#([\w-]+)"', self.text) if a not in ids])

    def test_字体是子集且不含专有字体(self):
        fonts = list((CV / "font").glob("*.woff2"))
        self.assertGreater(len(fonts), 10)
        self.assertLess(sum(f.stat().st_size for f in fonts), 420_000)  # 只放子集，不要传整套字体
        self.assertTrue((CV / "font" / "OFL.txt").is_file())
        for f in fonts:  # 苹方、SF Pro、Gotham 没有网页授权，不要上传
            self.assertIsNone(re.search(r"pingfang|sfpro|sf-pro|gotham", f.name, re.I))

    def test_索引有五张卡片且电话写法统一(self):
        self.assertEqual(5, len(re.findall(r'class="icard ', self.text)))
        self.assertNotIn("176 738 59827", self.text)

    def test_深浅切换和主站入口(self):
        html, css = ((CV / n).read_text(encoding="utf-8") for n in ("index.html", "cv.css"))
        self.assertIn('localStorage.getItem("rako_theme")', html.split("<body>")[0])  # 先设主题再画，避免闪色
        self.assertIn('id="theme"', html)
        self.assertIn('href="/" aria-label="返回主站"', html)
        self.assertIn("html[data-theme=dark]{color-scheme:dark", css)
        for url in ("expand", "dam", "compress", "excel", "cutout", "Claude"):
            self.assertEqual(2, html.count(f'href="/{url}" target="_blank"'))  # 面板和结尾各一处
            self.assertIn(f'url_path="{url}"', (CV.parent / "app.py").read_text(encoding="utf-8"))

if __name__ == "__main__":
    unittest.main()

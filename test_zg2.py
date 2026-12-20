"""张歌电商设计作品集 2026（/zg2）：静态文件齐全、没有外部脚本和 Figma 临时地址（离线）。"""
import hashlib
import re
import unittest
from pathlib import Path

ZG = Path(__file__).resolve().parent / "zg2"


class TestZg2(unittest.TestCase):
    def setUp(self):
        self.html = (ZG / "index.html").read_text(encoding="utf-8")
        self.css = (ZG / "zg2.css").read_text(encoding="utf-8")
        self.js = (ZG / "zg2.js").read_text(encoding="utf-8")

    def test_资源都存在且版本号对得上(self):
        refs = set(re.findall(r'(?:src|srcset|href)="zg2/([\w./-]+?)\?v=(\w+)"', self.html))
        refs |= {("font/" + f, v) for f, v in re.findall(r"url\(font/([\w.-]+?)\?v=(\w+)\)", self.css)}
        self.assertGreater(len(refs), 80)
        for name, ver in sorted(refs):  # 浏览器缓存 7 天，改了文件没换版本号会看到旧的
            self.assertEqual(ver, hashlib.sha1((ZG / name).read_bytes()).hexdigest()[:8], name)

    def test_没有多余文件(self):
        names = {p.relative_to(ZG).as_posix() for p in ZG.rglob("*") if p.is_file() and ".bak-" not in p.name}
        extra = [n for n in names if n not in self.html and n not in self.css and n not in ("index.html", "font/OFL.txt")]
        self.assertEqual([], extra)

    def test_十六屏和目录一致且不被收录(self):
        ids = re.findall(r'<section class="sl [^"]*" id="([\w-]+)"', self.html)
        self.assertEqual(16, len(ids))
        self.assertEqual(ids, re.findall(r'<li><a href="#([\w-]+)">', self.html))
        self.assertIn('<meta name="robots" content="noindex,nofollow">', self.html)  # 页面上有电话、邮箱

    def test_样机固定显示首屏(self):  # 用户要求，2026-12-20：手机里的页面不跟随滚动
        homes = re.findall(r'<section class="sl k-home"[^>]*>.*?</section>', self.html, re.S)
        self.assertEqual(6, len(homes))
        for h in homes:
            self.assertNotIn("data-pin", h)
            self.assertLessEqual(len(re.findall(r"<img", h.split('class="scr"')[1].split('class="fr"')[0])) - 1, 2)  # 只带盖住一屏的切片
        self.assertRegex(self.css, r"\.ph \.win \.scr\{transform:none")

    def test_手机封面大图单独出图(self):  # 用桌面横图按高度铺满会放大 2.3 倍发糊（用户反馈，2026-12-20）
        for n in ("hero-ua-m", "hero-ugg-m"):
            m = re.search(rf'<source media="\(max-width:820px\)" srcset="zg2/img/{n}\.webp\?v=\w+" width="(\d+)"', self.html)
            self.assertGreaterEqual(int(m[1]), 1170)

    def test_封面封底静止(self):  # 用户要求，2026-12-20
        for i in ("cover", "end"):
            sec = re.search(rf'<section class="sl [^"]*" id="{i}".*?</section>', self.html, re.S)[0]
            self.assertNotIn("data-pin", sec)
            self.assertNotRegex(sec, r'class="[^"]*\b(rv|up)\b')
        self.assertNotRegex(self.css + self.js, r"\.m-(a|b|bg|y|h|l1|l2)\b|go-mark")

    def test_没有外部脚本和临时地址(self):
        text = self.html + self.css + self.js
        self.assertNotIn("figma.com", text)  # Figma 临时素材地址 7 天后失效
        self.assertNotIn("figd_", text)
        self.assertFalse(re.findall(r'<script[^>]+src="https?:', self.html))
        self.assertFalse(re.findall(r"https?://", self.css))

    def test_字体是子集且不含商业字体(self):
        fonts = list((ZG / "font").glob("*.woff2"))
        self.assertEqual(5, len(fonts))
        self.assertLess(sum(f.stat().st_size for f in fonts), 300_000)
        self.assertTrue((ZG / "font" / "OFL.txt").is_file())
        for f in fonts:  # Gotham 没有网页授权，用 Montserrat 代替
            self.assertIsNone(re.search(r"gotham|pingfang|sfpro", f.name, re.I))

    def test_减少动态效果和无脚本可读(self):
        self.assertIn("prefers-reduced-motion", self.js)
        self.assertIn(".rm ", self.css)
        self.assertNotRegex(self.css, r"(?m)^\.(rv|up)\{[^}]*opacity:0")  # 隐藏状态只能写在 .js 下


if __name__ == "__main__":
    unittest.main()

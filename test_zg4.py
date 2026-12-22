"""张歌电商视觉设计作品集 2026（/zg4）：静态文件齐全、没有外部脚本和 Figma 临时地址（离线）。"""
import hashlib
import re
import unittest
from pathlib import Path

ZG = Path(__file__).resolve().parent / "zg4"


class TestZg4(unittest.TestCase):
    def setUp(self):
        self.html = (ZG / "index.html").read_text(encoding="utf-8")
        self.css = (ZG / "zg4.css").read_text(encoding="utf-8")
        self.js = (ZG / "zg4.js").read_text(encoding="utf-8")

    def section(self, sid):
        return re.search(rf'<section class="sl [^"]*" id="{sid}".*?</section>', self.html, re.S)[0]

    def test_资源都存在且版本号对得上(self):
        refs = set(re.findall(r'(?:src|srcset|href)="zg4/([\w./-]+?)\?v=(\w+)"', self.html))
        refs |= {("font/" + f, v) for f, v in re.findall(r"url\(font/([\w.-]+?)\?v=(\w+)\)", self.css)}
        self.assertGreater(len(refs), 80)
        for name, ver in sorted(refs):  # 浏览器缓存 7 天，改了文件没换版本号会看到旧的
            self.assertEqual(ver, hashlib.sha1((ZG / name).read_bytes()).hexdigest()[:8], name)

    def test_没有多余文件(self):
        names = {p.relative_to(ZG).as_posix() for p in ZG.rglob("*") if p.is_file() and ".bak-" not in p.name}
        self.assertEqual([], sorted(n for n in names if n not in self.html and n not in self.css and n not in ("index.html", "font/OFL.txt")))

    def test_十九屏和目录一致且不被收录(self):
        ids = re.findall(r'<section class="sl [^"]*" id="([\w-]+)"', self.html)
        self.assertEqual(19, len(ids))
        self.assertEqual(ids, re.findall(r'<li><a href="#([\w-]+)">', self.html))
        self.assertEqual([f"{n:02d}&nbsp; / &nbsp;19" for n in range(1, 20)], re.findall(r'<button class="pg"[^>]*>(.*?)</button>', self.html))
        self.assertIn('<meta name="robots" content="noindex,nofollow">', self.html)  # 页面上有电话、邮箱

    def test_封面封底静止(self):
        for i in ("cover", "end"):
            self.assertNotIn("data-pin", self.section(i))
            self.assertNotRegex(self.section(i), r'class="[^"]*\b(rv|up|ln|rule|go)\b')

    def test_新稿的三处改动(self):
        cover = self.section("cover")
        self.assertIn("zg4/img/word.svg", cover)  # 大字是轮廓图，三张照片叠在上面
        self.assertEqual(3, len(re.findall(r"zg4/img/cover-[\w-]+\.webp", cover)))
        self.assertEqual(5, len(re.findall(r'<article class="ab[ "]', self.section("ai"))))
        self.assertIn("zg4/img/qr.webp", self.section("end"))

    def test_手机上_AI_版块铺满屏宽(self):
        # .pin 的居中会让新版浏览器按内容宽度收缩，被不换行的文案撑出屏幕
        self.assertIn(".wrap{width:auto;margin:0;justify-self:stretch;", self.css)

    def test_样机固定显示首屏(self):
        homes = re.findall(r'<section class="sl k-home".*?</section>', self.html, re.S)
        self.assertEqual(6, len(homes))
        for h in homes:
            self.assertNotIn("data-pin", h)
            self.assertEqual(1, len(re.findall(r'class="ph"><img [^>]+></div>', h)))

    def test_没有外部脚本和临时地址(self):
        text = self.html + self.css + self.js
        self.assertNotIn("figma.com", text)  # Figma 临时素材地址 7 天后失效
        self.assertNotIn("figd_", text)
        self.assertNotRegex(text, r"zg[23]?/")  # 各页面各用各的文件
        self.assertFalse(re.findall(r'<script[^>]+src="https?:', self.html))
        self.assertFalse(re.findall(r"https?://", self.css))

    def test_字体是子集且不含商业字体(self):
        fonts = list((ZG / "font").glob("*.woff2"))
        self.assertEqual(7, len(fonts))
        self.assertLess(sum(f.stat().st_size for f in fonts), 300_000)
        self.assertTrue((ZG / "font" / "OFL.txt").is_file())
        for f in fonts:  # Gotham 没有网页授权，用 Montserrat 代替
            self.assertIsNone(re.search(r"gotham|pingfang|sfpro", f.name, re.I))

    def test_减少动态效果和无脚本可读(self):
        self.assertIn("prefers-reduced-motion", self.js)
        self.assertIn(".rm ", self.css)
        self.assertNotRegex(self.css, r"(?m)^\.(rv|up|rule)\{[^}]*opacity:0")  # 隐藏状态只能写在 .js 下


if __name__ == "__main__":
    unittest.main()

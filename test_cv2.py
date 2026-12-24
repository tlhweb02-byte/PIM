"""作品集第二版（/cv2）：静态文件齐全、版本号对得上、没有混用 /cv 的文件，Nike 和 AI 提效两章的关键约定（离线）。"""
import hashlib
import re
import unittest
from pathlib import Path

CV2 = Path(__file__).resolve().parent / "cv2"
PAGES = ("index.html", "cv.css", "late.css", "cv.js", "ugg3d.js")


class TestCv2(unittest.TestCase):
    def setUp(self):
        self.files = {n: (CV2 / n).read_text(encoding="utf-8") for n in PAGES}
        self.text = "".join(self.files.values())
        self.html, self.css, self.js = (self.files[n] for n in ("index.html", "cv.css", "cv.js"))
        self.nike = self.html[self.html.index('id="nike"'):self.html.index('id="arena"')]
        self.ai = self.html[self.html.index('id="ai"'):self.html.index('id="end"')]

    def test_资源都存在且版本号对得上(self):
        refs = re.findall(r"(?<!rako\.im)/cv2/([\w./-]+\.(?:webp|svg|jpg|css|js|woff2))(\?v=\w+)?", self.text)
        self.assertGreater(len(refs), 300)
        for name, ver in sorted(set(refs)):  # 浏览器缓存 7 天，改了文件没换版本号会看到旧的
            self.assertEqual(ver, "?v=" + hashlib.sha1((CV2 / name).read_bytes()).hexdigest()[:8], name)

    def test_没有混用第一版的文件(self):  # 两个版本各用各的目录，改 /cv 不影响 /cv2
        self.assertEqual([], re.findall(r'["\'(]/cv/[^"\')]*', self.text))
        self.assertIn('content="https://rako.im/cv2"', self.html)

    def test_没有多余文件(self):
        names = {p.relative_to(CV2).as_posix() for p in CV2.rglob("*") if p.is_file() and ".bak-" not in p.name}
        self.assertEqual([], sorted(n for n in names if "/cv2/" + n not in self.text and n not in ("index.html", "font/OFL.txt")))

    def test_没有外部脚本和临时地址(self):
        for bad in ("figd_", "figma.com/api", "s3-alpha"):
            self.assertNotIn(bad, self.text)
        self.assertFalse(re.findall(r'<script[^>]+src="https?:', self.html))
        self.assertIn("noindex", re.search(r'<meta name="robots"[^>]+>', self.html)[0])  # 页面上有电话、邮箱

    def test_导航和索引都有新章节(self):
        ids = set(re.findall(r' id="([\w-]+)"', self.html))
        self.assertEqual([], [a for a in re.findall(r'href="#([\w-]+)"', self.html) if a not in ids])
        cards = re.findall(r'<a href="#(\w+)" class="icard .*?<i aria-hidden="true">(\d\d)</i>', self.html)
        self.assertEqual(list(zip(("ugg", "nike", "arena", "tumi", "rayban", "oakley"), ("01", "02", "03", "04", "05", "06"))), cards)
        self.assertIn('<a href="#ugg">UGG</a><a href="#nike">Nike</a>', self.html)
        self.assertIn('<a href="#oakley">Oakley</a><a href="#ai">AI</a>', self.html)
        self.assertRegex(self.html, r'<a href="#ai" class="aigo[^>]*><i aria-hidden="true">07</i>')

    def test_AI_章节的插件和六步对得上(self):
        # 导航标签、插件、总览卡片一一对应；脚本按 data-k 切换，少一个就会错位
        nav = re.findall(r'data-k="(\d)"><button type="button">([^<]+)</button>', self.ai)
        art = re.findall(r'<article class="ai-art ai-\w" id="ai-p(\d)" data-k="(\d)" data-title="([^"]+)"', self.ai)
        cards = re.findall(r'<a href="#ai-p(\d)" class="ai-cd.*?<b>([^<]+)</b>', self.ai)
        self.assertEqual(["表格转稿", "妙笔排图", "切图命名", "图层搬家"], [t for _, t in nav])
        self.assertEqual([(str(int(k) + 1), k, t) for k, t in nav], art)
        self.assertEqual([(i, t) for i, _, t in art], cards)
        flow = re.findall(r'<li data-k="(\d)" style="--c:[^"]+"><button type="button"><i>(\d)</i><b>([^<]+)</b>', self.ai)
        self.assertEqual([(str(i), str(i + 1), t) for i, t in enumerate(("派单", "规划", "制作", "审核", "返工", "收货"))], flow)

    def test_AI_章节的说明和出处(self):
        for s in ("商品和订单均为虚构", "截图均为演示数据", "cloud-cat-quota（MIT 许可）", "也不是 Anthropic 官方产品", "非官方软件"):
            self.assertIn(s, self.ai)
        # 「Rako 工作台」只指 work.rako.im 的派单系统，主站上的叫「网页工具」
        self.assertNotIn("设计与运营的自动化工具", self.html)
        self.assertNotIn("Rako Workbench", self.html)
        self.assertNotIn("教学手册》", self.ai)

    def test_楼层在长图里的位置(self):
        # data-y / data-h 是楼层在 nk_page1.webp（750×4679）里的位置，红框和手机滚动都按它算
        floors = [tuple(map(int, m)) for m in re.findall(r'<li data-k="(\d)" data-y="(\d+)" data-h="(\d+)">', self.nike)]
        self.assertEqual(list(range(7)), [k for k, _, _ in floors])
        self.assertIn('width="750" height="4679"', self.nike)
        end = 0
        for _, y, h in floors:
            self.assertGreaterEqual(y, end)
            end = y + h
        self.assertLessEqual(end, 4679)

    def test_不靠动画也能看全(self):
        # 钉住、叠放的规则都要带 .js 前缀：没有脚本、打印时是普通排版
        self.assertIn(".js .nk-ph figure{position:absolute", self.css)
        self.assertNotRegex(self.css, r"(?m)^\.nk-(ph|fl) figure\{position:absolute")
        self.assertIn(".js .ai-plug .ai-art{grid-area:1/1", self.css)
        self.assertIn(".js .ai-fl figure{position:absolute", self.css)
        self.assertNotRegex(self.css, r"(?m)^\.ai-(art|fl figure|nav)\{[^}]*(position:absolute|visibility:hidden)")
        self.assertIn("const sweep = ", self.js)  # 漏掉「进入视口」通知时的兜底

    def test_字体是子集且不含专有字体(self):
        fonts = list((CV2 / "font").glob("*.woff2"))
        self.assertGreater(len(fonts), 15)
        self.assertLess(sum(f.stat().st_size for f in fonts), 420_000)  # 两章新增的字大约 70 KB
        self.assertTrue((CV2 / "font" / "OFL.txt").is_file())
        for f in fonts:  # 苹方、SF Pro、Gotham 和 Nike 品牌字体没有网页授权，不要上传
            self.assertIsNone(re.search(r"pingfang|sfpro|sf-pro|gotham|futura|helvetica", f.name, re.I))


if __name__ == "__main__":
    unittest.main()

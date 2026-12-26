"""作品集第三版（/cv3，/cv2 的精简版）：静态文件齐全、版本号对得上、不混用 /cv 和 /cv2 的文件，合并章节后内容没有丢（离线）。

cv3/ 没有放进代码仓库（原因见 .gitignore），没有这个目录的机器上整组跳过。"""
import hashlib
import re
import struct
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CV2, CV3 = ROOT / "cv2", ROOT / "cv3"
PAGES = ("index.html", "cv.css", "late.css", "cv.js", "ugg3d.js", "kit.js")
NUM = re.compile(r"<b>(?:<svg.*?</svg>)?(?:<em[^>]*>)?([\d.,]+)(?:</em>)?<small>([^<]*)</small>")


def part(html, start, end):
    return html[html.index(f'id="{start}"'):html.index(f'id="{end}"')]


@unittest.skipUnless((CV3 / "index.html").is_file(), "这台机器上没有 cv3/")
class TestCv3(unittest.TestCase):
    def setUp(self):
        self.files = {n: (CV3 / n).read_text(encoding="utf-8") for n in PAGES}
        self.text = "".join(self.files.values())
        self.html, self.css, self.js = (self.files[n] for n in ("index.html", "cv.css", "cv.js"))
        self.old = (CV2 / "index.html").read_text(encoding="utf-8")
        self.nike, self.ai = part(self.html, "nike", "ai"), part(self.html, "ai", "ugg")
        self.dsc = part(self.html, "sport", "arena")
        self.ugg, self.arena, self.lux = part(self.html, "ugg", "sport"), part(self.html, "arena", "lux"), part(self.html, "lux", "more")

    def test_资源都存在且版本号对得上(self):
        refs = re.findall(r"(?<!rako\.im)/cv3/([\w./-]+\.(?:webp|svg|jpg|css|js|woff2))(\?v=\w+)?", self.text)
        self.assertGreater(len(refs), 300)
        for name, ver in sorted(set(refs)):  # 浏览器缓存 7 天，改了文件没换版本号会看到旧的
            self.assertEqual(ver, "?v=" + hashlib.sha1((CV3 / name).read_bytes()).hexdigest()[:8], name)

    def test_没有混用前两版的文件(self):  # 三个版本各用各的目录，改一个不影响别的
        self.assertEqual([], re.findall(r'["\'(]/cv2?/[^"\')]*', self.text))
        self.assertIn('content="https://rako.im/cv3"', self.html)

    def test_没有多余文件(self):
        names = {p.relative_to(CV3).as_posix() for p in CV3.rglob("*") if p.is_file() and ".bak-" not in p.name}
        self.assertEqual([], sorted(n for n in names if "/cv3/" + n not in self.text and n not in ("index.html", "font/OFL.txt")))

    def test_没有外部脚本和临时地址(self):
        for bad in ("figd_", "figma.com/api", "s3-alpha"):
            self.assertNotIn(bad, self.text)
        self.assertFalse(re.findall(r'<script[^>]+src="https?:', self.html))
        self.assertIn("noindex", re.search(r'<meta name="robots"[^>]+>', self.html)[0])  # 页面上有电话、邮箱

    def test_导航和索引(self):
        ids = re.findall(r' id="([\w-]+)"', self.html)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual([], [a for a in re.findall(r'href="#([\w-]+)"', self.html) if a not in ids])
        cards = re.findall(r'<a href="#(\w+)" class="icard .*?<i aria-hidden="true">(\d\d)</i>', self.html)
        order = ["nike", "ai", "ugg", "sport", "lux"]  # 用户定的：AI 提效紧跟在 Nike 后面（2026-12-24）；DESCENTE 和 Arena 合成「专业运动」（2026-12-25）
        self.assertEqual([(n, f"0{k}") for k, n in enumerate(order, 1)], cards)
        self.assertEqual(["nike", "ai", "ugg", "sport", "arena", "lux"], re.findall(r'<section class="brand[^>]* id="(\w+)"', self.html))  # Arena 是「专业运动」里的第二个封面
        self.assertIn('<a href="#index">索引</a><a href="#nike">Nike</a><a href="#ai">AI</a><a href="#ugg">UGG</a><a href="#sport">运动</a><a href="#lux">配饰</a><a href="#contact">联系</a>', self.html)

    def test_封面的贴纸(self):
        # 用户定的（2026-12-24）：Gemini 换成 Claude，去掉 Arena、C4D、Midjourney，Nike 不要底色
        top = self.html[(i := self.html.index('id="top"')):self.html.index("</section>", i)]
        chips = re.findall(r'<span class="chip c-(\w+)" [^>]*><img src="/cv3/svg/chip_(\w+)\.svg\?v=\w+" [^>]*alt="([^"]+)"', top)
        self.assertEqual({"UGG", "Claude", "Ray-Ban", "TUMI", "Figma", "Nike", "Oakley"}, {alt for _, _, alt in chips})
        self.assertEqual((7, 7), (len(chips), top.count('class="chip')))
        self.assertEqual([], [(a, b) for a, b, _ in chips if a != b])
        for bad in ("Arena", "arena", "DESCENTE", "Cinema", "c4d", "Midjourney", "_mj", "emini"):
            self.assertNotIn(bad, top)
        nike = (CV3 / "svg" / "chip_nike.svg").read_text(encoding="utf-8")
        self.assertEqual((1, 0), (nike.count("<path"), nike.count("<rect")))  # 只有对勾，没有底
        self.assertIn("html[data-theme=dark] :is(.c-nike,.c-oakley) img{filter:invert(1)", self.css)  # 黑色标志在深色主题里反白

    def test_换章的收尾和编号(self):
        # 用户觉得换章太突然（2026-12-24）：章末半屏收尾，底色过渡，下一章的封面从小卡片长到满屏。用户看过样子后铺到全篇
        got = re.findall(r'<section class="seam to-(\w+)">.*?</i>(\d\d) [^<]+</p>.*?<a class="seam-n rv" href="#(\w+)".*?<b>(?:<i>(\d\d)</i>)?', self.html, re.S)
        self.assertEqual([("ai", "01", "ai", "02"), ("ugg", "02", "ugg", "03"), ("sport", "03", "sport", "04"), ("lux", "04", "lux", "05"), ("more", "05", "contact", "")], got)
        self.assertEqual([("nike", "01"), ("ai", "02"), ("ugg", "03"), ("sport", "04"), ("arena", "04"), ("lux", "05")], re.findall(r'id="(\w+)" data-no="(\d\d) / 05"', self.html))
        self.assertEqual(["nike", "ai", "ugg", "sport", "arena", "lux"], re.findall(r'<div class="chapter from to-(\w+)', self.html))  # 六个封面都会从小卡片长到满屏
        self.assertIn('<section class="index to-nike"', self.html)
        self.assertEqual(["Part 03", "Part 04"], re.findall(r'class="part-no">(Part \d\d)<', self.html))  # 和索引的编号一致
        self.assertIn("doors.forEach(door)", self.js)

    def test_移走的内容没有再出现(self):  # 用户在设计稿里移走了：UGG 的「目标一」工具箱、AI 大赛、扫码下载、结尾的培训
        for bad in ('id="end"', "goal1", "award", 'class="scan"', "工具箱", "入围", "决赛", "扫码", "lanzou", "使用密码", "培训现场照片", "培训教案"):
            self.assertNotIn(bad, self.html)
        # 剩下的三个目标顺成一、二、三（标题是 svg，序号在 alt 和小标签里各写一遍）
        self.assertEqual(["一", "二", "三"], re.findall(r'alt="目标(.) ', self.ugg))
        self.assertEqual(["1", "2", "3"], re.findall(r">target (\d)<", self.ugg))

    def test_三个配饰品牌合成一章(self):
        self.assertEqual(6, self.html.count('<div class="chapter'))  # Nike、AI 提效、UGG、DESCENTE、Arena、高端配饰
        for b in ("tumi", "rayban", "oakley"):
            self.assertIn(f'id="{b}"', self.lux)
            self.assertIn(f'<a class="lx-go" href="#{b}"', self.lux)

    def test_DESCENTE_和_Arena_合成一章(self):
        # 用户要求（2026-12-25）：加入 DESCENTE，和 Arena 合成第 04 章；个人简介也写上。内容和作品集设计稿第 36～44 屏对应；用户又要求突出个人思考，加了设计判断
        self.assertIn("负责 UGG/迪桑特/Arena 品牌的平台用户体验", self.html)
        self.assertNotIn("UGG/Arena", self.html)
        for s in ("DESCENTE 微信小程序", "五张专题页", "滑雪手册", "一次联名", "满减活动", "儿童分类页", "先想清楚用户要做什么决定", "价格放在哪里", "裁切时先保什么", "联名红一路往后退"):
            self.assertIn(s, self.dsc)
        count = lambda g: self.dsc.count(f'data-lb="{g}"')
        self.assertEqual([3, 5, 8, 9, 3, 8, 5], [count(g) for g in ("dsc_v", "dsc_p", "dsc_s", "dsc_at", "dsc_red", "dsc_c", "dsc_k")])
        self.assertEqual([], NUM.findall(self.dsc))  # 没有拿到 DESCENTE 的业绩数据，不要套用别的品牌的
        self.assertNotIn("季秉威", self.html)
        self.assertNotIn("杨灿芳", self.html)

    def test_数字和第二版一致(self):  # 业绩数字不要在这里改；/cv2 改了数字，要重新生成 /cv3
        a, b = set(NUM.findall(self.old)), set(NUM.findall(self.html))
        self.assertGreater(len(a), 30)
        # 30% 工时和 0% 错误率写在移走的「目标一」里；¥300 是「三件事」那一屏配图上的示意，整屏换成了 NIKE UI Kit
        self.assertEqual({("30", "%"), ("0", "%"), ("300", "¥")}, a - b)
        self.assertEqual(set(), b - a)

    def test_Nike_只加不减(self):  # 用户要求大牌子篇幅多一点
        old, n = re.subn(r'<section class="nk-top nk-rules">.*?</section>', "", part(self.old, "nike", "arena"), flags=re.S)
        self.assertEqual(1, n)  # 「贯穿所有楼层的三件事」用户觉得太简单，换成了 NIKE UI Kit 四屏，见下一条
        imgs = lambda s: set(re.findall(r"/((?:img|svg)/[\w.-]+\.(?:webp|svg))", s))
        self.assertEqual(set(), imgs(old) - imgs(self.nike))
        self.assertEqual([], [t for t in re.findall(r">([^<>]*[\u4e00-\u9fff][^<>]*)<", old) if t not in self.nike])
        self.assertEqual(7, len(set(re.findall(r"/img/(kv_\w+)\.webp", self.nike))))
        self.assertEqual(4, len(set(re.findall(r"/img/(nk_t\d)\.webp", self.nike))))
        self.assertNotIn("nk-lay", self.nike)  # 鞋款平铺照：不是设计稿，和活动无关，用户觉得莫名其妙

    def test_NIKE_UI_Kit_和规范一致(self):
        # 用户要求（2026-12-24）：「三件事」那一屏「有点简单」，换成自己的 NIKE UI Kit。数值和说明都照设计稿里的规范，不要在这里改
        a = self.nike.index('<section class="nk-top kt kt-hero">')
        kit = self.nike[a:self.nike.index("</section>", self.nike.index('<section class="kt kt-doc">'))]
        self.assertEqual(["nk-top kt kt-hero", "kt kt-spec", "kt kt-wall", "kt kt-doc"], re.findall(r'<section class="([^"]+)"', kit))
        self.assertNotIn("三件事", self.html)
        high = [33, 50, 75, 100, 125, 145, 195, 240, 290, 340, 363, 484, 645]
        self.assertEqual(high, [int(y) for y in re.findall(r'<i style="--y:(\d+)"[^>]*>\1</i>', kit)])
        self.assertIn(f'max="{len(high) - 1}" step="1" value="{high.index(484)}"', kit)  # 滑块一格对应一档
        for s in ("363 × 484", "726 × 968", "1125 × 1452", "#111111", "#FFFFFF", "图中的文案和价格是组件占位内容"):
            self.assertIn(s, kit)
        self.assertEqual(["#FF5000", "#1000FF", "#FF0012"], re.findall(r"<span>(#[0-9A-F]{6})</span><b>(?:NIKE|KIDS|JORDAN)</b>", kit))
        self.assertEqual([f"{k:02}" for k in range(1, 11)], re.findall(r'<li(?: class="on")?><button type="button"><i>(\d\d)</i><b>[^<]+</b></button><figure><img src="/cv3/img/kt_doc\1\.webp', kit))
        self.assertEqual(9, kit.count('data-lb="nike_kit"'))
        # 交互单独一个文件，快看到时才加载
        self.assertRegex(self.js, r'import\("/cv3/kit\.js\?v=\w{8}"\)')
        self.assertIn("export function mount(", self.files["kit.js"])
        self.assertIn("[[363, 2], [375, 3]]", self.files["kit.js"])  # 天猫 363 宽按 2 倍导出，京东 375 宽按 3 倍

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
        # 钉住、叠放、裁切的规则都要带 .js 前缀：没有脚本时是普通排版
        for rule in (".js .nk-ph figure{position:absolute", ".js .ai-plug .ai-art{grid-area:1/1", ".js .ai-fl figure{position:absolute", ".js .ra button{clip-path:", ".js .kt-dl figure{position:absolute", ".js .kt-run.clip img{clip-path:"):
            self.assertIn(rule, self.css)
        self.assertNotRegex(self.css, r"(?m)^\.(nk-(ph|fl)|kt-dl) figure\{position:absolute")
        self.assertNotRegex(self.css, r"(?m)^\.ai-(art|fl figure|nav)\{[^}]*(position:absolute|visibility:hidden)")
        self.assertIn("const sweep = ", self.js)  # 漏掉「进入视口」通知时的兜底

    def test_裁掉的图会提前取(self):
        # 展开前被裁掉的图，浏览器要等动画开始才去取；soon 在版块离屏幕三屏时先取。名单里的版块改了名要一起改
        names = re.search(r'\$\$\("([^"]+)"\)\.forEach\(\(el\) => soon\.observe\(el\)\)', self.js)[1].split(",")
        self.assertGreaterEqual(len(names), 7)
        for n in names:
            self.assertRegex(self.html, rf'class="[^"]*(?<![\w-]){re.escape(n[1:])}(?![\w-])', n)
        self.assertIn('{ rootMargin: "150% 0px 300%" }', self.js)
        # 从底栏跳转时目标那一章先取：浏览器自带的懒加载会顺带取上一章末尾的几十张图，不调优先级要排在它们后面
        self.assertIn('lock = marks.indexOf(t); first(el);', self.js)
        # 五章封面和结尾页的标题在首屏取完后先取好，从底栏直接跳过去时标志不会晚出来
        self.assertIn("""[".blogo[loading=lazy],.bye img[loading=lazy]", ".brand img[loading=lazy]", '.art img[loading=lazy][src*=".svg"]'].forEach(""", self.js)
        self.assertIn('addEventListener("load", covers)', self.js)
        for n in ("blogo", "bye", "brand", "art"):
            self.assertRegex(self.html, rf'class="[^"]*(?<![\w-]){n}(?![\w-])', n)

    def test_长图用小图点开看原图(self):
        # 长图在页面上只显示一两百像素宽，用小图；点开后换成 data-full 里的原图。两张图比例要一致，换的时候才不会跳
        size = lambda n: struct.unpack("<HH", (d := (CV3 / "img" / n).read_bytes())[(i := d.index(b"\x9d\x01\x2a") + 3):i + 4])
        pairs = re.findall(r'src="/cv3/img/([\w-]+)-s\.webp\?v=\w+" data-full="/cv3/img/([\w-]+)\.webp\?v=\w+"', self.html)
        self.assertEqual(24, len(pairs))
        self.assertEqual(len(pairs), self.html.count("data-full="))
        for a, b in pairs:
            self.assertEqual(a, b)
            (w, h), (fw, fh) = size(f"{a}-s.webp"), size(f"{b}.webp")
            self.assertLess(w, fw * .8, a)
            self.assertAlmostEqual(h / w, fh / fw, delta=.02, msg=a)
        self.assertIn("big.src = im.src; sharp(im, big);", self.js)
        # 楼层图不是长图，看大图时按 data-w（原图的宽）摆，小图换成原图时才不会突然变大
        wide = re.findall(r'data-full="/cv3/img/([\w-]+)\.webp\?v=\w+" data-w="(\d+)"', self.html)
        self.assertEqual({n for n, _ in pairs if n.startswith("kt_f_")}, {n for n, _ in wide})
        self.assertEqual([], [n for n, w in wide if size(f"{n}.webp")[0] != int(w)])
        self.assertIn("big.style.width = im.dataset.w ?", self.js)

    def test_手机横滑的图会提前取(self):
        # 旧一点的手机浏览器懒加载不管横向，靠 ahead 提前取后一张；每个有圆点页码的横滑区都要登记
        self.assertEqual(1, self.js.count("const ahead = new IntersectionObserver("))
        self.assertIn('ahead.observe(row); tip.className = "swipe";', self.js)
        self.assertLess(self.js.index("const ahead = "), self.js.index("ahead.observe(row)"))

    def test_字体是子集且不含专有字体(self):
        fonts = list((CV3 / "font").glob("*.woff2"))
        self.assertGreater(len(fonts), 15)
        self.assertLess(sum(f.stat().st_size for f in fonts), 420_000)
        self.assertTrue((CV3 / "font" / "OFL.txt").is_file())
        for f in fonts:  # 苹方、SF Pro、Gotham 和 Nike 品牌字体没有网页授权，不要上传
            self.assertIsNone(re.search(r"pingfang|sfpro|sf-pro|gotham|futura|helvetica", f.name, re.I))


if __name__ == "__main__":
    unittest.main()

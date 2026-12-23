"""入口页换标题 / 图标 / 中文提示的测试：python -m unittest test_brand"""
import importlib.util
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree

from PIL import Image

from tools import brand_frontend as bf

ASSETS = bf.ROOT / "assets"
STATIC = Path(importlib.util.find_spec("streamlit").origin).parent / "static"


class BrandTests(unittest.TestCase):
  def setUp(self):
    tmp = tempfile.TemporaryDirectory()
    self.addCleanup(tmp.cleanup)
    self.dir = Path(tmp.name)
    for name in ("index.html", "favicon.png"):
      src = STATIC / f"{name}.orig-streamlit"
      (self.dir / name).write_bytes((src if src.exists() else STATIC / name).read_bytes())

  def page(self):
    return (self.dir / "index.html").read_text(encoding="utf-8")

  def test_installed_version_fully_replaced(self):
    self.assertEqual(bf.apply(self.dir, ASSETS), [])  # 当前安装的 Streamlit 每一处都能替换上
    page = self.page()
    self.assertIn(f"<title>{bf.HOME_TITLE}</title>", page)
    self.assertNotIn("<title>Streamlit</title>", page)
    self.assertIn("Copyright (c) Streamlit", page)  # 许可证要求保留的版权声明
    self.assertIn('<div id="root"></div>', page)
    self.assertIn('<meta name="description"', page)
    self.assertIn('content="https://rako.im/og.png"', page)
    self.assertNotIn("canonical", page)  # 所有网址共用入口页，写死首页会让其他页面不被收录
    self.assertLess(page.index('html[data-splash="on"]'), page.index('<div id="root">'))
    self.assertIn("__pimZhDialog", page)
    self.assertIn("__rakoTheme", page)  # 深色 / 浅色开关
    self.assertIn('=== "light" ? "light" : "dark"', page)  # 默认深色（用户要求）
    self.assertLess(page.index("__rakoTheme"), page.index('<div id="root">'))
    self.assertIn("__rakoGlass", page)  # 液态玻璃
    self.assertIn("Copyright (c) 2026 zminbo1", page)  # 移植来源的 MIT 声明
    self.assertNotIn("<", (ASSETS / "glass.css").read_text(encoding="utf-8"))  # 有尖括号标签时 st.html 会丢掉整段样式
    self.assertIn("__rakoIntro", page)  # 首页加载动画
    self.assertIn("intro.start()", page)
    self.assertNotIn("__LOGO_WIDE__", page)  # 占位已换成图片本身，加载时不用再等下载
    self.assertIn("data:image/svg+xml;base64,", page)
    self.assertIn("__pimNav", page)  # 导航毛玻璃的滚动监听
    self.assertEqual((self.dir / "favicon.png").read_bytes(), (ASSETS / "favicon.png").read_bytes())

  def test_idempotent_and_survives_upgrade(self):
    bf.apply(self.dir, ASSETS)
    first = self.page()
    bf.apply(self.dir, ASSETS)
    self.assertEqual(self.page(), first)
    original = (self.dir / "index.html.orig-streamlit").read_text(encoding="utf-8")
    self.assertNotIn(bf.MARK, original)
    upgraded = original.replace('<div id="root">', '<div id="root" data-v="2">')  # 升级后换成新的原始文件
    (self.dir / "index.html").write_text(upgraded, encoding="utf-8")
    bf.apply(self.dir, ASSETS)
    self.assertIn('data-v="2"', self.page())
    self.assertIn(bf.MARK, self.page())

  def test_unknown_structure_is_skipped(self):
    page, missed = bf.brand("<html><head></head></html>", "1")
    self.assertIn(bf.MARK, page)
    self.assertIn("<title>Streamlit</title>", missed)

  def test_nothing_shows_before_home_ready(self):
    from modules import mod_home
    splash = (ASSETS / "splash.html").read_text(encoding="utf-8")
    self.assertIn('html[data-splash="on"] :is(#root, #root *, .rako-theme) { visibility: hidden !important; }', splash)
    for text in (mod_home.SECTIONS[0][2], mod_home.CTA["AI 服务"], mod_home.TRIAL[1]):  # 不提前透出第一屏文案（用户要求）
      self.assertNotIn(text, splash)

  def test_seo_files(self):
    seo = bf.ROOT / "seo"
    self.assertIn("Sitemap: https://rako.im/sitemap.xml", (seo / "robots.txt").read_text(encoding="utf-8"))
    urls = [e.text for e in ElementTree.parse(seo / "sitemap.xml").iter() if e.tag.endswith("loc")]
    self.assertIn("https://rako.im/", urls)
    for private in ("/pc", "/vpn", "/gen-log", "/cv", "/stats", "/account"):  # 要登录或要口令的不写进去
      self.assertNotIn("https://rako.im" + private, urls)
    with Image.open(seo / "og.png") as im:
      self.assertEqual((im.format, im.size), ("PNG", (1200, 630)))

  def test_icon_is_png(self):
    with Image.open(ASSETS / "favicon.png") as im:
      self.assertEqual((im.format, im.size), ("PNG", (64, 64)))


if __name__ == "__main__":
  unittest.main()

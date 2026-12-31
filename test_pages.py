"""页面冒烟测试与图片压缩回归测试：python -m unittest test_pages。"""
import io
import os
import re
import unittest
import zipfile
from pathlib import Path

from PIL import Image
from streamlit.testing.v1 import AppTest

from modules.mod_05_compress import compress_files

APP = str(Path(__file__).resolve().parent / "app.py")

PAGES = {
    "modules.mod_07_excel": "表格转化",
    "modules.mod_05_compress": "图片压缩",
    "modules.baozun_expand.app": "智能扩图",
    "modules.baozun_dam.app": "素材生成",
    "modules.mod_fonts": "品牌字体",
    "modules.mod_stats": "数据统计",
    "modules.mod_pc": "电脑开关",
    "modules.mod_vpn": "VPN 订阅",
    "modules.mod_ai": "AI 服务",
    "modules.mod_claude": "Claude 检测",
    "modules.mod_gpt": "ChatGPT 检测",
    "modules.mod_split": "分流测试",
}


def _jpg(size=(1200, 1200)):
    import random
    img = Image.new("RGB", size)
    img.putdata([(random.randrange(256),) * 3 for _ in range(size[0] * size[1])])
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=100)
    return buf.getvalue()


class PageTests(unittest.TestCase):
    def test_every_page_renders(self):
        for module, title in PAGES.items():
            with self.subTest(module=module):
                app = AppTest.from_string(f"from {module} import render_ui\nrender_ui()").run(timeout=30)
                self.assertEqual(len(app.exception), 0)
                self.assertEqual(app.title[0].value, title)

    def test_app_navigation_runs(self):
        # 模拟已登录用户（否则只显示登录页），并跳过宝尊 DAM 后台预热，不连真实接口
        script = (
            "from unittest import mock\n"
            "from modules import auth\n"
            "from modules.baozun_dam import app as dam\n"
            "mock.patch.object(auth, 'current_user', return_value={'username': '测试'}).start()\n"
            "mock.patch.object(dam, 'get_dam_api', return_value=None).start()\n"
            f"exec(compile(open({APP!r}, encoding='utf-8').read(), {APP!r}, 'exec'),"
            f" {{'__file__': {APP!r}, '__name__': '__main__'}})\n"
        )
        app = AppTest.from_string(script).run(timeout=30)
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(app.title[0].value, "Rako 工作台")
        # 首页每个章节都有标题，并带粒子脚本
        self.assertEqual([h.value for h in app.header], ["浣客 :rainbow[AI]", "浣客生图", "浣客软件库", "作品集", "表格转化"])


class PcAccessTests(unittest.TestCase):
    """/pc 只有 longhui 能用"""

    def _pc_pages(self, username):
        user = {"username": username} if username else None
        script = (
            "from unittest import mock\n"
            "import streamlit as st\n"
            "from modules import auth, mod_pc\n"
            "from modules.baozun_dam import app as dam\n"
            "def nav(pages, **kw):\n"
            "    st.session_state['pc'] = [(p.title, p._page is mod_pc.render_ui, p._visibility)\n"
            "                              for ps in pages.values() for p in ps if p.url_path == 'pc']\n"
            "    return mock.Mock()\n"
            f"with mock.patch.object(auth, 'current_user', return_value={user!r}), \\\n"
            "     mock.patch.object(dam, 'get_dam_api'), mock.patch.object(st, 'navigation', nav):\n"
            f"    exec(compile(open({APP!r}, encoding='utf-8').read(), {APP!r}, 'exec'),"
            f" {{'__file__': {APP!r}, '__name__': '__main__'}})\n"
        )
        app = AppTest.from_string(script).run(timeout=30)
        self.assertEqual(len(app.exception), 0, app.exception)
        return app.session_state["pc"]

    def test_owner_sees_it(self):
        self.assertEqual(self._pc_pages("longhui"), [("电脑开关", True, "visible")])

    def test_other_users_have_no_page(self):
        for name in ("MR WANG", "longhui2", "Longhui", "long hui"):
            self.assertEqual(self._pc_pages(name), [], name)

    def test_guest_only_gets_login(self):
        self.assertEqual(self._pc_pages(None), [("电脑开关", False, "hidden")])


class WorkEntryTests(unittest.TestCase):
    """工作台入口（导航「Rako 工作台」和首页第二屏「开始使用」）所有人可见，包括未登录的访客"""

    def _entries(self, username):
        """返回 (导航里指向工作台的项, 首页上指向工作台的按钮)"""
        user = {"username": username} if username else None
        script = (
            "from unittest import mock\n"
            "import streamlit as st\n"
            "from modules import auth\n"
            "from modules.baozun_dam import app as dam\n"
            "real = st.navigation\n"
            "def nav(pages, **kw):\n"
            "    st.session_state['work'] = [(g, p.title) for g, ps in pages.items()\n"
            "                                for p in ps if p.is_external and 'work.rako.im' in p.external_url]\n"
            "    return real(pages, **kw)\n"
            f"with mock.patch.object(auth, 'current_user', return_value={user!r}), \\\n"
            "     mock.patch.object(dam, 'get_dam_api', return_value=None), mock.patch.object(st, 'navigation', nav):\n"
            f"    exec(compile(open({APP!r}, encoding='utf-8').read(), {APP!r}, 'exec'),"
            f" {{'__file__': {APP!r}, '__name__': '__main__'}})\n"
        )
        app = AppTest.from_string(script).run(timeout=30)
        self.assertEqual(len(app.exception), 0, app.exception)
        self.assertEqual(app.title[0].value, "Rako 工作台")  # 第二屏标题对所有人保留
        buttons = [e.proto.label for e in app.get("page_link") if "work.rako.im" in e.proto.page]
        return app.session_state["work"], buttons

    def test_everyone_sees_it(self):
        for name in ("longhui", "MR WANG", None):
            self.assertEqual(self._entries(name), ([("", "Rako 工作台")], ["开始使用"]), name)


class CvEntryTests(unittest.TestCase):
    """导航里的作品集入口所有人可见，包括未登录的访客"""

    def _cv_entries(self, username):
        user = {"username": username} if username else None
        script = (
            "from unittest import mock\n"
            "import streamlit as st\n"
            "from modules import auth\n"
            "from modules.baozun_dam import app as dam\n"
            "def nav(pages, **kw):\n"
            "    st.session_state['cv'] = [(g, p.title, p.external_url) for g, ps in pages.items()\n"
            "                              for p in ps if p.is_external and p.external_url.endswith('/cv')]\n"
            "    return mock.Mock()\n"
            f"with mock.patch.object(auth, 'current_user', return_value={user!r}), \\\n"
            "     mock.patch.object(dam, 'get_dam_api'), mock.patch.object(st, 'navigation', nav):\n"
            f"    exec(compile(open({APP!r}, encoding='utf-8').read(), {APP!r}, 'exec'),"
            f" {{'__file__': {APP!r}, '__name__': '__main__'}})\n"
        )
        app = AppTest.from_string(script).run(timeout=30)
        self.assertEqual(len(app.exception), 0, app.exception)
        return app.session_state["cv"]

    def test_everyone_sees_it(self):
        for name in ("longhui", "MR WANG", None):
            self.assertEqual(self._cv_entries(name), [(":material/apps: 更多", "作品集", "https://rako.im/cv")], name)


class NavGroupTests(unittest.TestCase):
    """AI 服务和检测类页面收在「更多」最前面，智能扩图和图像工具收在「浣客生图」；悬停脚本按分组名里的图标认按钮"""

    def test_groups(self):
        script = (
            "from unittest import mock\n"
            "import streamlit as st\n"
            "from modules import auth\n"
            "from modules.baozun_dam import app as dam\n"
            "def nav(pages, **kw):\n"
            "    st.session_state['nav'] = {g: [p.title for p in ps] for g, ps in pages.items()}\n"
            "    return mock.Mock()\n"
            "with mock.patch.object(auth, 'current_user', return_value={'username': 'longhui'}), \\\n"
            "     mock.patch.object(dam, 'get_dam_api'), mock.patch.object(st, 'navigation', nav):\n"
            f"    exec(compile(open({APP!r}, encoding='utf-8').read(), {APP!r}, 'exec'),"
            f" {{'__file__': {APP!r}, '__name__': '__main__'}})\n"
        )
        app = AppTest.from_string(script).run(timeout=30)
        self.assertEqual(len(app.exception), 0, app.exception)
        nav = app.session_state["nav"]
        self.assertNotIn(":material/auto_awesome: AI 服务", nav)
        self.assertEqual(nav[":material/apps: 更多"][:8], ["AI 服务", "Claude 检测", "Claude 检测", "ChatGPT 检测", "分流测试", "模型指纹检测", "Agent 编程榜", "作品集"])
        self.assertEqual(nav[""], ["首页", "Rako 工作台", "表格转化", "longhui"])
        # 检测类页面收在「AI 服务」的二级菜单：nav.js、motion.css 按网址结尾认，改网址要同步
        from modules import mod_ai
        for name in ("nav.js", "motion.css"):
            with open(os.path.join(os.path.dirname(APP), "assets", name), encoding="utf-8") as f:
                text = f.read()
            for end in ("/Claude", "/gpt", "/split", "/model-fingerprint/#lab", "/leaderboard/agent/code"):
                self.assertIn(f'"{end}"', text, name)
        self.assertTrue(mod_ai.FINGERPRINT_URL.endswith("/model-fingerprint/#lab"))
        self.assertTrue(mod_ai.ARENA_URL.endswith("/leaderboard/agent/code"))
        self.assertEqual(nav[":material/photo_library: 浣客生图"], ["智能扩图", "素材生成", "一键抠图", "图层拆分", "高清放大", "图片压缩"])
        self.assertEqual(nav[":material/extension: 浣客软件库"], ["浣客·图层搬家", "浣客·妙笔排图", "浣客·表格转稿", "浣客·切图命名", "Claude 账号总览", "快下图"])
        self.assertNotIn("浣客软件库", nav[""])
        # 菜单按所属软件分三组：组名加在每组第一项上面（motion.css 按网址认），顺序和上面一致
        with open(os.path.join(os.path.dirname(APP), "assets", "motion.css"), encoding="utf-8") as f:
            css = f.read()
        self.assertEqual(re.findall(r'a\[href\$="(/[a-z-]+)"\]\)::before \{ content: "([^"]+)"', css),
                         [("/figma", "Figma 插件"), ("/claude-accounts", "Orca 插件"), ("/kuaixiatu", "独立软件")])
        self.assertNotIn("<", css)


class BrandNameTests(unittest.TestCase):
    """生图相关页面不出现「宝尊」字样：检查代码里的字符串（注释、文档、日志和识别邮件的关键词除外）"""

    def test_no_baozun_in_text(self):
        import ast
        import glob
        bad = []
        for path in [APP] + glob.glob(os.path.join(os.path.dirname(APP), "modules", "baozun_*", "*.py")):
            with open(path, encoding="utf-8") as f:
                tree = ast.parse(f.read())
            skip = set()
            for n in ast.walk(tree):
                body = getattr(n, "body", None)
                if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and body and isinstance(body[0], ast.Expr):
                    skip.add(id(body[0].value))
                if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "print":
                    skip.update(id(c) for c in ast.walk(n))
            for n in ast.walk(tree):
                if (isinstance(n, ast.Constant) and isinstance(n.value, str) and "宝尊" in n.value and id(n) not in skip
                        and n.value != "宝尊" and "UAC|宝尊|baozun" not in n.value):
                    bad.append((os.path.basename(path), n.lineno, n.value))
        self.assertEqual(bad, [])

    def test_remote_message_filtered(self):
        from modules.baozun_expand.app import public
        self.assertEqual(public(ValueError("宝尊服务繁忙")), "平台服务繁忙")


class FontsPageTests(unittest.TestCase):
    def test_download_link_is_baidu_pan(self):
        from modules.mod_fonts import FONT_DOWNLOAD_URL
        app = AppTest.from_string("from modules.mod_fonts import render_ui\nrender_ui()").run(timeout=30)
        self.assertEqual(len(app.exception), 0)
        self.assertTrue(FONT_DOWNLOAD_URL.startswith("https://pan.baidu.com/s/19twFj8pWxlj2SzWHMNLxTA"))
        self.assertIn("tcss", app.caption[0].value)


class CompressTests(unittest.TestCase):
    def test_images_and_zip_in_one_upload(self):
        inner = io.BytesIO()
        with zipfile.ZipFile(inner, "w") as zf:
            zf.writestr("款式A/主图.jpg", _jpg())
            zf.writestr("款式A/说明.txt", b"hello")
            zf.writestr("__MACOSX/._x", b"junk")

        out, logs, count, saved = compress_files(
            [("单图.jpg", _jpg()), ("素材.zip", inner.getvalue())], target_kb=100
        )
        names = sorted(zipfile.ZipFile(io.BytesIO(out)).namelist())
        self.assertEqual(names, [
            "compressed_images/单图.jpg",
            "compressed_images/款式A/主图.jpg",
            "compressed_images/款式A/说明.txt",
        ])
        self.assertEqual(count, 2)
        self.assertGreater(saved, 0)
        self.assertEqual(len(logs), 3)

    def test_small_image_kept_as_is(self):
        small = _jpg((50, 50))
        out, _, count, saved = compress_files([("小图.jpg", small)], target_kb=500)
        self.assertEqual(zipfile.ZipFile(io.BytesIO(out)).read("compressed_images/小图.jpg"), small)
        self.assertEqual((count, saved), (1, 0))


if __name__ == "__main__":
    unittest.main()

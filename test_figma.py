"""Figma 插件页测试（离线）：python -m unittest test_figma"""
import io
import json
import re
import sys
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from streamlit.testing.v1 import AppTest

from modules import mod_figma

SECRET = re.compile(rb"AIza[0-9A-Za-z_-]{20,}|ghp_[0-9A-Za-z]{20,}|github_pat_\w{20,}|figd_[\w-]{20,}")


class ZipTests(unittest.TestCase):
    def _zip(self, slug):
        name, data = mod_figma.build_zip.__wrapped__(slug)
        return name, zipfile.ZipFile(io.BytesIO(data))

    def test_contents_in_one_folder(self):
        for slug, p in mod_figma.PLUGINS.items():
            with self.subTest(slug=slug):
                _, z = self._zip(slug)
                want = {f"{p['name']}/{arc}" for _, arc in p["files"]} | {f"{p['name']}/安装说明.txt"}
                self.assertEqual(set(z.namelist()), want)

    def test_manifest_points_to_packed_files(self):
        for slug, p in mod_figma.PLUGINS.items():
            with self.subTest(slug=slug):
                _, z = self._zip(slug)
                m = json.loads(z.read(f"{p['name']}/manifest.json"))
                self.assertEqual(m["editorType"], ["figma"])
                for key in ("main", "ui"):
                    self.assertIn(f"{p['name']}/{m[key]}", z.namelist())

    def test_files_identical_to_stored(self):
        for slug, p in mod_figma.PLUGINS.items():
            for src, arc in p["files"]:
                with self.subTest(slug=slug, file=src):
                    _, z = self._zip(slug)
                    self.assertEqual(z.read(f"{p['name']}/{arc}"), (mod_figma.PLUGINS_DIR / slug / src).read_bytes())

    def test_zip_name(self):
        for slug, p in mod_figma.PLUGINS.items():
            with self.subTest(slug=slug):
                self.assertEqual(self._zip(slug)[0], f"{p['name']}-v{mod_figma.plugin_info(slug)['version']}.zip")

    def test_name_matches_manifest(self):
        # Figma 菜单里显示的是 manifest 的名字，安装步骤和文件夹名要与它一致
        for slug, p in mod_figma.PLUGINS.items():
            with self.subTest(slug=slug):
                m = json.loads((mod_figma.PLUGINS_DIR / slug / "manifest.json").read_text(encoding="utf-8"))
                self.assertEqual(m["name"], p["name"])
                self.assertIn(p["name"], p["use"])

    def test_version_matches_ui(self):
        for slug, p in mod_figma.PLUGINS.items():
            with self.subTest(slug=slug):
                v = mod_figma.plugin_info(slug)["version"]
                self.assertRegex(v, r"^\d+\.\d+\.\d+$")
                ui = next(s for s, a in p["files"] if a.endswith("ui.html"))
                self.assertIn(f"v{v}", (mod_figma.PLUGINS_DIR / slug / ui).read_text(encoding="utf-8"))

    def test_no_secrets_stored_or_packed(self):
        # 本仓库公开：入库文件和压缩包里都不能有密钥
        for slug, p in mod_figma.PLUGINS.items():
            _, z = self._zip(slug)
            for n in z.namelist():
                self.assertIsNone(SECRET.search(z.read(n)), n)
            for f in (mod_figma.PLUGINS_DIR / slug).iterdir():
                self.assertIsNone(SECRET.search(f.read_bytes()), f)

    def test_update_files_checked_for_secrets(self):
        # 热更新的 app.js 不进压缩包，上面按目录逐个文件检查时会覆盖到；这里再单独确认一遍
        for slug, p in mod_figma.PLUGINS.items():
            for name, _ in p.get("update_files", ()):
                path = mod_figma.PLUGINS_DIR / slug / name
                if path.exists():
                    with self.subTest(slug=slug, file=name):
                        self.assertIsNone(SECRET.search(path.read_bytes()))
        self.assertEqual(mod_figma.PLUGINS["product-image"]["update_files"], [("app.js", "dist/app.js")])

    def test_product_inputs_empty(self):
        ui = (mod_figma.PLUGINS_DIR / "product-image" / "ui.html").read_text(encoding="utf-8")
        for field in ("spreadsheet-id", "api-key"):
            m = re.search(rf'<input\b[^>]*\bid="{field}"[^>]*>', ui)
            self.assertIsNotNone(m, field)
            self.assertIn('value=""', m.group(0))


class ScrubTests(unittest.TestCase):
    def test_scrub(self):
        raw = (b'<input type="text" id="spreadsheet-id" value="fake-sheet-id" placeholder="x">'
               b'<input type="text" id="api-key" value="AIzaFAKEFAKEFAKEFAKEFAKEFAKEFAKEFAKE000" placeholder="y">'
               b'<input type="text" id="wall-marker" value="keep">')
        out = mod_figma.scrub(raw)
        self.assertIn(b'id="spreadsheet-id" value=""', out)
        self.assertIn(b'id="api-key" value=""', out)
        self.assertIn(b'value="keep"', out)
        self.assertNotIn(b"AIza", out)


sys.path.insert(0, str(Path(__file__).resolve().parent / "tools"))
import sync_figma_plugins  # noqa: E402

# 伪造的 Google API Key（拼出来的，不是真密钥），只用来测试清空和拒绝
FAKE_KEY = "AIza" + "Fake0" * 7


class SyncTests(unittest.TestCase):
    """同步脚本（离线）：GitHub 接口换成内存里的仓库包，插件目录换成临时文件夹"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name)
        self.patch = mock.patch.object(sync_figma_plugins, "PLUGINS_DIR", self.out)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.tmp.cleanup()

    def _run(self, slug, repo_files):
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w:gz") as tar:
            for name, data in repo_files.items():
                info = tarfile.TarInfo(f"owner-repo-abc1234/{name}")
                info.size = len(data)
                tar.addfile(info, io.BytesIO(data))
        commit = json.dumps({"sha": "abc1234" + "0" * 33, "commit": {"committer": {"date": "2026-12-07T00:00:00Z"}}}).encode()

        def fake_get(url, token):
            return commit if "/commits/" in url else buf.getvalue()

        with mock.patch.object(sync_figma_plugins, "_get", fake_get), mock.patch("builtins.print"):
            sync_figma_plugins.sync(slug)
        return self.out / slug

    def _product(self, app=b"console.log('app 1.3.0')", code=None):
        ui = (f'<span class="version">v1.3.0</span>'
              f'<input class="input" type="text" id="spreadsheet-id" value="sheet-id-123" placeholder="x">'
              f'<input class="input" type="text" id="api-key" value="{FAKE_KEY}" placeholder="y">').encode()
        return {"manifest.json": b'{"name": "x", "main": "dist/code.js", "ui": "dist/ui.html"}',
                "dist/code.js": code if code is not None else b"(function(){function __rakoBuiltinApp(__html__){" + app + b"}})();",
                "dist/app.js": app, "dist/ui.html": ui, "CHANGELOG.md": "## v1.3.0".encode()}

    def test_product_image_update_files(self):
        out = self._run("product-image", self._product())
        self.assertEqual((out / "app.js").read_bytes(), b"console.log('app 1.3.0')")
        ui = (out / "ui.html").read_bytes()
        self.assertNotIn(FAKE_KEY.encode(), ui)  # 热更新下发的就是这份：表格 ID 和 API Key 已清空
        self.assertIn(b'id="spreadsheet-id" value=""', ui)
        self.assertIn(b'id="api-key" value=""', ui)
        self.assertEqual(json.loads((out / "SOURCE.json").read_text(encoding="utf-8"))["version"], "1.3.0")
        self.assertEqual(sorted(f.name for f in out.iterdir()),
                         ["CHANGELOG.md", "SOURCE.json", "app.js", "code.js", "manifest.json", "ui.html"])

    def test_product_image_app_must_be_in_code(self):
        with self.assertRaises(SystemExit) as cm:
            self._run("product-image", self._product(code="(function(){ /* 没有重新构建 */ })();".encode()))
        self.assertIn("dist/app.js 与 dist/code.js 不一致", str(cm.exception))

    def test_product_image_app_with_key_rejected(self):
        with self.assertRaises(SystemExit) as cm:
            self._run("product-image", self._product(app=f"var k = '{FAKE_KEY}';".encode()))
        self.assertIn("Google API Key", str(cm.exception))

    def test_old_version_without_app_removes_stale_file(self):
        (self.out / "product-image").mkdir()
        (self.out / "product-image" / "app.js").write_bytes(b"old")
        files = self._product()
        del files["dist/app.js"]
        out = self._run("product-image", files)
        self.assertFalse((out / "app.js").exists())

    def test_figma2psd_code_at_root(self):
        app = b"console.log('psd')"
        files = {"manifest.json": b"{}", "code.js": b"(function(){" + app + b"})();", "app.js": app,
                 "ui.html": b"<p>v1.9.1</p>", "src/ui.html": b"<p>v1.9.1</p>",
                 "photoshop-scripts/update-text-layers.jsx": b"// jsx"}
        out = self._run("figma2psd", files)
        self.assertEqual((out / "app.js").read_bytes(), app)


class PageAssetTests(unittest.TestCase):
    """介绍页用到的截图都在；样式里不能有尖括号标签（否则 st.html 丢掉整段样式）"""

    def test_shots_exist(self):
        from modules import figma_page
        for slug, p in mod_figma.PLUGINS.items():
            for n in figma_page.shot_names(slug, p["page"]):
                with self.subTest(shot=n):
                    self.assertTrue((figma_page.SHOTS / f"{n}.webp").is_file())

    def test_css_has_no_tags(self):
        self.assertNotIn("<", (mod_figma.ASSETS / "figma.css").read_text(encoding="utf-8"))

    def test_css_has_no_hard_coded_colors(self):
        # 颜色只写在顶部浅色、深色两段变量里，规则里一律用变量（深浅两套才不会漏）
        css = re.sub(r"/\*.*?\*/", "", (mod_figma.ASSETS / "figma.css").read_text(encoding="utf-8"), flags=re.S)
        rules = css.split("\n}\n", 2)[2]
        self.assertEqual(re.findall(r"#[0-9A-Fa-f]{3,8}\b(?![\w-]*\s*\{)|rgba?\(", rules), [])
        used, own = set(re.findall(r"var\((--fg-[\w-]+)", css)), set(re.findall(r"(--fg-[\w-]+):", css))
        self.assertEqual(used - own, set())

    def test_art(self):
        # 商品插图走 CSS 背景：st.html 会把页面里的 SVG 整段删掉
        from modules import figma_art
        css = figma_art.css()
        self.assertEqual(css.count("background-image:url("), len(figma_art.ART))
        self.assertEqual((css.count("<"), css.count("%3Csvg")), (2, len(figma_art.ART) + 1))  # 只有 style 标签本身；多的一个是 Logo 遮罩

    def test_page_copy_complete(self):
        from modules import figma_page
        for slug, p in mod_figma.PLUGINS.items():
            pg = p["page"]
            with self.subTest(slug=slug):
                self.assertEqual(len(pg["tabs"]), 3)  # 页签样式只写了 0～2 三个
                self.assertEqual(len(pg["hero"]), 2)
                self.assertEqual((len(pg["asks"]), len(pg["privacy"]["items"])), (3, 4))
                self.assertIn(pg["visual"], figma_page.HEROES)
                self.assertIn(pg["canvas"], figma_page.CANVAS)
                for v in [pg["row"]["visual"], pg["big"]["visual"], *(c[3] for c in pg["bento"]["cells"])]:
                    self.assertIn(v, figma_page.VISUALS)
                if pg.get("look"):
                    for v in [pg["look"]["visual"], *(c[2] for c in pg["look"]["cells"])]:
                        self.assertIn(v, figma_page.LOOKS)
                    self.assertEqual(len(pg["look"]["cells"]), 3)
                rows = "".join(str(c[0]) + " " for c in pg["bento"]["cells"]).split()
                self.assertEqual(sum(map(int, rows)) % 12, 0)  # 便当格每行正好 12 栏，不留空格


class TablePluginTests(unittest.TestCase):
    """浣客·表格转稿（2026-12-07，由 /excel 改造）：v1.1.0 起要登录、可热更新（2026-12-08），manifest 指向 dist/ 下的文件"""

    def test_login_and_update(self):
        p = mod_figma.PLUGINS["table-to-figma"]
        self.assertEqual(p["login"], mod_figma.LOGIN)
        self.assertEqual(p["update_files"], [("app.js", "dist/app.js")])
        self.assertIn("rako.im 账号", p["needs"])
        self.assertFalse(any("不需要登录" in a for _, a in p["faq"]))

    def test_manifest_network_reason(self):
        m = json.loads((mod_figma.PLUGINS_DIR / "table-to-figma" / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual((m["main"], m["ui"]), ("dist/code.js", "dist/ui.html"))
        self.assertTrue(m["networkAccess"]["reasoning"])


class SlicePluginTests(unittest.TestCase):
    """浣客·切图命名（2026-12-17 用户要求发布到本站）：私有仓库，v1.1.0 起要登录、可热更新，只访问 rako.im"""

    def test_login_and_update(self):
        p = mod_figma.PLUGINS["slice-naming"]
        self.assertEqual((p["url"], p["public"]), ("figma-slice", False))
        self.assertEqual(p["login"], mod_figma.LOGIN)
        self.assertEqual(p["update_files"], [("app.js", "dist/app.js")])
        import plugin_api
        self.assertEqual(plugin_api.UPDATE_FILES["slice-naming"], ("app.js", "ui.html"))

    def test_manifest_only_rako(self):
        m = json.loads((mod_figma.PLUGINS_DIR / "slice-naming" / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual((m["main"], m["ui"]), ("dist/code.js", "dist/ui.html"))
        self.assertEqual(m["networkAccess"]["allowedDomains"], ["https://rako.im"])

    def test_update_page_and_app(self):
        # 插件界面里查询更新用的标识、下载页要和本站一致；热更新的 app.js 就是 code.js 里内置的那份
        d = mod_figma.PLUGINS_DIR / "slice-naming"
        ui = (d / "ui.html").read_text(encoding="utf-8")
        self.assertIn('"slice-naming"', ui.replace("'", '"'))
        self.assertIn("https://rako.im/figma-slice", ui)
        self.assertIn((d / "app.js").read_text(encoding="utf-8"), (d / "code.js").read_text(encoding="utf-8"))


class LoginCopyTests(unittest.TestCase):
    def test_login_copy(self):
        # 图层搬家 v1.8.0 起、妙笔排图 v1.3.0 起、表格转稿 v1.1.0 起要登录 rako.im 账号：安装步骤、安装说明.txt、常见问题、needs 都要写到
        for slug, since in (("figma2psd", "v1.8.0"), ("product-image", "v1.3.0"), ("table-to-figma", "v1.1.0"), ("slice-naming", "v1.1.0")):
            with self.subTest(slug=slug):
                p = mod_figma.PLUGINS[slug]
                self.assertIn("rako.im", p["login"])
                self.assertIn("rako.im", p["needs"])
                self.assertIn(("登录账号", p["login"]), mod_figma._install(p))
                self.assertIn(p["login"], mod_figma._readme(slug))
                self.assertTrue(any("登录" in q and since in a for q, a in p["faq"]))


class PageTests(unittest.TestCase):
    def test_pages_render_with_download(self):
        for fn, slug in (("render_psd", "figma2psd"), ("render_product", "product-image"), ("render_table", "table-to-figma"),
                         ("render_slice", "slice-naming")):
            with self.subTest(slug=slug):
                app = AppTest.from_string(f"from modules.mod_figma import {fn}\n{fn}()").run(timeout=30)
                self.assertEqual(len(app.exception), 0)
                p = mod_figma.PLUGINS[slug]
                self.assertEqual(app.title[0].value, p["nav"])
                self.assertEqual(len(app.expander), len(p["faq"]))
                body = "".join(h.proto.body for h in app.get("html"))
                self.assertIn("Import plugin from manifest", body)
                for part in p["page"]["hero"] + p["page"]["cta"]:
                    self.assertIn(part.strip().rstrip("，"), body)  # 行尾逗号单独包了一层
                self.assertEqual(len([b for b in app.get("download_button")]), 2)
                self.assertEqual("github.com/" in body, p["public"])  # 私有仓库不放源码链接


if __name__ == "__main__":
    unittest.main()

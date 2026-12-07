"""Figma 插件页测试（离线）：python -m unittest test_figma"""
import io
import json
import re
import unittest
import zipfile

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

    def test_page_copy_complete(self):
        for slug, p in mod_figma.PLUGINS.items():
            pg = p["page"]
            with self.subTest(slug=slug):
                self.assertEqual(len(pg["tabs"]), 3)  # 页签样式只写了 0～2 三个
                self.assertEqual(len(pg["hero"]), 3)
                self.assertTrue(all(r["visual"] in __import__("modules.figma_page", fromlist=["x"]).VISUALS for r in pg["rows"]))


class LoginCopyTests(unittest.TestCase):
    def test_login_copy(self):
        # 浣客·图层搬家 v1.8.0 起要登录 rako.im 账号：安装步骤、安装说明.txt、常见问题都要写到
        p = mod_figma.PLUGINS["figma2psd"]
        self.assertIn("rako.im", p["login"])
        self.assertIn(("登录账号", p["login"]), mod_figma._install(p))
        self.assertIn(p["login"], mod_figma._readme("figma2psd"))
        self.assertTrue(any("登录" in q for q, _ in p["faq"]))
        # 妙笔排图不用登录，不能多出这一步
        q = mod_figma.PLUGINS["product-image"]
        self.assertNotIn("登录账号", [t for t, _ in mod_figma._install(q)])


class PageTests(unittest.TestCase):
    def test_pages_render_with_download(self):
        for fn, slug in (("render_psd", "figma2psd"), ("render_product", "product-image")):
            with self.subTest(slug=slug):
                app = AppTest.from_string(f"from modules.mod_figma import {fn}\n{fn}()").run(timeout=30)
                self.assertEqual(len(app.exception), 0)
                p = mod_figma.PLUGINS[slug]
                self.assertEqual(app.title[0].value, p["nav"])
                self.assertEqual(len(app.expander), len(p["faq"]))
                body = "".join(h.proto.body for h in app.get("html"))
                self.assertIn("Import plugin from manifest", body)
                for part in p["page"]["hero"] + (p["page"]["cta"],):
                    self.assertIn(part.strip(), body)
                self.assertEqual(len([b for b in app.get("download_button")]), 2)
                self.assertEqual("github.com/" in body, p["public"])  # 私有仓库不放源码链接


if __name__ == "__main__":
    unittest.main()

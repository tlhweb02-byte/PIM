"""Figma 插件页测试（离线）：python -m unittest test_figma"""
import io
import json
import unittest
import zipfile

from streamlit.testing.v1 import AppTest

from modules import mod_figma


class ZipTests(unittest.TestCase):
    def setUp(self):
        self.name, self.data = mod_figma.build_zip.__wrapped__()
        self.zip = zipfile.ZipFile(io.BytesIO(self.data))

    def test_name_has_version(self):
        self.assertEqual(self.name, f"Figma2PSD-Pro-v{mod_figma.plugin_info()['version']}.zip")

    def test_contents_in_one_folder(self):
        names = set(self.zip.namelist())
        self.assertEqual(names, {
            "Figma2PSD-Pro/manifest.json", "Figma2PSD-Pro/code.js", "Figma2PSD-Pro/ui.html",
            "Figma2PSD-Pro/photoshop-scripts/update-text-layers.jsx", "Figma2PSD-Pro/安装说明.txt",
        })

    def test_manifest_points_to_packed_files(self):
        m = json.loads(self.zip.read("Figma2PSD-Pro/manifest.json"))
        self.assertEqual(m["editorType"], ["figma"])
        for key in ("main", "ui"):
            self.assertIn(f"Figma2PSD-Pro/{m[key]}", self.zip.namelist())

    def test_files_identical_to_source(self):
        for src, arc in mod_figma.FILES:
            self.assertEqual(self.zip.read(f"Figma2PSD-Pro/{arc}"), (mod_figma.PLUGIN_DIR / src).read_bytes())

    def test_version_matches_ui(self):
        v = mod_figma.plugin_info()["version"]
        self.assertIn(f"v{v}", (mod_figma.PLUGIN_DIR / "ui.html").read_text(encoding="utf-8"))

    def test_no_tokens_packed(self):
        for n in self.zip.namelist():
            text = self.zip.read(n).decode("utf-8", "ignore")
            for bad in ("ghp_", "figd_", "github_pat_"):
                self.assertNotIn(bad, text, n)


class PageTests(unittest.TestCase):
    def test_page_renders_with_download(self):
        app = AppTest.from_string("from modules.mod_figma import render_ui\nrender_ui()").run(timeout=30)
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(app.title[0].value, "Figma 插件")
        self.assertEqual(len(app.expander), len(mod_figma.FAQ))
        html = "".join(h.proto.body for h in app.get("html"))
        self.assertNotIn("敬请期待", html)
        self.assertIn("Import plugin from manifest", html)


if __name__ == "__main__":
    unittest.main()

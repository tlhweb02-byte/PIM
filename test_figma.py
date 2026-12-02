"""Figma 插件下载页（离线）：python -m unittest test_figma。"""
import io
import json
import unittest
import zipfile

from streamlit.testing.v1 import AppTest

from modules import mod_figma


class FigmaPluginTests(unittest.TestCase):
    def test_zip_has_plugin_folder(self):
        with zipfile.ZipFile(io.BytesIO(mod_figma.plugin_zip())) as zf:
            self.assertEqual(sorted(zf.namelist()),
                             sorted(f"{mod_figma.PLUGIN_NAME}/{n}" for n in mod_figma.PLUGIN_FILES))
            manifest = json.loads(zf.read(f"{mod_figma.PLUGIN_NAME}/manifest.json"))
        # manifest 指向的入口文件都在压缩包里
        self.assertEqual(manifest["main"], "code.js")
        self.assertEqual(manifest["ui"], "ui.html")

    def test_version(self):
        self.assertRegex(mod_figma.plugin_version(), r"^\d+\.\d+\.\d+$")

    def test_page_renders_download(self):
        app = AppTest.from_string("from modules.mod_figma import render_ui\nrender_ui()").run(timeout=30)
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(app.title[0].value, "Figma 插件")
        self.assertTrue(app.get("download_button")[0].label.startswith("下载插件"))


if __name__ == "__main__":
    unittest.main()

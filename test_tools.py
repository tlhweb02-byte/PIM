"""一键抠图、图层拆分、高清放大测试（全部用假接口，不连宝尊）：python -m unittest test_tools"""
import io
import unittest
import zipfile
from unittest import mock

import requests
from PIL import Image
from streamlit.testing.v1 import AppTest

from modules.baozun_dam import layers, material, tools
from modules.baozun_expand.baozun_api import LoginRequired
from test_outpaint import UPLOAD, FakeDam, _img


class NormalizeTests(unittest.TestCase):
  def test_ok_image_untouched(self):
    d = _img(300, 200)
    self.assertEqual(tools.normalize(d, "a.jpg", 4096, tools.MB), (d, "a.jpg", "image/jpeg"))

  def test_scaled_to_edge(self):
    d, n, c = tools.normalize(_img(3000, 1500), "a.png", 2000, tools.MB)
    self.assertEqual((Image.open(io.BytesIO(d)).size, n, c), ((2000, 1000), "a.jpg", "image/jpeg"))

  def test_scaled_to_pixels(self):
    d, _, _ = tools.normalize(_img(3000, 3000), "a.jpg", 16384, tools.MB, pixels=1_000_000)
    w, h = Image.open(io.BytesIO(d)).size
    self.assertLessEqual(w * h, 1_000_000)

  def test_unsupported_type_converted_and_alpha_kept(self):
    d, n, c = tools.normalize(_img(50, 50, "RGBA", "WEBP"), "a.webp", 4096, tools.MB)
    self.assertEqual((n, c, Image.open(io.BytesIO(d)).mode), ("a.png", "image/png", "RGBA"))

  def test_exif_rotated(self):
    exif = Image.Exif()
    exif[0x0112] = 6
    d, _, _ = tools.normalize(_img(300, 200, exif=exif), "a.jpg", 4096, tools.MB)
    self.assertEqual(Image.open(io.BytesIO(d)).size, (200, 300))

  def test_ratio(self):
    self.assertIn("2:1", tools.ratio_error([("a", _img(300, 100))], 2))
    self.assertIn("太小", tools.ratio_error([("a", _img(50, 50))], 2, 64))
    self.assertEqual(tools.ratio_error([("a", _img(200, 100))], 2, 64), "")

  def test_fill_background(self):
    out = Image.open(io.BytesIO(tools.fill_background(_img(20, 20, "RGBA", "PNG"), "#ff0000")))
    self.assertEqual((out.mode, out.getpixel((5, 5))), ("RGB", (255, 0, 0)))


class LayerTests(unittest.TestCase):
  def setUp(self):
    self.job = {"name": "a.jpg", "size": "auto", "session": "s"}
    self.dam = FakeDam({("post", "/layer-decompositions"): {"id": 5, "status": "QUEUED"},
                        ("get", "/5"): [{"status": "QUEUED"}, {"status": "RUNNING"}, {"status": "SUCCEEDED", "layers": []}]})
    self.dam.upload_references = mock.Mock(return_value=["k"])
    p = mock.patch("time.sleep")
    p.start()
    self.addCleanup(p.stop)

  def go(self):
    return layers.execute(self.dam, self.job, lambda: (b"x", "a.jpg", "image/jpeg"), lambda s: None)

  def test_payload(self):
    self.assertEqual(self.go()["status"], "SUCCEEDED")
    body = self.dam.calls[0][2]["json"]
    self.assertEqual((body["source"], body["recognitionMode"], body["size"]),
                     ({"type": "TEMP_UPLOAD", "objectKey": "k", "sourceName": "a.jpg"}, "SMART", "auto"))
    self.assertEqual(self.dam.upload_references.call_args.kwargs, {"purpose": "LAYER_DECOMPOSITION_SOURCE"})

  def test_timeout_never_resent(self):
    self.dam.routes[("post", "/layer-decompositions")] = requests.ReadTimeout()
    for _ in range(2):
      with self.assertRaisesRegex(ValueError, "没有自动重发"):
        self.go()
    self.assertEqual(self.dam.count("/layer-decompositions"), 1)

  def test_login_then_continue(self):
    self.dam.routes[("post", "/layer-decompositions")] = [LoginRequired(), {"id": 5}]
    with self.assertRaises(LoginRequired):
      self.go()
    self.go()
    self.assertEqual(self.dam.upload_references.call_count, 1)

  def test_resume_only_polls(self):
    self.job.update(record=5, submitted_at=0)
    self.go()
    self.assertEqual(self.dam.count("/layer-decompositions"), 0)

  def test_failure_reason(self):
    self.dam.routes[("get", "/5")] = {"status": "FAILED", "errorMessage": "内容违规"}
    with self.assertRaisesRegex(ValueError, "内容违规"):
      self.go()

  def test_results_order_and_zip(self):
    items = layers.results({"id": 5, "baseReadUrl": "b", "sourceWidth": 10, "sourceHeight": 20, "layers": [
        {"id": 2, "zIndex": 2, "readUrl": "u2"}, {"id": 1, "zIndex": 1, "name": "文/字", "readUrl": "u1"}]})
    self.assertEqual([i["label"] for i in items], ["底图", "文/字", "图层 2"])
    dam = FakeDam({("get", "/base/read-url"): "fb", ("get", "/layers/1/read-url"): {"readUrl": "f1"},
                   ("get", "/layers/2/read-url"): requests.ReadTimeout()})
    with mock.patch.object(tools, "fetch", side_effect=lambda u: u.encode()):
      zf = zipfile.ZipFile(io.BytesIO(tools.build_zip(dam, items)))
    self.assertEqual({n: zf.read(n) for n in zf.namelist()},
                     {"00-底图.png": b"fb", "01-文_字.png": b"f1", "02-图层 2.png": b"u2"})


def _page():
  import streamlit as st
  from modules.baozun_dam import tools
  getattr(tools, st.session_state["page"])()


class PageTests(unittest.TestCase):
  def setUp(self):
    self.dam = FakeDam({("post", "/material-tasks"): {"taskId": 9, "upload": UPLOAD}, ("post", "/run"): {},
                        ("get", "/9"): [{"status": "READY"}, {"status": "RUNNING"}]})
    self.files = None

  def _at(self, page, **state):
    at = AppTest.from_function(_page)
    at.session_state["page"] = page
    for k, v in state.items():
      at.session_state[k] = v
    return at

  def _run(self, at, size=(800, 600), n=1):
    fs = []
    for i in range(n):
      f = io.BytesIO(_img(*size))
      f.name = f"{i}.jpg"
      fs.append(f)
    with mock.patch.object(tools, "get_dam_api", return_value=self.dam), \
         mock.patch.object(tools, "_login_box"), mock.patch("time.sleep"), \
         mock.patch.object(material, "upload", side_effect=self._uploaded), \
         mock.patch.object(tools, "fetch", return_value=_img(20, 20, "RGBA", "PNG")), \
         mock.patch("streamlit.file_uploader", side_effect=lambda *a, **k: fs if k["accept_multiple_files"] else fs[0]):
      at.run(timeout=30)
    self.assertEqual(len(at.exception), 0, at.exception)
    return at

  def _uploaded(self, dam, task, files):
    self.files = files
    self.dam.routes[("get", "/9")].append({"status": "SUCCEEDED", "result": {"items": [
        {"clientFileId": c, "status": "SUCCEEDED", "imageUrl": "https://e.com/a.png", "width": 9, "height": 8}
        for c in files]}})

  def _click(self, at, label, **kw):
    next(b for b in at.button if b.label == label).click()
    return self._run(at, **kw)

  def _body(self, end):
    return next(c[2]["json"] for c in self.dam.calls if c[1].endswith(end))

  def test_cutout(self):
    at = self._click(self._run(self._at("render_cutout", cut_crop=True), n=2), "抠图（2 张）", n=2)
    body = self._body("/material-tasks")
    self.assertEqual((body["taskType"], body["provider"], body["segType"], body["returnForm"], len(body["sources"])),
                     ("IMAGE_SEG", "TUKELI", "COMMON", "crop", 2))
    self.assertEqual(self._body("/run")["segType"], "COMMON")
    self.assertEqual(self.dam.count("/run"), 1)
    self.assertEqual(len(at.session_state["cut_results"]), 2)
    self._run(at, n=2)  # 刷新页面结果还在，也不会再次提交
    self.assertEqual(self.dam.count("/run"), 1)

  def test_cutout_background(self):
    at = self._click(self._run(self._at("render_cutout", cut_bg="白色")), "抠图（1 张）")
    data = at.session_state["cut_results"][0]["bytes"]
    self.assertEqual(Image.open(io.BytesIO(data)).getpixel((1, 1)), (255, 255, 255))

  def test_aliyun_hd_has_no_crop(self):
    at = self._run(self._at("render_cutout", cut_model="阿里云", cut_mode_阿里云="人像高清", cut_crop=True))
    self._click(at, "抠图（1 张）")
    body = self._body("/material-tasks")
    self.assertEqual((body["provider"], body["segType"], body["returnForm"]), ("ALIYUN", "HD_BODY", None))

  def test_upscale(self):
    self._click(self._run(self._at("render_upscale")), "放大（1 张）")
    self.assertEqual(self._body("/material-tasks")["upscale"],
                     {"provider": "ALIYUN", "scale": 2, "outputFormat": "jpg", "outputQuality": 100})
    self.assertEqual(self._body("/run"), {})

  def test_upscale_hd(self):
    self._click(self._run(self._at("render_upscale", up_kind="高清", up_res="8k")), "放大（1 张）")
    self.assertEqual(self._body("/material-tasks")["upscale"],
                     {"provider": "JIMENG", "resolution": "8k", "scale": 50, "outputFormat": "png"})

  def test_upscale_ratio_blocked(self):
    at = self._run(self._at("render_upscale"), size=(900, 300))
    self.assertIn("2:1", at.error[0].value)
    self.assertTrue(next(b for b in at.button if b.label.startswith("放大")).disabled)

  def test_at_most_five_files(self):
    at = self._run(self._at("render_upscale"), n=7)
    self.assertTrue(any(b.label == "放大（5 张）" for b in at.button))

  def test_layers_page(self):
    done = {"id": 5, "status": "SUCCEEDED", "baseReadUrl": "https://e.com/b.png", "layers": [
        {"id": 1, "zIndex": 1, "readUrl": "https://e.com/1.png"}]}
    self.dam.routes = {("post", "/layer-decompositions"): {"id": 5}, ("get", "/5"): done}
    self.dam.upload_references = mock.Mock(return_value=["k"])
    at = self._click(self._run(self._at("render_layers")), "拆分")
    self.assertEqual([i["label"] for i in at.session_state["lay_results"]], ["底图", "图层 1"])

  def test_broken_image_is_reported(self):
    f = io.BytesIO(b"not an image")
    f.name = "x.jpg"
    with mock.patch.object(tools, "_login_box"), mock.patch("streamlit.file_uploader", return_value=[f]):
      at = self._at("render_cutout").run(timeout=30)
    self.assertEqual(len(at.exception), 0)
    self.assertIn("无法识别", at.error[0].value)


class NavTests(unittest.TestCase):
  def test_members_only_in_create_menu(self):
    """三个工具扣额度：访客打开只看到登录页"""
    app = "app.py"
    for user, want in (({"username": "a"}, True), (None, False)):
      script = ("from unittest import mock\nimport streamlit as st\nfrom modules import auth, trial\n"
                "from modules.baozun_dam import app as dam, tools\n"
                "fns = (tools.render_cutout, tools.render_layers, tools.render_upscale)\n"
                "def nav(pages, **kw):\n"
                "    st.session_state['got'] = [(p.title, p._page in fns) for g, ps in pages.items() if g.endswith('素材生成') for p in ps if p.url_path in ('cutout', 'layers', 'upscale')]\n"
                "    return mock.Mock()\n"
                f"with mock.patch.object(auth, 'current_user', return_value={user!r}), mock.patch.object(trial, 'sync_cookie'), \\\n"
                "     mock.patch.object(dam, 'get_dam_api'), mock.patch.object(st, 'navigation', nav):\n"
                f"    exec(compile(open({app!r}, encoding='utf-8').read(), {app!r}, 'exec'), {{'__file__': {app!r}, '__name__': '__main__'}})\n")
      at = AppTest.from_string(script).run(timeout=30)
      self.assertEqual(len(at.exception), 0, at.exception)
      self.assertEqual(at.session_state["got"], [("一键抠图", want), ("图层拆分", want), ("高清放大", want)])


if __name__ == "__main__":
  unittest.main()

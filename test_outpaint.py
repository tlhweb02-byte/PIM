"""DAM 智能扩图测试（全部用假接口，不连宝尊）：python -m unittest test_outpaint"""
import io
import unittest
from unittest import mock

import requests
from PIL import Image

from modules.baozun_dam import material as mt
from modules.baozun_dam import outpaint as op
from modules.baozun_expand import app as exp
from modules.baozun_expand.baozun_api import LoginRequired


def _img(w, h, mode="RGB", fmt="JPEG", color=None, **kw):
  buf = io.BytesIO()
  Image.new(mode, (w, h), color or ((200, 30, 30) if mode == "RGB" else (200, 30, 30, 0))).save(buf, fmt, **kw)
  return buf.getvalue()


class FakeDam:
  """按（方法, 路径结尾）返回；值可以是异常或列表（依次取）"""

  def __init__(self, routes):
    self.routes, self.calls = routes, []

  def _request(self, method, path, retries=0, **kw):
    self.calls.append((method, path, kw))
    for (m, end), r in self.routes.items():
      if m == method and path.endswith(end):
        r = r.pop(0) if isinstance(r, list) and len(r) > 1 else (r[0] if isinstance(r, list) else r)
        if isinstance(r, Exception):
          raise r
        return r
    raise AssertionError(f"没有预期的请求 {method} {path}")

  def count(self, end):
    return sum(1 for _, p, _ in self.calls if p.endswith(end))


UPLOAD = {"bucket": "b", "endpoint": "https://oss-cn-shanghai.aliyuncs.com",
          "credentials": {"accessKeyId": "a", "accessKeySecret": "s", "securityToken": "t"}}


class CanvasTests(unittest.TestCase):
  def test_four_edges(self):
    c = exp.compute_canvas(2560, 1920, edges={"top": .5, "bottom": .5, "left": 0, "right": 0})
    self.assertEqual((c["bg_w"], c["bg_h"], c["top_d"], c["bottom_d"]), (2560, 3840, 960, 960))
    self.assertEqual(op.edges_of(2560, 1920, c), {"top": .5, "bottom": .5, "left": 0, "right": 0})

  def test_limits(self):
    edge = lambda t, l=0: exp.compute_canvas(1000, 1000, edges={"top": t, "bottom": 0, "left": l, "right": 0})
    self.assertEqual(op.check(1000, 1000, edge(1.0)), "")
    self.assertIn("100%", op.check(1000, 1000, edge(1.2)))
    tall = exp.compute_canvas(500, 1000, edges={"top": 1, "bottom": 1, "left": 0, "right": 0})
    self.assertIn("3:1", op.check(500, 1000, tall))

  def test_preview_uses_canvas_geometry(self):
    """DAM 按原图算画布、预览用缩小图：原图要占对应的比例"""
    c = exp.compute_canvas(4000, 2000, edges={"top": .5, "bottom": .5, "left": 0, "right": 0})
    p = exp.layout_preview(Image.new("RGB", (400, 200), "red"), c, 400)
    self.assertEqual(p.size, (400, 400))
    self.assertEqual(p.getpixel((200, 110)), (255, 0, 0))
    self.assertEqual(p.getpixel((200, 290)), (255, 0, 0))
    self.assertEqual(p.getpixel((200, 90)), (228, 228, 231))


class SourceTests(unittest.TestCase):
  def test_volc_is_jpeg_of_original(self):
    c = exp.compute_canvas(800, 600, pad=.5)
    data, name, ctype = op.build_source(_img(800, 600), "a.b.png", c, op.VOLC)
    self.assertEqual((name, ctype, Image.open(io.BytesIO(data)).size), ("a.b.jpg", "image/jpeg", (800, 600)))

  def test_tukeli_has_transparent_border(self):
    c = exp.compute_canvas(800, 600, edges={"top": .5, "bottom": 0, "left": 0, "right": 0})
    data, _, ctype = op.build_source(_img(800, 600), "a.jpg", c, op.TUKELI)
    im = Image.open(io.BytesIO(data))
    self.assertEqual((ctype, im.size, im.mode), ("image/png", (800, 900), "RGBA"))
    self.assertEqual((im.getpixel((10, 10))[3], im.getpixel((10, 890))[3]), (0, 255))

  def test_canvas_over_4096_is_scaled(self):
    c = exp.compute_canvas(4000, 3000, pad=.5)
    data, _, _ = op.build_source(_img(4000, 3000), "a.jpg", c, op.TUKELI)
    self.assertLessEqual(max(Image.open(io.BytesIO(data)).size), 4096)

  def test_transparent_source_becomes_white(self):
    c = exp.compute_canvas(100, 100, pad=.5)
    data, _, _ = op.build_source(_img(100, 100, "RGBA", "PNG"), "a.png", c, op.VOLC)
    self.assertGreater(min(Image.open(io.BytesIO(data)).getpixel((50, 50))), 250)

  def test_exif_rotation(self):
    exif = Image.Exif()
    exif[0x0112] = 6
    data = _img(300, 200, exif=exif)
    self.assertEqual(op.image_size(data), (200, 300))
    out, _, _ = op.build_source(data, "a.jpg", exp.compute_canvas(200, 300, pad=.2), op.VOLC)
    self.assertEqual(Image.open(io.BytesIO(out)).size, (200, 300))

  def test_shrinks_until_under_limit(self):
    noise = Image.effect_noise((1200, 1200), 90).convert("RGB")
    buf = io.BytesIO()
    noise.save(buf, "PNG")
    with mock.patch.dict(op.UPLOAD_LIMIT, {op.TUKELI: 1_500_000}):
      out, _, _ = op.build_source(buf.getvalue(), "n.png", exp.compute_canvas(1200, 1200, pad=.2), op.TUKELI)
    self.assertLessEqual(len(out), 1_500_000)


class ApiTests(unittest.TestCase):
  def test_create_payload(self):
    edges = {"top": .5, "bottom": .5, "left": 0, "right": 0}
    body, files = op.task_payload((b"xyz", "a.jpg", "image/jpeg"), edges, op.VOLC, 2, " ")
    self.assertEqual(body["taskType"], "IMAGE_OUTPAINTING")
    self.assertEqual(body["outpainting"], {"provider": "VOLCENGINE", "mode": "FREE_EDGES", "ratio": None,
                                           "aspectRatio": None, "prompt": None, "imageCount": 2})
    src = body["sources"][0]
    self.assertEqual((src["kind"], src["fileSize"], src["top"], src["right"], src["clientFileId"]),
                     ("UPLOAD", 3, .5, 0, next(iter(files))))

  def test_upload_reports_etag(self):
    dam = FakeDam({("post", "/uploads/complete"): {}})
    task = {"id": 9, "upload": {**UPLOAD, "items": [
        {"clientFileId": "c", "objectKey": "x/y.jpg", "contentType": "image/jpeg"}]}}
    with mock.patch.object(mt.requests, "put", return_value=mock.Mock(status_code=200, headers={"ETag": '"e"'})) as put:
      mt.upload(dam, task, {"c": b"1"})
    self.assertEqual(put.call_args.args[0], "https://b.oss-cn-shanghai.aliyuncs.com/x/y.jpg")
    self.assertEqual(dam.calls[0][2]["json"], {"items": [{"clientFileId": "c", "etag": '"e"'}]})

  @mock.patch("time.sleep")
  def test_wait_partial_success_and_order(self, _):
    items = [{"imageIndex": 2, "status": "SUCCEEDED", "imageUrl": "u2"}, {"imageIndex": 3, "status": "FAILED"},
             {"imageIndex": 1, "status": "SUCCEEDED", "imageUrl": "u1"}]
    dam = FakeDam({("get", "/9"): [{"status": "RUNNING"}, requests.ReadTimeout(),
                                   {"status": "SUCCEEDED", "result": {"items": items}}]})
    self.assertEqual([i.get("imageUrl") for i in mt.wait(dam, 9)], ["u1", "u2", None])

  @mock.patch("time.sleep")
  def test_wait_shows_real_reason(self, _):
    dam = FakeDam({("get", "/9"): {"status": "FAILED", "result": {"items": [
        {"status": "FAILED", "errorMessage": "内容违规"}]}}})
    with self.assertRaisesRegex(ValueError, "内容违规"):
      mt.wait(dam, 9)


class JobTests(unittest.TestCase):
  """启动会扣额度：任何情况下都只发一次"""

  def setUp(self):
    self.job = {"file": _img(200, 100), "filename": "a.jpg", "record": None, "provider": op.VOLC, "prompt": "",
                "params": {**exp.compute_canvas(200, 100, pad=.5), "orig_w": 200, "orig_h": 100, "generated_num": 1}}
    done = {"status": "SUCCEEDED", "result": {"items": [{"status": "SUCCEEDED", "imageUrl": "u"}]}}
    self.routes = {("post", "/material-tasks"): {"taskId": 9, "upload": UPLOAD}, ("post", "/run"): {},
                   ("get", "/9"): [{"status": "READY"}, {"status": "RUNNING"}, done]}
    for p in (mock.patch.object(mt, "upload"), mock.patch("time.sleep"), mock.patch.object(exp.st, "empty")):
      p.start()
      self.addCleanup(p.stop)

  def go(self, dam):
    with mock.patch.object(exp, "_dam", return_value=dam):
      return exp._run_job(self.job, mock.Mock())

  def test_normal(self):
    dam = FakeDam(self.routes)
    self.assertEqual(self.go(dam), ["u"])
    self.assertEqual(dam.count("/run"), 1)

  def test_run_timeout_but_received(self):
    self.routes[("post", "/run")] = requests.ReadTimeout()
    dam = FakeDam(self.routes)
    self.assertEqual(self.go(dam), ["u"])
    self.assertEqual(dam.count("/run"), 1)

  def test_run_timeout_not_received(self):
    self.routes[("post", "/run")] = requests.ReadTimeout()
    self.routes[("get", "/9")] = {"status": "READY"}
    dam = FakeDam(self.routes)
    with self.assertRaisesRegex(ValueError, "没有自动重发"):
      self.go(dam)
    self.assertEqual(dam.count("/run"), 1)

  def test_interrupted_after_run_is_not_resent(self):
    self.job.update(record=9, uploaded=True, before="READY", run_sent=True)
    self.routes[("get", "/9")] = self.routes[("get", "/9")][1:]
    dam = FakeDam(self.routes)
    self.assertEqual(self.go(dam), ["u"])
    self.assertEqual((dam.count("/run"), dam.count("/material-tasks")), (0, 0))

  def test_login_required_can_continue(self):
    self.routes[("post", "/run")] = [LoginRequired(), {}]
    dam = FakeDam(self.routes)
    with self.assertRaises(LoginRequired):
      self.go(dam)
    self.assertEqual(self.go(dam), ["u"])
    self.assertEqual(dam.count("/material-tasks"), 1)  # 没有重新建任务


def _page():
  from modules.baozun_expand import app
  app.render_ui()


class PageTests(unittest.TestCase):
  def _run(self, at, guest=False, size=(400, 300)):
    f = io.BytesIO(_img(*size))
    f.name, f.file_id = "a.jpg", "1"
    with mock.patch.object(exp, "get_api", return_value=mock.Mock(pending=None)), \
         mock.patch.object(exp.trial, "is_guest", return_value=guest), \
         mock.patch.object(exp.trial, "blocked", return_value=""), \
         mock.patch.object(exp, "_run_job", side_effect=lambda job, s: self.jobs.append(job) or ["https://e.com/a.png"]), \
         mock.patch("streamlit.file_uploader", return_value=f):
      at.run(timeout=30)
    self.assertEqual(len(at.exception), 0, at.exception)
    return at

  def _page(self, **state):
    from streamlit.testing.v1 import AppTest
    self.jobs = []
    at = AppTest.from_function(_page)
    for k, v in state.items():
      at.session_state[k] = v
    return at

  def _generate(self, at):
    next(b for b in at.button if b.label == "生成").click()
    return self._run(at)

  def test_default_route_is_old_line(self):
    self._generate(self._run(self._page()))
    self.assertIsNone(self.jobs[0]["provider"])

  def test_dam_four_edges(self):
    at = self._run(self._page(exp_route="图可丽", exp_ratio="四边", exp_edge_top=50, exp_edge_bottom=50))
    self._generate(at)
    job = self.jobs[0]
    self.assertEqual((job["provider"], job["params"]["bg_w"], job["params"]["bg_h"]), ("TUKELI", 400, 600))

  def test_four_edges_all_zero_cannot_submit(self):
    at = self._run(self._page(exp_ratio="四边"))
    self.assertTrue(next(b for b in at.button if b.label == "生成").disabled)

  def test_dam_limit_blocks(self):
    at = self._run(self._page(exp_route="火山云", exp_ratio="四边", exp_edge_top=100, exp_edge_bottom=100),
                   size=(200, 400))
    self.assertIn("3:1", at.error[0].value)
    self.assertTrue(next(b for b in at.button if b.label == "生成").disabled)

  def test_guest_has_no_route(self):
    at = self._run(self._page(exp_route="图可丽"), guest=True)
    self.assertFalse(at.text_input)


class StageTests(unittest.TestCase):
  """拖拽预览：前端回传的四边比例"""

  def test_parse_edges(self):
    from modules.baozun_expand import stage
    self.assertEqual(stage.parse_edges({"top": 12.4, "bottom": 0, "left": -5, "right": 999, "id": "x"}),
                     {"top": 12, "bottom": 0, "left": 0, "right": stage.MAX_PCT})
    self.assertIsNone(stage.parse_edges({"top": 1, "bottom": 1, "left": 1}))
    self.assertIsNone(stage.parse_edges({"top": "1", "bottom": 1, "left": 1, "right": 1}))
    self.assertIsNone(stage.parse_edges({"top": True, "bottom": 1, "left": 1, "right": 1}))
    self.assertIsNone(stage.parse_edges(None))

  def test_edges_of_canvas_round_trip(self):
    from modules.baozun_expand import stage
    c = exp.compute_canvas(400, 300, (1, 1), 0.2, "靠下")
    e = stage.edges_of_canvas(c, 400, 300)
    pct = {k: round(v * 100) for k, v in e.items()}
    back = exp.compute_canvas(400, 300, edges={k: v / 100 for k, v in pct.items()})
    self.assertEqual((back["bg_w"], back["bg_h"]), (c["bg_w"], c["bg_h"]))

  def test_drag_switches_to_four_edges(self):
    from modules.baozun_expand import stage
    state = {"exp_ratio": "1:1", stage.KEY: {"edges": {"top": 30, "bottom": 0, "left": 10, "right": 10, "id": "a1"}}}
    with mock.patch.object(stage.st, "session_state", state):
      stage._on_edges()
    self.assertEqual(state["exp_ratio"], "四边")
    self.assertEqual([state[f"exp_edge_{k}"] for k in stage.SIDES], [30, 0, 10, 10])
    self.assertEqual(state["exp_stage_ack"], "a1")

  def test_bad_drag_value_ignored(self):
    from modules.baozun_expand import stage
    state = {"exp_ratio": "1:1", stage.KEY: {"edges": "oops"}}
    with mock.patch.object(stage.st, "session_state", state):
      stage._on_edges()
    self.assertEqual(state["exp_ratio"], "1:1")


if __name__ == "__main__":
  unittest.main()

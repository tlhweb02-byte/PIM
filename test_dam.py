"""DAM 素材生成的离线测试（不连宝尊）：python -m unittest test_dam"""
import time
import unittest
from unittest import mock

import requests

from modules.baozun_dam import dam_api as da

OPENAI = {"provider": "openai", "defaultSize": "1024x1024", "sizes": ["auto", "1024x1024", "1536x1024", "1024x1536"],
          "kLevels": [], "outputFormats": ["jpeg", "png"], "supportsQuality": True, "supportsOutputCompression": True}
GEMINI = {"provider": "gemini", "defaultSize": "1K", "outputFormats": ["png"], "supportsQuality": False,
          "kLevels": [{"level": "1K", "orientations": [{"name": "方图", "size": "1024x1024"}, {"name": "横版", "size": "1344x768"}]},
                      {"level": "2K", "orientations": [{"name": "方图", "size": "2048x2048"}]}]}


class PayloadTests(unittest.TestCase):
  def test_openai_sizes_and_payload(self):
    opts = da.size_options(OPENAI)
    self.assertEqual([o["label"] for o in opts], ["自动", "方图 1024x1024", "横版 1536x1024", "竖版 1024x1536"])
    p = da.build_payload(" 苹果 ", "gpt-image-2.5-sunburst", OPENAI, opts[1], "medium", "jpeg", 9)
    self.assertEqual(p["prompt"], "苹果")
    self.assertEqual((p["size"], p["quality"], p["outputCompression"], p["n"]), ("1024x1024", "medium", 100, 4))
    self.assertNotIn("resolutionLevel", p)
    self.assertNotIn("background", p)
    png = da.build_payload("x", "m", OPENAI, opts[1], output_format="png")
    self.assertEqual(png["background"], "opaque")
    self.assertNotIn("outputCompression", png)

  def test_gemini_uses_levels(self):
    opts = da.size_options(GEMINI)
    self.assertEqual(opts[2], {"label": "2K · 方图 2048x2048", "size": "2048x2048", "level": "2K", "custom": False})
    p = da.build_payload("x", "gemini-3.1-flash-image", GEMINI, opts[1], "high", "jpeg", 1)
    self.assertEqual((p["resolutionLevel"], p["outputFormat"], p["size"]), ("1K", "png", "1344x768"))
    self.assertNotIn("quality", p)

  def test_validate(self):
    self.assertTrue(da.validate("  "))
    self.assertTrue(da.validate("字" * 1001))
    self.assertEqual(da.validate("苹果"), "")


GPT_RANGE = {**OPENAI, "customSize": True, "edgeMultiple": 16, "minPixels": 655360, "maxPixels": 8294400,
             "maxLongEdge": 3840, "maxAspectRatio": 3.0, "sizeValidation": {"mode": "range"}}
GEMINI_RATIO = {**GEMINI, "customSize": True, "sizeValidation": {"mode": "aspectRatio"},
                "kLevels": [{"level": "1K", "orientations": [{"name": "方图", "size": "1024x1024"}],
                             "nativeSizes": [{"size": "1024x1024", "aspectRatio": "1:1"}, {"size": "896x1152", "aspectRatio": "4:5"}]}]}


class CustomSizeTests(unittest.TestCase):
  def test_range_model_offers_custom(self):
    opts = da.size_options(GPT_RANGE)
    self.assertEqual(opts[-1]["label"], "自定义宽高")
    self.assertTrue(opts[-1]["custom"])
    self.assertIn("宽高为 16 的倍数", da.custom_size_rule(GPT_RANGE))

  def test_check_custom_size(self):
    c = GPT_RANGE
    self.assertEqual(da.check_custom_size(1024, 1536, c), "")
    self.assertEqual(da.check_custom_size(2048, 2048, c), "")
    self.assertIn("16 的倍数", da.check_custom_size(1000, 1024, c))
    self.assertIn("太小", da.check_custom_size(512, 512, c))
    self.assertIn("太大", da.check_custom_size(3840, 3840, c))
    self.assertIn("最长边", da.check_custom_size(3856, 1024, c))
    self.assertIn("长宽比", da.check_custom_size(3072, 1008, c))

  def test_custom_payload(self):
    opt = {**da.size_options(GPT_RANGE)[-1], "size": "1200x1600"}
    self.assertEqual(da.build_payload("x", "m", GPT_RANGE, opt)["size"], "1200x1600")

  def test_fit_custom_size(self):
    c = GPT_RANGE
    self.assertEqual(da.fit_custom_size(800, 800, c), (816, 816))
    self.assertEqual(da.fit_custom_size(1024, 1536, c), (1024, 1536))  # 本身合规不变
    self.assertEqual(da.fit_custom_size(1000, 1024, c), (1008, 1024))  # 只是不满足 16 的倍数
    w, h = da.fit_custom_size(600, 900, c)
    self.assertEqual(da.check_custom_size(w, h, c), "")
    self.assertIsNone(da.fit_custom_size(3840, 3840, c))  # 太大不处理
    self.assertIsNone(da.fit_custom_size(3072, 1008, c))  # 长宽比超限不处理

  def test_resize_to(self):
    import io
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (816, 816), "red").save(buf, format="JPEG")
    out = da.resize_to(buf.getvalue(), 800, 800, "jpeg")
    self.assertEqual(Image.open(io.BytesIO(out)).size, (800, 800))
    self.assertEqual(da.content_type(out), "image/jpeg")
    buf = io.BytesIO()
    Image.new("RGBA", (1008, 1024)).save(buf, format="PNG")
    out = da.resize_to(buf.getvalue(), 1000, 1024, "png")
    self.assertEqual(Image.open(io.BytesIO(out)).size, (1000, 1024))

  def test_gemini_lists_native_ratios_no_custom(self):
    labels = [o["label"] for o in da.size_options(GEMINI_RATIO)]
    self.assertEqual(labels, ["1K · 方图 1024x1024", "1K · 4:5 896x1152"])


class ReferenceTests(unittest.TestCase):
  def test_content_type(self):
    self.assertEqual(da.content_type(b"\xff\xd8\xff\xe0xx"), "image/jpeg")
    self.assertEqual(da.content_type(b"\x89PNG\r\n\x1a\nxx"), "image/png")
    self.assertEqual(da.content_type(b"RIFF1234WEBPxx"), "image/webp")
    self.assertEqual(da.content_type(b"BM123"), "")

  def test_oss_signature(self):
    creds = {"accessKeyId": "AK", "accessKeySecret": "SK", "securityToken": "TOK"}
    h = da.oss_put_headers("bkt", "a/b.jpg", "image/jpeg", creds, date="Thu, 27 Nov 2026 10:00:00 GMT")
    import base64, hashlib, hmac
    want = base64.b64encode(hmac.new(b"SK", b"PUT\n\nimage/jpeg\nThu, 27 Nov 2026 10:00:00 GMT\n"
                                     b"x-oss-security-token:TOK\n/bkt/a/b.jpg", hashlib.sha1).digest()).decode()
    self.assertEqual(h["Authorization"], "OSS AK:" + want)
    self.assertEqual(h["x-oss-security-token"], "TOK")

  def test_payload_with_refs(self):
    p = da.build_payload("x", "m", OPENAI, da.size_options(OPENAI)[1], ref_keys=["k1", "k2"])
    self.assertEqual(p["sourceReferences"], [{"objectKey": "k1", "index": 1}, {"objectKey": "k2", "index": 2}])

  @mock.patch("requests.put")
  def test_upload_flow(self, put):
    put.return_value = mock.Mock(status_code=200, headers={"ETag": '"E1"'})
    dam = da.DamAPI(mock.Mock())
    sent = []

    def fake(method, path, retries=0, **kw):
      sent.append((path, kw.get("json")))
      if path.endswith("/init"):
        fid = kw["json"]["files"][0]["clientFileId"]
        return {"uploadBatchId": "B", "bucket": "bkt", "endpoint": "https://oss-cn-shanghai.aliyuncs.com",
                "credentials": {"accessKeyId": "AK", "accessKeySecret": "SK", "securityToken": "T"},
                "items": [{"clientFileId": fid, "objectKey": "bzdam/ai-source/x.jpg", "contentType": "image/jpeg"}]}
      return {"items": [{"clientFileId": kw["json"]["items"][0]["clientFileId"], "objectKey": "bzdam/ai-source/x.jpg"}]}

    dam._request = fake
    self.assertEqual(dam.upload_references(7, [(b"\xff\xd8\xff123", "a.jpg")]), ["bzdam/ai-source/x.jpg"])
    self.assertEqual(put.call_args[0][0], "https://bkt.oss-cn-shanghai.aliyuncs.com/bzdam/ai-source/x.jpg")
    self.assertEqual(sent[0][1]["conversationId"], 7)
    self.assertEqual(sent[1][1]["items"][0]["etag"], '"E1"')

  def test_upload_rejects_unknown_type(self):
    dam = da.DamAPI(mock.Mock())
    with self.assertRaisesRegex(ValueError, "不是 JPG"):
      dam.upload_references(7, [(b"BM123", "a.bmp")])


def _ok_resp(data):
  return mock.Mock(status_code=200, text='{"code":"0"}', json=lambda: {"code": "0", "data": data})


class LockTests(unittest.TestCase):
  def _dam(self):
    import threading
    api = mock.Mock()
    api._lock = threading.RLock()
    with mock.patch.object(da.DamAPI, "_load_disk_cache", lambda self: setattr(self, "_stale", set())):
      return da.DamAPI(api), api

  def test_dam_requests_use_own_session_without_shared_lock(self):
    """DAM 请求走独立连接池，不占智能扩图共用的 api._lock，扩图请求不会被 DAM 的慢请求堵住"""
    dam, api = self._dam()
    held = []

    def fake_get(url, **kw):
      held.append(api._lock._is_owned())
      self.assertEqual(kw["timeout"], da.DAM_TIMEOUT)
      return _ok_resp({"ok": 1})

    dam.http.get = fake_get
    dam.headers = {"token": "T"}
    self.assertEqual(dam._request("get", "/x"), {"ok": 1})
    self.assertEqual(held, [False])
    api.session.get.assert_not_called()

  @mock.patch("time.sleep")
  def test_network_error_retries_quickly(self, sleep):
    dam, _ = self._dam()
    dam.headers = {"token": "T"}
    dam.http.get = mock.Mock(side_effect=[requests.ConnectTimeout(), requests.ReadTimeout(), _ok_resp(5)])
    self.assertEqual(dam._request("get", "/x", retries=2), 5)
    self.assertEqual([c.args[0] for c in sleep.call_args_list], [1, 2])
    dam.http.get = mock.Mock(side_effect=requests.ConnectTimeout())
    with self.assertRaises(requests.ConnectTimeout):
      dam._request("get", "/x")  # 默认不重试（提交出图等不可重复的请求）
    self.assertEqual(dam.http.get.call_count, 1)

  def test_slow_login_does_not_block_requests_with_credentials(self):
    """一个线程在慢慢换凭据时，已经拿到凭据的请求可以直接发，不用等"""
    import threading
    dam, _ = self._dam()
    dam.http.get = mock.Mock(return_value=_ok_resp("ok"))
    started, release = threading.Event(), threading.Event()

    def slow_login():
      started.set()
      release.wait(5)
      dam.headers = {"token": "NEW"}

    dam._login = slow_login
    t = threading.Thread(target=dam._current_headers)
    t.start()
    started.wait(5)
    # 换凭据进行中：此时 headers 为空的线程要排队；但设置了旧凭据后，请求不应被登录锁卡住
    dam.headers = {"token": "OLD"}
    done = []
    t2 = threading.Thread(target=lambda: done.append(dam._request("get", "/x")))
    t2.start()
    t2.join(2)
    self.assertEqual(done, ["ok"])
    release.set()
    t.join(5)

  def test_concurrent_logins_happen_once(self):
    import threading
    dam, _ = self._dam()
    calls = []

    def login():
      calls.append(1)
      time.sleep(0.2)
      dam.headers = {"token": "T"}

    dam._login = login
    threads = [threading.Thread(target=dam._current_headers) for _ in range(5)]
    for t in threads:
      t.start()
    for t in threads:
      t.join(5)
    self.assertEqual(len(calls), 1)

  def test_keepalive_stops_when_otp_needed(self):
    dam, _ = self._dam()
    from modules.baozun_expand.baozun_api import LoginRequired
    dam._request = mock.Mock(side_effect=LoginRequired())
    with mock.patch("threading.Thread") as T:
      dam.start_keepalive()
      dam.start_keepalive()  # 只会启动一次
      self.assertEqual(T.call_count, 1)
      run = T.call_args.kwargs["target"]
    run()  # 遇到需要验证码直接退出，不会循环触发验证码邮件
    self.assertFalse(dam._keepalive_started)
    self.assertEqual(dam._request.call_count, 1)


class FlowTests(unittest.TestCase):
  def make(self, responses):
    dam = da.DamAPI(mock.Mock())
    calls = []

    def fake(method, path, retries=0, **kw):
      calls.append(path)
      r = responses.pop(0)
      if isinstance(r, Exception):
        raise r
      return r

    dam._request = fake
    return dam, calls

  def test_send_timeout_recovers_message(self):
    dam, _ = self.make([requests.ReadTimeout(), [{"id": 1, "role": "user"}, {"id": 9, "role": "assistant"}]])
    self.assertEqual(dam.send(5, {}), 9)

  def test_send_timeout_without_message_not_charged(self):
    dam, _ = self.make([requests.ReadTimeout(), [{"id": 1, "role": "user"}]])
    with self.assertRaisesRegex(ValueError, "未扣额度"):
      dam.send(5, {})

  @mock.patch("time.sleep")
  def test_wait_survives_timeouts(self, _):
    done = {"status": "COMPLETED", "images": [{"id": 7}]}
    dam, _ = self.make([requests.ReadTimeout(), {"status": "PENDING"}, requests.ConnectionError(), done])
    self.assertEqual(dam.wait(3), [{"id": 7}])

  @mock.patch("time.sleep")
  def test_wait_failed(self, _):
    dam, _ = self.make([{"status": "FAILED", "errorMessage": "内容违规"}])
    with self.assertRaisesRegex(ValueError, "内容违规"):
      dam.wait(3)

  def test_wait_outlasts_dam_timeout(self):
    """宝尊 15 分 26 秒才判超时：网站要等到它，显示真正的原因"""
    dam, clock = da.DamAPI(mock.Mock()), [0.0]

    def fake(*a, **kw):
      return {"status": "FAILED", "errorMessage": "任务运行超时，请重试"} if clock[0] >= 926 else {"status": "PROCESSING"}

    dam._request = fake
    with mock.patch("time.time", lambda: clock[0]), \
         mock.patch("time.sleep", lambda s: clock.__setitem__(0, clock[0] + s)), \
         self.assertRaisesRegex(ValueError, "任务运行超时"):
      dam.wait(3, poll_interval=2)

  def test_failed_job_clears_progress_bar(self):
    from modules.baozun_dam import app as dam_app
    job = {"message": 3, "submitted_at": 0, "model_name": "x", "estimate": 60,
           "payload": {"model": "gpt-image-2", "quality": "low", "outputFormat": "jpeg"}}
    dam = mock.Mock()
    dam.wait.side_effect = ValueError("任务运行超时，请重试")
    with mock.patch.object(dam_app, "get_dam_api", return_value=dam), \
         mock.patch.object(dam_app.st, "progress") as progress, \
         self.assertRaisesRegex(ValueError, "任务运行超时"):
      dam_app._run_job(job, mock.Mock())
    progress.return_value.empty.assert_called_once()

  def test_slow_hint(self):
    m = "gpt-image-2.5-sunburst"
    self.assertTrue(da.slow_hint(m, {"size": "auto"}, True))
    self.assertTrue(da.slow_hint(m, {"size": "1920x1088"}, True))
    self.assertFalse(da.slow_hint(m, {"size": "1024x1024"}, True))
    self.assertFalse(da.slow_hint(m, {"size": None}, True))
    self.assertFalse(da.slow_hint(m, {"size": "auto"}, False))
    self.assertFalse(da.slow_hint("gemini-2.5-flash-image", {"size": "auto"}, True))


class TimingTests(unittest.TestCase):
  """预计耗时按模型 + 质量档分开统计"""

  def setUp(self):
    import tempfile
    from pathlib import Path
    from modules.baozun_dam import app as dam_app
    self.app = dam_app
    self.tmp = tempfile.TemporaryDirectory()
    patcher = mock.patch.object(dam_app, "TIMINGS_FILE", Path(self.tmp.name) / "t.json")
    patcher.start()
    self.addCleanup(patcher.stop)
    self.addCleanup(self.tmp.cleanup)

  def test_quality_separated(self):
    a = self.app
    for s in (20, 30, 40):
      a.record_timing("gpt", s, "low")
    a.record_timing("gpt", 400, "high")
    self.assertEqual(a.estimate_seconds("gpt", "low"), 30)
    self.assertEqual(a.estimate_seconds("gpt", "high"), 400)

  def test_unknown_quality_uses_default_not_other_quality(self):
    a = self.app
    a.record_timing("gpt", 26, "low")
    self.assertEqual(a.estimate_seconds("gpt", "high"), a.DEFAULT_ESTIMATES["high"])
    self.assertEqual(a.estimate_seconds("gpt", "medium"), a.DEFAULT_ESTIMATES["medium"])

  def test_model_without_quality(self):
    a = self.app
    self.assertEqual(a.estimate_seconds("gemini"), a.DEFAULT_ESTIMATE)
    a.record_timing("gemini", 50)
    self.assertEqual(a.estimate_seconds("gemini"), 50)
    self.assertEqual(a.estimate_seconds("other"), 50)  # 没有该模型记录时用全部记录


class PreviewTests(unittest.TestCase):
  """生成结果的缩略图尺寸"""

  def _png(self, size):
    import io
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", size).save(buf, format="PNG")
    return buf.getvalue()

  def test_fits_box(self):
    from modules.baozun_dam.app import preview_width
    for size, want in (((1024, 1024), 420), ((1024, 2048), 210), ((2048, 1024), 420), ((200, 100), 200)):
      self.assertEqual(preview_width(self._png(size), (420, 420)), want, size)

  def test_bad_bytes_use_box_width(self):
    from modules.baozun_dam.app import preview_width
    self.assertEqual(preview_width(b"x", (420, 420)), 420)


if __name__ == "__main__":
  unittest.main()

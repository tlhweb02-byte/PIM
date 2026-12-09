"""智能扩图对外接口的离线测试：python -m unittest test_expand_api

在本机随机端口起真实的接口服务，平台接口换成假的（不连宝尊、不扣额度），账号库、统计库换成临时文件。
"""
import base64
import io
import json
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
import uuid
from pathlib import Path
from unittest import mock

from PIL import Image

from modules import api_keys, auth, expand_api, usage
from tools import api_keys as api_keys_cli


def png(w=400, h=300, color=(200, 80, 40)):
  buf = io.BytesIO()
  Image.new("RGB", (w, h), color).save(buf, format="PNG")
  return buf.getvalue()


class FakeQuick:
  """假的快速线路：记下提交的参数，按 gate 控制什么时候出结果"""

  def __init__(self):
    self.submitted, self.gate, self.fail = [], threading.Event(), None
    self.gate.set()

  def upload_image(self, data, filename):
    self.uploaded = (len(data), filename)
    return "ATT-0001"

  def submit_image_expand(self, **kw):
    if self.fail:
      raise self.fail
    self.submitted.append(kw)
    return "REC-0001"

  def get_image_expand_result(self, record, expected_count=1, **kw):
    self.gate.wait(5)
    return [f"https://example.com/r{i}.png" for i in range(expected_count)]


class ParamTests(unittest.TestCase):
  def test_defaults(self):
    p = expand_api.parse_params({})
    self.assertEqual((p["route"], p["count"], p["ratio"], p["pad"], p["anchor"]), ("quick", 1, None, 0.4, "居中"))

  def test_modes(self):
    p = expand_api.parse_params({"ratio": "16:9", "expand": "60", "anchor": "left"})
    self.assertEqual((p["ratio"], p["pad"], p["anchor"]), ((16, 9), 0.6, "靠左"))
    p = expand_api.parse_params({"width": 1200, "height": "1000"})
    self.assertEqual(p["custom"], (1200, 1000))
    p = expand_api.parse_params({"top": 50, "left": "25"})
    self.assertEqual(p["edges"], {"top": 0.5, "bottom": 0, "left": 0.25, "right": 0})

  def test_rejects(self):
    for fields in ({"route": "x"}, {"count": 5}, {"count": "1.5"}, {"ratio": "2:1"}, {"expand": 5},
                   {"anchor": "middle"}, {"width": 100}, {"top": 120}, {"ratio": "1:1", "top": 10},
                   {"width": 1, "height": 1, "left": 1}, {"prompt": "x" * 801}):
      with self.subTest(fields=fields), self.assertRaises(expand_api.ApiError) as cm:
        expand_api.parse_params(fields)
      self.assertEqual(cm.exception.status, 400)

  def test_image(self):
    self.assertEqual(expand_api.read_image(png(40, 30)), (40, 30, ".png"))
    for bad in (b"", b"not an image"):
      with self.assertRaises(expand_api.ApiError):
        expand_api.read_image(bad)
    gif = io.BytesIO()
    Image.new("RGB", (4, 4)).save(gif, format="GIF")
    with self.assertRaises(expand_api.ApiError):
      expand_api.read_image(gif.getvalue())

  def test_base64(self):
    data = png(10, 10)
    raw = base64.b64encode(data).decode()
    self.assertEqual(expand_api.decode_base64(raw), data)
    self.assertEqual(expand_api.decode_base64("data:image/png;base64," + raw), data)


class ServerTests(unittest.TestCase):
  def setUp(self):
    self.tmp = tempfile.TemporaryDirectory()
    self.patches = [mock.patch.object(auth, "DB_PATH", Path(self.tmp.name) / "users.db"),
                    mock.patch.object(usage, "DB_PATH", Path(self.tmp.name) / "stats.db"),
                    mock.patch.object(expand_api.Handler, "log_message", lambda *a: None)]
    for p in self.patches:
      p.start()
    with mock.patch.object(auth, "invite_code", return_value="code"):
      auth.register("ai_user", "secret123", "secret123", "code")
      auth.register("other", "secret123", "secret123", "code")
    self.key, self.key_id = api_keys.create("ai_user", "测试")
    self.other_key, _ = api_keys.create("other")
    self.quick, self.dam = FakeQuick(), object()
    self.service = expand_api.Service(lambda: self.quick, lambda: self.dam)
    self.server = expand_api.make_server(self.service, "127.0.0.1", 0)
    self.base = f"http://127.0.0.1:{self.server.server_address[1]}{expand_api.PREFIX}"
    threading.Thread(target=self.server.serve_forever, daemon=True).start()

  def tearDown(self):
    self.quick.gate.set()
    self.server.shutdown()
    self.server.server_close()
    for p in reversed(self.patches):
      p.stop()
    self.tmp.cleanup()

  def call(self, method, path, body=None, key=None, raw=None, ctype="application/json"):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(self.base + path, data=data, method=method)
    if data is not None:
      req.add_header("Content-Type", ctype)
    if key:
      req.add_header("Authorization", f"Bearer {key}")
    try:
      with urllib.request.urlopen(req, timeout=10) as resp:
        return resp.status, json.loads(resp.read() or b"null")
    except urllib.error.HTTPError as e:
      return e.code, json.loads(e.read() or b"null")

  def submit(self, key=None, **fields):
    return self.call("POST", "/jobs", {"image": base64.b64encode(png()).decode(), "filename": "a.png", **fields},
                     key=key or self.key)

  def test_public_endpoints(self):
    self.assertEqual(self.call("GET", "/health"), (200, {"ok": True}))
    status, body = self.call("GET", "/options")
    self.assertEqual(status, 200)
    self.assertIn("参数", body)
    self.assertEqual(self.call("GET", "/nope")[0], 404)

  def test_auth(self):
    self.assertEqual(self.submit(key="rk_wrong")[0], 401)
    self.assertEqual(self.call("POST", "/jobs", {})[0], 401)
    api_keys.revoke(self.key_id)
    self.assertEqual(self.submit()[0], 401)
    # 网站 / 插件登录令牌也能用
    token = auth.create_session(auth.login("ai_user", "secret123")["id"])
    self.assertEqual(self.submit(key=token)[0], 202)

  def test_quick_flow(self):
    status, job = self.submit(ratio="1:1", expand=50, count=2)
    self.assertEqual(status, 202, job)
    self.assertEqual(job["canvas"], {"width": 600, "height": 600})
    status, job = self.call("GET", f"/jobs/{job['id']}?wait=5", key=self.key)
    self.assertEqual((status, job["status"]), (200, "succeeded"), job)
    self.assertEqual(len(job["urls"]), 2)
    sent = self.quick.submitted[0]
    self.assertEqual((sent["background_weight"], sent["background_height"], sent["left_distance"], sent["top_distance"],
                      sent["generated_num"]), (600, 600, 100, 150, 2))
    rows = usage.load()
    self.assertEqual([(r["tool"], r["ok"], r["images"], r["model"], r["user"]) for r in rows],
                     [("expand", 1, 2, "快速", "ai_user")])
    # 别人查不到
    self.assertEqual(self.call("GET", f"/jobs/{job['id']}", key=self.other_key)[0], 404)

  def test_multipart(self):
    boundary = uuid.uuid4().hex
    parts = [(b'Content-Disposition: form-data; name="top"\r\n\r\n', b"30"),
             (b'Content-Disposition: form-data; name="image"; filename="b.png"\r\nContent-Type: image/png\r\n\r\n',
              png())]
    raw = b"".join(b"--" + boundary.encode() + b"\r\n" + head + body + b"\r\n" for head, body in parts)
    raw += b"--" + boundary.encode() + b"--\r\n"
    status, job = self.call("POST", "/jobs", raw=raw, key=self.key, ctype=f"multipart/form-data; boundary={boundary}")
    self.assertEqual(status, 202, job)
    self.assertEqual(job["canvas"], {"width": 400, "height": 390})

  def test_bad_requests(self):
    self.assertEqual(self.call("POST", "/jobs", {"ratio": "1:1"}, key=self.key)[0], 400)  # 没图
    self.assertEqual(self.submit(top=0)[0], 400)  # 没有扩展
    status, body = self.submit(route="volcengine", top=150)
    self.assertEqual(status, 400)
    self.assertEqual(self.call("POST", "/jobs", raw=b"{oops", key=self.key)[0], 400)

  def test_dam_check(self):
    status, body = self.submit(route="tukeli", width=4000, height=300)  # 宽高比超过 3:1
    self.assertEqual(status, 400)
    self.assertIn("图可丽线路", body["error"])
    self.assertNotIn("DAM", body["error"])

  def test_dam_flow(self):
    def execute(dam, job, prepare, write, on_tick=None):
      self.assertIs(dam, self.dam)
      payload, files = prepare()
      self.assertEqual(payload["outpainting"]["provider"], "VOLCENGINE")
      self.assertEqual(payload["outpainting"]["prompt"], "海边")
      write("上传图片...")
      job["timing"] = {"生成": 12.0}
      return [{"status": "SUCCEEDED", "imageUrl": "https://example.com/d.png"}, {"status": "FAILED"}]

    with mock.patch("modules.baozun_dam.material.execute", execute):
      status, job = self.submit(route="volcengine", right=50, prompt="海边")
      self.assertEqual(status, 202, job)
      status, job = self.call("GET", f"/jobs/{job['id']}?wait=5", key=self.key)
    self.assertEqual((job["status"], job["urls"]), ("succeeded", ["https://example.com/d.png"]))
    self.assertEqual(usage.load()[0]["model"], "火山云")

  def test_failure_and_login(self):
    from modules.baozun_expand.baozun_api import LoginRequired
    self.quick.fail = ValueError("宝尊返回错误")
    _, job = self.submit()
    _, job = self.call("GET", f"/jobs/{job['id']}?wait=5", key=self.key)
    self.assertEqual((job["status"], job["error"]), ("failed", "平台返回错误"))
    self.quick.fail = LoginRequired()
    _, job = self.submit()
    _, job = self.call("GET", f"/jobs/{job['id']}?wait=5", key=self.key)
    self.assertIn("验证码", job["error"])
    self.assertEqual([r["ok"] for r in usage.load()], [0, 0])

  def test_limits(self):
    self.quick.gate.clear()
    self.assertEqual(self.submit()[0], 202)
    self.assertEqual(self.submit()[0], 202)
    status, body = self.submit()
    self.assertEqual(status, 429)
    self.assertEqual(self.submit(key=self.other_key)[0], 202)  # 别人不受影响
    self.quick.gate.set()
    with mock.patch.object(expand_api, "DAILY_LIMIT", 2):  # 被拒的那次不计数
      for _ in range(50):
        if all(j["status"] == "succeeded" for j in self.service.jobs.values()):
          break
        time.sleep(0.05)
      status, body = self.submit()
    self.assertEqual(status, 429)
    self.assertIn("今天", body["error"])

  def test_too_large(self):
    with mock.patch.object(expand_api, "MAX_BODY", 100):
      self.assertEqual(self.submit()[0], 413)


class KeyTests(unittest.TestCase):
  def setUp(self):
    self.tmp = tempfile.TemporaryDirectory()
    self.patch = mock.patch.object(auth, "DB_PATH", Path(self.tmp.name) / "users.db")
    self.patch.start()
    with mock.patch.object(auth, "invite_code", return_value="code"):
      auth.register("ai_user", "secret123", "secret123", "code")

  def tearDown(self):
    self.patch.stop()
    self.tmp.cleanup()

  def test_keys(self):
    key, key_id = api_keys.create(" ai_user ", "备注")
    self.assertTrue(key.startswith("rk_"))
    self.assertEqual(api_keys.user_from_key(key)["username"], "ai_user")
    self.assertNotIn(key.encode(), auth.DB_PATH.read_bytes())  # 只存摘要
    self.assertIsNotNone(api_keys.list_keys()[0]["last_used"])
    self.assertIsNone(api_keys.user_from_key("rk_x"))
    self.assertIsNone(api_keys.user_from_key(key[3:]))
    self.assertTrue(api_keys.revoke(key_id))
    self.assertFalse(api_keys.revoke(key_id))
    self.assertIsNone(api_keys.user_from_key(key))
    with self.assertRaises(ValueError):
      api_keys.create("nobody")

  def test_cli(self):
    with mock.patch("builtins.print") as out:
      self.assertEqual(api_keys_cli.main(["create", "ai_user", "我的", "AI"]), 0)
      self.assertEqual(api_keys_cli.main(["list"]), 0)
      self.assertEqual(api_keys_cli.main(["bad"]), 1)
    text = "\n".join(str(c.args[0]) for c in out.call_args_list)
    self.assertIn("rk_", text)
    self.assertIn("我的 AI", text)


if __name__ == "__main__":
  unittest.main()

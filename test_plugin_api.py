"""Figma 插件账号接口的离线测试：python -m unittest test_plugin_api

在本机随机端口起一个真实的接口服务，账号库换成临时文件，不影响线上账号。
"""
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

import plugin_api
from modules import auth

CODE = "2027pim"


class PluginApiTests(unittest.TestCase):
  @classmethod
  def setUpClass(cls):
    cls.quiet = mock.patch.object(plugin_api.Handler, "log_message", lambda *args: None)
    cls.quiet.start()
    cls.server = plugin_api.make_server("127.0.0.1", 0)
    cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}{plugin_api.PREFIX}"
    cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
    cls.thread.start()

  @classmethod
  def tearDownClass(cls):
    cls.server.shutdown()
    cls.server.server_close()
    cls.quiet.stop()

  def setUp(self):
    self.tmp = tempfile.TemporaryDirectory()
    self.patches = [mock.patch.object(auth, "DB_PATH", Path(self.tmp.name) / "users.db"),
                    mock.patch.object(auth, "invite_code", return_value=CODE),
                    mock.patch.object(auth.users_sheet, "notify")]
    for p in self.patches:
      p.start()
    auth._fails.clear()
    plugin_api._hits.clear()

  def tearDown(self):
    for p in self.patches:
      p.stop()
    self.tmp.cleanup()

  def call(self, method, path, body=None, token=None, headers=None, raw=None):
    data = raw if raw is not None else (None if body is None else json.dumps(body).encode())
    req = urllib.request.Request(self.base + path, data=data, method=method)
    if data is not None:
      req.add_header("Content-Type", "application/json")
    if token:
      req.add_header("Authorization", f"Bearer {token}")
    for k, v in (headers or {}).items():
      req.add_header(k, v)
    try:
      with urllib.request.urlopen(req, timeout=10) as resp:
        text = resp.read().decode()
        return resp.status, (json.loads(text) if text else None), resp.headers
    except urllib.error.HTTPError as e:
      text = e.read().decode()
      return e.code, (json.loads(text) if text else None), e.headers

  def register(self, name="设计师 01", password="secret1"):
    return self.call("POST", "/register", {"username": name, "password": password, "confirm": password, "invite": CODE})

  def test_register_login_me_logout(self):
    status, data, headers = self.register()
    self.assertEqual(status, 200)
    self.assertEqual(data["user"]["username"], "设计师 01")
    self.assertNotIn("pw_hash", data["user"])
    self.assertEqual(headers["Access-Control-Allow-Origin"], "*")
    self.assertEqual(headers["Cache-Control"], "no-store")

    status, data, _ = self.call("POST", "/login", {"username": " 设计师  01 ", "password": "secret1"})
    self.assertEqual(status, 200)
    token = data["token"]
    self.assertGreater(data["expires_at"], 0)
    # 和网站共用一套账号：网站那边能用这个令牌认出同一个人
    self.assertEqual(auth.user_from_token(token)["username"], "设计师 01")

    status, data, _ = self.call("GET", "/me", token=token)
    self.assertEqual((status, data["user"]["username"]), (200, "设计师 01"))

    self.assertEqual(self.call("POST", "/logout", {}, token=token)[0], 200)
    status, data, _ = self.call("GET", "/me", token=token)
    self.assertEqual(status, 401)
    self.assertIn("重新登录", data["error"])

  def test_website_account_can_log_in(self):
    auth.register("老用户", "secret1", "secret1", CODE)  # 在网站上注册的账号
    status, data, _ = self.call("POST", "/login", {"username": "老用户", "password": "secret1"})
    self.assertEqual((status, data["user"]["username"]), (200, "老用户"))

  def test_login_errors(self):
    self.register()
    status, data, _ = self.call("POST", "/login", {"username": "设计师 01", "password": "wrong-pw"})
    self.assertEqual((status, data["error"]), (401, "用户名或密码错误"))
    status, data, _ = self.call("POST", "/login", {"username": "", "password": ""})
    self.assertEqual(status, 401)
    for _ in range(auth.MAX_FAILS):
      self.call("POST", "/login", {"username": "设计师 01", "password": "wrong-pw"})
    status, data, _ = self.call("POST", "/login", {"username": "设计师 01", "password": "secret1"})
    self.assertEqual(status, 401)
    self.assertIn("错误次数过多", data["error"])

  def test_register_errors(self):
    status, data, _ = self.call("POST", "/register", {"username": "tom", "password": "secret1", "invite": "nope"})
    self.assertEqual((status, data["error"]), (400, "邀请码不正确"))
    self.register("tom")
    status, data, _ = self.register("TOM")
    self.assertEqual((status, data["error"]), (400, "用户名已被注册"))
    with mock.patch.object(auth, "invite_code", return_value=""):
      status, data, _ = self.register("jerry")
    self.assertEqual((status, data["error"]), (400, "暂未开放注册"))

  def test_change_password_revokes_plugin_token(self):
    self.register()
    token = self.call("POST", "/login", {"username": "设计师 01", "password": "secret1"})[1]["token"]
    uid = auth.user_from_token(token)["id"]
    auth.change_password(uid, "secret1", "secret2", "secret2", keep_token="website-token")
    self.assertEqual(self.call("GET", "/me", token=token)[0], 401)

  def test_bad_requests(self):
    self.assertEqual(self.call("GET", "/me")[0], 401)
    self.assertEqual(self.call("GET", "/me", headers={"Authorization": "Basic abc"})[0], 401)
    self.assertEqual(self.call("GET", "/login")[0], 404)
    self.assertEqual(self.call("GET", "/nope")[0], 404)
    self.assertEqual(self.call("POST", "/login", raw=b"{not json")[0], 400)
    self.assertEqual(self.call("POST", "/login", raw=b"[1,2]")[0], 400)
    self.assertEqual(self.call("POST", "/login", {"username": 1, "password": "x"})[0], 400)
    self.assertEqual(self.call("POST", "/login", raw=b"x" * (plugin_api.MAX_BODY + 1))[0], 413)
    status, data, _ = self.call("GET", "/health")
    self.assertEqual((status, data), (200, {"ok": True}))

  def test_cors_preflight(self):
    status, data, headers = self.call("OPTIONS", "/login", headers={"Origin": "null", "Access-Control-Request-Method": "POST"})
    self.assertEqual((status, data), (204, None))
    self.assertEqual(headers["Access-Control-Allow-Origin"], "*")
    self.assertIn("Authorization", headers["Access-Control-Allow-Headers"])

  def test_ip_rate_limit(self):
    body = {"username": "nobody", "password": "secret1"}
    for _ in range(plugin_api.IP_LIMIT):
      self.call("POST", "/login", body, headers={"X-Real-IP": "1.2.3.4"})
    status, data, _ = self.call("POST", "/login", body, headers={"X-Real-IP": "1.2.3.4"})
    self.assertEqual(status, 429)
    self.assertIn("尝试次数过多", data["error"])
    self.assertEqual(self.call("POST", "/login", body, headers={"X-Real-IP": "5.6.7.8"})[0], 401)  # 别的 IP 不受影响


if __name__ == "__main__":
  unittest.main()

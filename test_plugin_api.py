"""Figma 插件账号接口的离线测试：python -m unittest test_plugin_api

在本机随机端口起一个真实的接口服务，账号库换成临时文件，不影响线上账号。
"""
import hashlib
import json
import re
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


class ServerTestCase(unittest.TestCase):
  """在本机随机端口起一个真实的接口服务"""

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


class PluginApiTests(ServerTestCase):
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


class UpdateTests(ServerTestCase):
  """热更新：版本信息和文件下发（插件目录换成临时文件夹）"""

  # 四款插件都支持热更新（浣客·图层搬家 v1.9.0 起、浣客·妙笔排图 v1.3.0 起、浣客·表格转稿 v1.1.0 起、浣客·切图命名 v1.1.0 起）
  VERSIONS = {"figma2psd": "1.9.1", "product-image": "1.3.1", "table-to-figma": "1.1.0", "slice-naming": "1.1.0"}

  def setUp(self):
    self.tmp = tempfile.TemporaryDirectory()
    root = Path(self.tmp.name)
    self.dirs, self.files = {}, {}
    for slug, version in self.VERSIONS.items():
      d = root / slug
      d.mkdir()
      files = {"manifest.json": f'{{"name": "{slug}"}}'.encode(), "app.js": f"console.log('新 {slug}')".encode(),
               "ui.html": f"<p>v{version}</p>".encode()}
      for name, data in files.items():
        (d / name).write_bytes(data)
      (d / "SOURCE.json").write_text(json.dumps({"version": version, "commit": "abc", "date": "2026-12-07"}))
      self.dirs[slug], self.files[slug] = d, files
    self.dir = self.dirs["figma2psd"]
    self.patch = mock.patch.object(plugin_api, "PLUGINS_DIR", root)
    self.patch.start()
    plugin_api._files.clear()

  def tearDown(self):
    self.patch.stop()
    self.tmp.cleanup()

  def test_info_and_files(self):
    for slug, version in self.VERSIONS.items():
      with self.subTest(slug=slug):
        files = self.files[slug]
        status, info, headers = self.call("GET", f"/update/{slug}")
        self.assertEqual((status, info["version"]), (200, version))
        self.assertEqual(headers["Access-Control-Allow-Origin"], "*")
        self.assertEqual(info["manifest_sha256"], hashlib.sha256(files["manifest.json"]).hexdigest())
        for key, name in (("app", "app.js"), ("ui", "ui.html")):
          meta = info[key]
          self.assertEqual(meta["url"], f"{plugin_api.PREFIX}/update/{slug}/{name}")
          self.assertEqual(meta["size"], len(files[name]))
          self.assertEqual(meta["sha256"], hashlib.sha256(files[name]).hexdigest())
          req = urllib.request.Request(self.base.replace(plugin_api.PREFIX, "") + meta["url"])
          with urllib.request.urlopen(req, timeout=10) as resp:
            self.assertEqual(resp.read(), files[name])
            self.assertTrue(resp.headers["Content-Type"].startswith("text/plain"))
            self.assertEqual(resp.headers["X-Content-Type-Options"], "nosniff")
            self.assertEqual(resp.headers["Access-Control-Allow-Origin"], "*")

  def test_product_ui_served_as_stored(self):
    # 妙笔排图：发出去的就是 figma_plugins/product-image/ 里的 ui.html（同步时已清空表格 ID 和 API Key），不另外读别处
    stored = b'<input id="spreadsheet-id" value=""><input id="api-key" value=""><p>v1.3.1</p>'
    (self.dirs["product-image"] / "ui.html").write_bytes(stored)
    meta = self.call("GET", "/update/product-image")[1]["ui"]
    self.assertEqual(meta["sha256"], hashlib.sha256(stored).hexdigest())
    with urllib.request.urlopen(self.base.replace(plugin_api.PREFIX, "") + meta["url"], timeout=10) as resp:
      self.assertEqual(resp.read(), stored)

  def test_file_change_picked_up(self):
    old = self.call("GET", "/update/figma2psd")[1]["app"]["sha256"]
    (self.dir / "app.js").write_bytes(b"console.log('newer one')")
    new = self.call("GET", "/update/figma2psd")[1]["app"]
    self.assertNotEqual(new["sha256"], old)
    self.assertEqual(new["size"], len(b"console.log('newer one')"))

  def test_not_found(self):
    self.assertEqual(self.call("GET", "/update/unknown-plugin")[0], 404)  # 不支持热更新的插件
    self.assertEqual(self.call("GET", "/update/product-image/SOURCE.json")[0], 404)
    self.assertEqual(self.call("GET", "/update/figma2psd/SOURCE.json")[0], 404)  # 只发白名单里的文件
    self.assertEqual(self.call("GET", "/update/figma2psd/..%2F..%2Fdata%2Fusers.db")[0], 404)
    self.assertEqual(self.call("GET", "/update/..")[0], 404)
    (self.dir / "app.js").unlink()  # 老版本没有 app.js：没有可用更新
    status, data, _ = self.call("GET", "/update/figma2psd")
    self.assertEqual((status, data["error"]), (404, "暂无可用更新"))

  def test_real_plugin_dir(self):
    # 网站上同步好的真实插件：有 app.js 时，信息要能正常生成，且 app.js 就是 code.js 里内置的那份
    self.patch.stop()
    try:
      real = plugin_api.PLUGINS_DIR / "figma2psd"
      if not (real / "app.js").exists():
        self.skipTest("当前同步的插件版本还没有热更新")
      info = plugin_api.update_info("figma2psd")
      self.assertIn(f"v{info['version']}", (real / "ui.html").read_text(encoding="utf-8"))
      self.assertIn((real / "app.js").read_text(encoding="utf-8"), (real / "code.js").read_text(encoding="utf-8"))
    finally:
      self.patch.start()

  def test_real_product_ui_scrubbed(self):
    # 网站上同步好的妙笔排图：热更新下发的 ui.html 不能带表格 ID 和 API Key（输入框为空），app.js 也不能有密钥
    self.patch.stop()
    try:
      real = plugin_api.PLUGINS_DIR / "product-image"
      ui = plugin_api._plugin_file("product-image", "ui.html")[0]
      self.assertEqual(ui, (real / "ui.html").read_bytes())
      self.assertNotRegex(ui, rb"AIza[0-9A-Za-z_-]{20,}")
      for field in (b"spreadsheet-id", b"api-key"):
        m = re.search(rb'<input\b[^>]*\bid="' + field + rb'"[^>]*>', ui)
        self.assertIsNotNone(m, field)
        self.assertIn(b'value=""', m.group(0))
      if (real / "app.js").exists():
        self.assertNotRegex((real / "app.js").read_bytes(), rb"AIza[0-9A-Za-z_-]{20,}")
        info = plugin_api.update_info("product-image")
        self.assertIn(f"v{info['version']}", ui.decode("utf-8"))
        self.assertIn((real / "app.js").read_text(encoding="utf-8"), (real / "code.js").read_text(encoding="utf-8"))
    finally:
      self.patch.start()


if __name__ == "__main__":
  unittest.main()


class SceneTests(ServerTestCase):
  """表格转化上传的场景图（modules/scene_store.py）"""

  def setUp(self):
    self.tmp = tempfile.TemporaryDirectory()
    self.patch = mock.patch.object(plugin_api.scene_store, "DIR", Path(self.tmp.name) / "scene")
    self.patch.start()

  def tearDown(self):
    self.patch.stop()
    self.tmp.cleanup()

  def _png(self):
    import io
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (4, 4), (200, 10, 10)).save(buf, "PNG")
    return buf.getvalue()

  def get(self, name):
    req = urllib.request.Request(f"{self.base}/scene/{name}")
    try:
      with urllib.request.urlopen(req, timeout=10) as resp:
        return resp.status, resp.read(), resp.headers
    except urllib.error.HTTPError as e:
      return e.code, e.read(), e.headers

  def test_serve_saved_image(self):
    data = self._png()
    url = plugin_api.scene_store.save(data)
    name = url.rsplit("/", 1)[1]
    self.assertTrue(url.startswith("https://rako.im/api/plugin/scene/"))
    status, body, headers = self.get(name)
    self.assertEqual(status, 200)
    self.assertEqual(body, data)
    self.assertEqual(headers["Content-Type"], "image/png")
    self.assertEqual(headers["Access-Control-Allow-Origin"], "*")  # Figma 插件要能取图
    self.assertIn("max-age", headers["Cache-Control"])

  def test_expired_and_bad_names(self):
    import os, time
    url = plugin_api.scene_store.save(self._png())
    name = url.rsplit("/", 1)[1]
    old = time.time() - 8 * 86400
    os.utime(plugin_api.scene_store.DIR / name, (old, old))
    self.assertEqual(self.get(name)[0], 404)
    self.assertFalse((plugin_api.scene_store.DIR / name).exists())  # 过期的顺手删掉
    for bad in ("x.png", "../users.db", "0" * 32 + ".gif"):
      self.assertEqual(self.get(bad)[0], 404)

  def post(self, data, token=None):
    req = urllib.request.Request(f"{self.base}/scene", data=data, method="POST")
    req.add_header("Content-Type", "application/octet-stream")
    if token:
      req.add_header("Authorization", f"Bearer {token}")
    try:
      with urllib.request.urlopen(req, timeout=10) as resp:
        return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
      return e.code, json.loads(e.read() or b"{}")

  def test_upload_needs_login(self):
    with mock.patch.object(auth, "user_from_token", return_value=None):
      status, data = self.post(self._png(), token="bad")
    self.assertEqual(status, 401)
    self.assertIn("登录", data["error"])
    self.assertEqual(list(plugin_api.scene_store.DIR.glob("*")) if plugin_api.scene_store.DIR.exists() else [], [])

  def test_upload_and_fetch(self):
    plugin_api._scene_hits.clear()
    with mock.patch.object(auth, "user_from_token", return_value={"id": 7, "username": "测试"}):
      status, data = self.post(self._png(), token="tok")
      self.assertEqual(status, 200)
      self.assertEqual(data["keep_days"], 7)
      name = data["url"].rsplit("/", 1)[1]
      self.assertEqual(self.get(name)[0], 200)
      status, data = self.post(b"not an image", token="tok")
      self.assertEqual(status, 400)
      self.assertIn("图片", data["error"])
      with mock.patch.object(plugin_api.scene_store, "MAX_BYTES", 10):
        status, data = self.post(self._png(), token="tok")
      self.assertEqual(status, 413)
      with mock.patch.object(plugin_api, "SCENE_DAILY", 2):
        status, data = self.post(self._png(), token="tok")
      self.assertEqual(status, 429)


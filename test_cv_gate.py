"""作品集 /cv、/cv2、/cv3 访问口令的离线测试：python -m unittest test_cv_gate

口令、签名密钥、账号库都换成临时文件；在本机随机端口起真实的 plugin_api 服务，
模拟 nginx 的 auth_request 子请求、口令页和解锁表单。
"""
import re
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from unittest import mock

import plugin_api
from modules import auth, cv_gate

PW = "666666"


class _NoRedirect(urllib.request.HTTPRedirectHandler):
  def redirect_request(self, *args, **kwargs):
    return None


OPENER = urllib.request.build_opener(_NoRedirect)


class CvGateTests(unittest.TestCase):
  @classmethod
  def setUpClass(cls):
    cls.quiet = mock.patch.object(plugin_api.Handler, "log_message", lambda *args: None)
    cls.quiet.start()
    cls.server = plugin_api.make_server("127.0.0.1", 0)
    cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
    threading.Thread(target=cls.server.serve_forever, daemon=True).start()

  @classmethod
  def tearDownClass(cls):
    cls.server.shutdown()
    cls.server.server_close()
    cls.quiet.stop()

  def setUp(self):
    self.tmp = Path(tempfile.mkdtemp())
    self.secrets = self.tmp / "secrets.toml"
    self.set_password(PW)
    self.patches = [mock.patch.object(cv_gate, "SECRETS_PATH", self.secrets),
                    mock.patch.object(cv_gate, "KEY_PATH", self.tmp / "cv_cookie.key"),
                    mock.patch.object(auth, "DB_PATH", self.tmp / "users.db"),
                    mock.patch.object(auth, "invite_code", return_value="code1234"),
                    mock.patch.object(auth.users_sheet, "notify")]
    for p in self.patches:
      p.start()
    cv_gate._fails.clear()
    cv_gate._secrets_cache[:] = [None, ""]

  def tearDown(self):
    for p in self.patches:
      p.stop()

  def set_password(self, pw):
    text = '[vpn]\nportal = "x"\n\n[cv]\n' + (f'password = "{pw}"\n' if pw is not None else "")
    self.secrets.write_text(text, encoding="utf-8")

  def call(self, method, path, cookie=None, form=None, ip="1.2.3.4"):
    data = urllib.parse.urlencode(form).encode() if form is not None else None
    req = urllib.request.Request(self.base + path, data=data, method=method)
    req.add_header("X-Real-IP", ip)
    if cookie:
      req.add_header("Cookie", cookie)
    if data is not None:
      req.add_header("Content-Type", "application/x-www-form-urlencoded")
    try:
      with OPENER.open(req, timeout=10) as resp:
        return resp.status, resp.read().decode(), resp.headers
    except urllib.error.HTTPError as e:
      return e.code, e.read().decode(), e.headers

  def check(self, cookie=None):
    return self.call("GET", plugin_api.CV_CHECK, cookie)[0]

  def unlock(self, pw, next_path="/cv", ip="1.2.3.4"):
    return self.call("POST", "/cv/unlock", form={"password": pw, "next": next_path}, ip=ip)

  def session_cookie(self, username):
    user = auth.register(username, "secret123", "secret123", "code1234")
    return f"{auth.COOKIE}={auth.create_session(user['id'])}"

  # ---------------------------------------------------------- 放行规则
  def test_没口令Cookie不放行(self):
    self.assertEqual(401, self.check())
    self.assertEqual(401, self.check("pim_cv=123.abc; other=1"))

  def test_没配置口令时公开(self):
    self.set_password(None)
    self.assertEqual(204, self.check())

  def test_longhui登录免口令_其他用户不行(self):
    self.assertEqual(cv_gate.OWNER, "longhui")
    self.assertIn('OWNER = "longhui"', (Path(__file__).parent / "modules" / "mod_pc.py").read_text(encoding="utf-8"))
    self.assertEqual(204, self.check(self.session_cookie("longhui")))
    self.assertEqual(401, self.check(self.session_cookie("zhangsan")))
    self.assertEqual(401, self.check(f"{auth.COOKIE}=not-a-token"))

  def test_输对口令写Cookie并跳回(self):
    status, _, headers = self.unlock(PW, "/cv/img/a.webp?x=1")
    self.assertEqual(303, status)
    self.assertEqual("/cv/img/a.webp", headers["Location"])
    cookie = headers["Set-Cookie"]
    for part in ("pim_cv=", "Path=/cv", "HttpOnly", "Secure", "SameSite=Lax", f"Max-Age={30 * 86400}"):
      self.assertIn(part, cookie)
    self.assertEqual(204, self.check(cookie.split(";")[0]))

  def test_一次解锁三个版本都能看(self):
    status, _, headers = self.unlock(PW, "/cv3")
    self.assertEqual(303, status)
    self.assertEqual("/cv3", headers["Location"])
    cookies = headers.get_all("Set-Cookie")
    self.assertEqual(["/cv", "/cv2", "/cv3"], [re.search(r"; Path=([^;]+);", c)[1] for c in cookies])  # 不能是 /，免得发给主站
    for c in cookies:
      self.assertTrue(c.endswith("; Secure; HttpOnly"))
      self.assertEqual(204, self.check(c.split(";")[0]))

  def test_改口令后旧Cookie失效(self):
    token = cv_gate.make_token(PW)
    self.assertEqual(204, self.check(f"pim_cv={token}"))
    self.set_password("888888")
    cv_gate._secrets_cache[:] = [None, ""]  # 模拟 10 秒后重新读取
    self.assertEqual(401, self.check(f"pim_cv={token}"))

  def test_口令缓存会过期(self):
    self.assertEqual(PW, cv_gate.password())
    self.set_password("888888")  # 同一瞬间写入等长口令，修改时间和大小可能都没变
    with mock.patch.object(cv_gate.time, "monotonic", return_value=time.monotonic() + cv_gate.SECRETS_TTL + 1):
      self.assertEqual("888888", cv_gate.password())

  def test_Cookie过期(self):
    old = cv_gate.make_token(PW, now=time.time() - 31 * 86400)
    self.assertFalse(cv_gate.check_token(old, PW))
    self.assertTrue(cv_gate.check_token(cv_gate.make_token(PW), PW))

  # ---------------------------------------------------------- 口令页与锁定
  def test_口令页(self):
    status, text, headers = self.call("GET", "/cv/img/x.webp")
    self.assertEqual(401, status)
    self.assertIn("text/html", headers["Content-Type"])
    self.assertIn('action="/cv/unlock"', text)
    self.assertIn('name="next" value="/cv/img/x.webp"', text)
    self.assertIn("frame-ancestors 'none'", headers["Content-Security-Policy"])
    self.assertIsNone(headers["Access-Control-Allow-Origin"])  # 作品集不加 CORS
    self.assertNotIn(PW, text)
    self.assertEqual(401, self.call("HEAD", "/cv")[0])
    for path in ("/cv2/img/x.webp", "/cv3/img/x.webp"):  # 第二、三版用同一个口令页
      status, text, _ = self.call("GET", path)
      self.assertEqual(401, status)
      self.assertIn('action="/cv/unlock"', text)
      self.assertIn(f'name="next" value="{path}"', text)

  def test_输错提示与锁定(self):
    status, text, _ = self.unlock("123456")
    self.assertEqual(401, status)
    self.assertIn("口令不正确", text)
    for _ in range(4):
      self.unlock("000000")
    status, text, _ = self.unlock(PW)  # 已锁定，输对也不行
    self.assertEqual(401, status)
    self.assertIn("错误次数过多", text)
    self.assertEqual(303, self.unlock(PW, ip="5.6.7.8")[0])  # 别的 IP 不受影响

  def test_跳回地址只能是作品集(self):
    for bad in ("https://evil.com/cv", "//evil.com", "/cv/../account", "/cvx", "/cv//evil.com", "/cv/unlock", "/",
                "/cv2x", "/cv22", "/cv23", "/cv3x", "/cv4", "/cv2//evil.com", "/cv2/../account", "/cv3//evil.com", "/cv3/../account"):
      self.assertEqual("/cv", cv_gate.safe_next(bad), bad)
    self.assertEqual("/cv/cv.css", cv_gate.safe_next("/cv/cv.css?v=1"))
    self.assertEqual("/cv2", cv_gate.safe_next("/cv2"))
    self.assertEqual("/cv3/img/a.webp", cv_gate.safe_next("/cv3/img/a.webp"))
    _, text, _ = self.call("GET", '/cv/"><script>alert(1)')
    self.assertNotIn("<script>alert", text)
    self.assertIn('name="next" value="/cv"', text)

  def test_其他路径和插件接口不受影响(self):
    status, _, headers = self.call("GET", plugin_api.PREFIX + "/health")
    self.assertEqual(200, status)
    self.assertEqual("*", headers["Access-Control-Allow-Origin"])
    for path in ("/cvx", "/cv2x", "/cv3x", "/cv4"):
      self.assertEqual(404, self.call("GET", path)[0], path)

  def test_口令写坏时不放行(self):
    self.secrets.write_text("[cv\npassword=", encoding="utf-8")
    self.assertEqual(500, self.check())


class CvTemplateTests(unittest.TestCase):
  def test_nginx模板(self):
    conf = (Path(__file__).parent / "deploy" / "nginx-pim-cv.conf").read_text(encoding="utf-8")
    self.assertEqual(2, conf.count("auth_request /_cv_auth;"))  # /cv 和 /cv/ 下的文件都要检查
    self.assertIn("internal;", conf)
    self.assertNotIn('"public', conf)
    self.assertTrue(re.search(r"location = /cv/unlock \{[^}]*proxy_pass http://127\.0\.0\.1:8502;", conf))


  def test_第二三版nginx模板(self):
    for v in ("cv2", "cv3"):
      conf = (Path(__file__).parent / "deploy" / f"nginx-pim-{v}.conf").read_text(encoding="utf-8")
      n = 2 if v == "cv2" else 0  # /cv2 和 /cv2/ 下的文件都要检查；/cv3 不用口令（用户要求，2026-12-24）
      self.assertEqual(n, conf.count("auth_request /_cv_auth;"))
      self.assertEqual(n, conf.count("error_page 401 = @cv_gate;"))
      self.assertNotIn('"public', conf)
      self.assertNotRegex(conf, r"location (= /_cv_auth|@cv_gate)")  # 这两个在 nginx-pim-cv.conf 里，重复定义 nginx 起不来
      self.assertEqual({f"/opt/pim/{v}/", f"/opt/pim/{v}/index.html"}, set(re.findall(r"alias (\S+);", conf)))


if __name__ == "__main__":
  unittest.main()

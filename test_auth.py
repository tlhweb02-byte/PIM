"""网站账号的离线测试：python -m unittest test_auth"""
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from modules import auth

CODE = "2027pim"


class AuthTests(unittest.TestCase):
  def setUp(self):
    self.tmp = tempfile.TemporaryDirectory()
    self.patches = [mock.patch.object(auth, "DB_PATH", Path(self.tmp.name) / "users.db"),
                    mock.patch.object(auth, "invite_code", return_value=CODE)]
    for p in self.patches:
      p.start()
    auth._fails.clear()

  def tearDown(self):
    for p in self.patches:
      p.stop()
    self.tmp.cleanup()

  def test_register_and_login(self):
    u = auth.register("设计师_01", "secret1", "secret1", " 2027pim ")
    self.assertEqual(u["username"], "设计师_01")
    self.assertEqual(auth.login("设计师_01", "secret1")["id"], u["id"])
    with self.assertRaisesRegex(ValueError, "用户名或密码错误"):
      auth.login("设计师_01", "wrong-pw")
    with self.assertRaisesRegex(ValueError, "用户名或密码错误"):
      auth.login("nobody", "secret1")

  def test_register_rules(self):
    with self.assertRaisesRegex(ValueError, "邀请码不正确"):
      auth.register("tom", "secret1", "secret1", "2026pim")
    with self.assertRaisesRegex(ValueError, "用户名为"):
      auth.register("t", "secret1", "secret1", CODE)
    with self.assertRaisesRegex(ValueError, "用户名为"):
      auth.register("tom@cat", "secret1", "secret1", CODE)
    with self.assertRaisesRegex(ValueError, "至少 6 位"):
      auth.register("tom", "123", "123", CODE)
    with self.assertRaisesRegex(ValueError, "不一致"):
      auth.register("tom", "secret1", "secret2", CODE)
    auth.register("Tom", "secret1", "secret1", CODE)
    with self.assertRaisesRegex(ValueError, "已被注册"):
      auth.register("tom", "secret1", "secret1", CODE)  # 用户名不区分大小写

  def test_username_with_spaces(self):
    u = auth.register("  MR \u3000 WANG ", "secret1", "secret1", CODE)
    self.assertEqual(u["username"], "MR WANG")
    for name in ("MR WANG", "mr  wang", " MR WANG "):
      self.assertEqual(auth.login(name, "secret1")["id"], u["id"])
    with self.assertRaisesRegex(ValueError, "已被注册"):
      auth.register("Mr  Wang", "secret1", "secret1", CODE)
    for bad in ("   ", "a", "a" * 21, "MR WANG" * 3, "a@b.c", "a\nb;"):
      with self.assertRaisesRegex(ValueError, "用户名为"):
        auth.register(bad, "secret1", "secret1", CODE)

  def test_registration_closed_without_code(self):
    with mock.patch.object(auth, "invite_code", return_value=""):
      with self.assertRaisesRegex(ValueError, "暂未开放"):
        auth.register("tom", "secret1", "secret1", "")

  def test_password_is_hashed(self):
    auth.register("tom", "secret1", "secret1", CODE)
    stored = auth.DB_PATH.read_bytes()
    self.assertNotIn(b"secret1", stored)

  def test_lockout_after_failures(self):
    auth.register("tom", "secret1", "secret1", CODE)
    for _ in range(auth.MAX_FAILS):
      with self.assertRaises(ValueError):
        auth.login("tom", "bad-pass")
    with self.assertRaisesRegex(ValueError, "次数过多"):
      auth.login("tom", "secret1")
    auth._fails["tom"][1] = time.time() - auth.LOCK_SECONDS - 1  # 锁定过期
    self.assertEqual(auth.login("tom", "secret1")["username"], "tom")

  def test_sessions(self):
    u = auth.register("tom", "secret1", "secret1", CODE)
    t1, t2 = auth.create_session(u["id"]), auth.create_session(u["id"])
    self.assertEqual(auth.user_from_token(t1)["username"], "tom")
    self.assertIsNone(auth.user_from_token("forged-token"))
    auth.delete_session(t1)
    self.assertIsNone(auth.user_from_token(t1))
    self.assertIsNotNone(auth.user_from_token(t2))

  def test_session_expiry(self):
    u = auth.register("tom", "secret1", "secret1", CODE)
    with mock.patch("time.time", return_value=time.time() - auth.SESSION_DAYS * 86400 - 10):
      old = auth.create_session(u["id"])
    self.assertIsNone(auth.user_from_token(old))

  def test_remember_30_days(self):
    """勾选免登录：29 天后仍有效，31 天后失效；不勾选：13 小时后失效"""
    u = auth.register("tom", "secret1", "secret1", CODE)
    now = time.time()
    long_t, short_t = auth.create_session(u["id"], True), auth.create_session(u["id"], False)
    with mock.patch("time.time", return_value=now + 29 * 86400):
      self.assertIsNotNone(auth.user_from_token(long_t))
    with mock.patch("time.time", return_value=now + 31 * 86400):
      self.assertIsNone(auth.user_from_token(long_t))
    with mock.patch("time.time", return_value=now + 11 * 3600):
      self.assertIsNotNone(auth.user_from_token(short_t))
    with mock.patch("time.time", return_value=now + 13 * 3600):
      self.assertIsNone(auth.user_from_token(short_t))

  def test_cookie_string(self):
    self.assertEqual(auth.cookie_string("abc", 30 * 86400), "pim_session=abc; path=/; max-age=2592000; SameSite=Lax")
    self.assertEqual(auth.cookie_string("abc", None), "pim_session=abc; path=/; SameSite=Lax")  # 关浏览器即失效
    self.assertIn("max-age=0;", auth.cookie_string("", 0))  # 退出登录删除

  def test_change_password_logs_out_other_devices(self):
    u = auth.register("tom", "secret1", "secret1", CODE)
    here, other = auth.create_session(u["id"]), auth.create_session(u["id"])
    with self.assertRaisesRegex(ValueError, "原密码不正确"):
      auth.change_password(u["id"], "nope-nope", "newpass1", "newpass1", here)
    auth.change_password(u["id"], "secret1", "newpass1", "newpass1", here)
    self.assertIsNotNone(auth.user_from_token(here))
    self.assertIsNone(auth.user_from_token(other))
    self.assertEqual(auth.login("tom", "newpass1")["username"], "tom")


if __name__ == "__main__":
  unittest.main()

"""访客免费体验测试（离线，不连宝尊）：python -m unittest test_trial"""
import io
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from PIL import Image
from streamlit.testing.v1 import AppTest

from modules import auth, mod_stats, trial
from modules.baozun_dam import app as dam_app
from modules.baozun_expand import app as exp_app

APP = str(Path(__file__).resolve().parent / "app.py")


def _png(size=(40, 40)):
  buf = io.BytesIO()
  Image.new("RGB", size, "red").save(buf, format="PNG")
  return buf.getvalue()


class Base(unittest.TestCase):
  def setUp(self):
    tmp = tempfile.TemporaryDirectory()
    self.addCleanup(tmp.cleanup)
    for p in (mock.patch.object(trial, "DB_PATH", Path(tmp.name) / "trials.db"),
              mock.patch.object(auth, "DB_PATH", Path(tmp.name) / "users.db"),
              mock.patch.object(mod_stats, "record_image_compression"),
              mock.patch.object(mod_stats, "record_excel_cleaning")):
      p.start()
      self.addCleanup(p.stop)


class StoreTests(Base):
  def test_once_per_feature(self):
    self.assertEqual(trial.check("dam", "v1", "1.1.1.1"), "")
    self.assertTrue(trial.take("dam", "v1", "1.1.1.1"))
    self.assertIn("已用完", trial.check("dam", "v1", "1.1.1.1"))
    self.assertIsNone(trial.take("dam", "v1", "2.2.2.2"))  # 换网络也不行
    self.assertTrue(trial.take("expand", "v1", "1.1.1.1"))  # 每项功能分开算

  def test_visitor_limit_never_expires(self):
    trial.take("dam", "v1", "ip", now=0)
    self.assertIsNone(trial.take("dam", "v1", "ip", now=400 * 86400))

  def test_ip_limit(self):
    for k in range(trial.IP_LIMIT):
      self.assertTrue(trial.take("excel", f"v{k}", "ip", now=100))
    self.assertIn("当前网络", trial.check("excel", "new", "ip", now=200))
    self.assertTrue(trial.take("excel", "new", "other", now=200))
    self.assertTrue(trial.take("excel", "new2", "ip", now=200 + trial.IP_DAYS * 86400))

  def test_daily_limit(self):
    for k in range(trial.DAILY_LIMIT["dam"]):
      self.assertTrue(trial.take("dam", f"v{k}", f"ip{k}", now=100))
    self.assertIn("今天", trial.check("dam", "new", "newip", now=200))
    self.assertTrue(trial.take("dam", "new", "newip", now=200 + 86400))

  def test_refund_returns_to_visitor_but_counts_ip(self):
    for _ in range(trial.IP_LIMIT):
      trial.refund(trial.take("dam", "v1", "ip"))
    self.assertIsNone(trial.take("dam", "v1", "ip"))

  def test_raw_ip_not_stored(self):
    trial.take("dam", "visitor-x", "9.8.7.6")
    raw = trial.DB_PATH.read_bytes()
    self.assertNotIn(b"9.8.7.6", raw)
    self.assertEqual(trial.DB_PATH.stat().st_mode & 0o777, 0o600)


class FileTests(unittest.TestCase):
  def test_limits(self):
    self.assertEqual(trial.check_files([("a.png", _png())]), "")
    self.assertIn("最多处理", trial.check_files([("a.png", _png())] * (trial.MAX_FILES + 1)))
    self.assertIn("像素", trial.check_files([("a.png", _png((8000, 7000)))]))
    self.assertIn("无法读取", trial.check_files([("a.png", b"bad")]))
    for name in ("b.zip", "b.xlsx"):
      buf = io.BytesIO()
      with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("x.txt", b"0" * (trial.MAX_BYTES + 1))
      self.assertIn("最多处理", trial.check_files([(name, buf.getvalue())]), name)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
      zf.writestr("big.png", _png((8000, 7000)))
    self.assertIn("像素", trial.check_files([("c.zip", buf.getvalue())]))


class FakeDam:
  def __init__(self, fail=False):
    self.fail, self.sent = fail, []

  def models(self):
    return [{"code": "m", "name": "模型"}], "m"

  def capabilities(self, model):
    return {"outputFormats": ["jpeg"], "maxSourceImages": 0}

  def skills(self):
    return []

  def create_conversation(self, *a):
    if self.fail:
      raise RuntimeError("内部地址 10.0.0.1")
    return 1

  def send(self, conv, payload):
    self.sent.append(payload)
    return 5

  def wait(self, *a, **kw):
    return [{"id": 1, "width": 40, "height": 40}]

  def image_bytes(self, *a, **kw):
    return _png()


def _dam_page():
  from modules.baozun_dam import app
  app.render_ui()


class DamPageTests(Base):
  def setUp(self):
    super().setUp()
    for p in (mock.patch.object(dam_app, "size_options",
                                return_value=[{"label": "1K", "size": "1024x1024", "level": "1K", "custom": False}]),
              mock.patch.object(dam_app, "build_payload", side_effect=lambda p, m, c, s, q, f, n: {
                  "model": m, "size": s["size"], "outputFormat": f, "n": n, "sourceReferences": []}),
              mock.patch.object(dam_app, "record_timing"),
              mock.patch.object(dam_app, "get_api", return_value=mock.Mock(pending={"x": 1}))):
      p.start()
      self.addCleanup(p.stop)

  def _run(self, dam, at=None, user=None):
    with mock.patch.object(dam_app, "get_dam_api", return_value=dam):
      if at is None:
        at = AppTest.from_function(_dam_page)
        if user:
          at.session_state["auth_user"] = user
      at.run(timeout=20)
    self.assertEqual(len(at.exception), 0, at.exception)
    return at

  def _start(self, dam, at):
    at.text_area[0].input("白底商品主图")
    at = self._run(dam, at)
    next(b for b in at.button if b.label == "生成 1 张").click()
    return self._run(dam, at)

  def test_guest_one_image_then_blocked(self):
    dam = FakeDam()
    at = self._run(dam)
    self.assertIn("免费体验 1 次", at.info[0].value)
    self.assertFalse(at.expander)  # 看不到最近生成
    self.assertFalse([t for t in at.text_input if t.label == "邮箱验证码"])
    at = self._start(dam, at)
    self.assertEqual([p["n"] for p in dam.sent], [1])
    at = self._run(dam, at)
    self.assertIn("已用完", at.info[0].value)
    self.assertTrue(next(b for b in at.button if b.label == "生成 1 张").disabled)
    self.assertTrue(at.get("download_button"))  # 结果还在
    next(b for b in at.button if b.key == "trial-login-dam").click()
    at = self._run(dam, at)
    self.assertIn("邀请码", [t.label for t in at.text_input])  # 弹窗里可注册

  def test_guest_failure_refunds_and_hides_error(self):
    dam = FakeDam(fail=True)
    at = self._start(dam, self._run(dam))
    self.assertIn("未扣除", at.status[0].label)
    self.assertNotIn("10.0.0.1", str(at.main))
    at = self._run(dam, at)
    self.assertIn("免费体验 1 次", at.info[0].value)

  def test_member_unlimited(self):
    dam = FakeDam()
    at = self._run(dam, user={"username": "u", "id": 1})
    self.assertFalse(at.info)
    self.assertTrue(at.expander)
    self._start(dam, at)
    at = self._start(dam, at)
    self.assertEqual(len(dam.sent), 2)


def _upload_page():
  import streamlit as st
  from modules import mod_05_compress, mod_07_excel
  from modules.baozun_expand import app as exp
  {"compress": mod_05_compress, "excel": mod_07_excel, "expand": exp}[st.session_state["which"]].render_ui()


class UploadPageTests(Base):
  def _at(self, which):
    at = AppTest.from_function(_upload_page)
    at.session_state["which"] = which
    return at

  def _upload(self, files, at):
    fs = []
    for name, data in files:
      f = io.BytesIO(data)
      f.name, f.file_id = name, f"id-{name}"
      fs.append(f)
    multi = at.session_state["which"] == "compress"
    with mock.patch("streamlit.file_uploader", return_value=(fs if multi else (fs[0] if fs else None))):
      at.run(timeout=20)
    self.assertEqual(len(at.exception), 0, at.exception)
    return at

  def test_compress_once_and_result_kept(self):
    files = [("a.png", _png())]
    at = self._upload(files, self._at("compress"))
    next(b for b in at.button if b.label == "压缩").click()
    at = self._upload(files, at)
    self.assertTrue(at.get("download_button"))
    at = self._upload(files, at)
    self.assertTrue(next(b for b in at.button if b.label == "压缩").disabled)
    self.assertTrue(at.get("download_button"))

  def test_excel_counts_once_per_file(self):
    import pandas as pd
    buf = io.BytesIO()
    pd.DataFrame([["模块", "名称", "卖点"], ["A", "男子短袖T恤", "透气"]]).to_excel(buf, header=False, index=False)
    at = self._at("excel")
    for _ in range(2):  # 同一文件重跑不重复计次
      at = self._upload([("a.xlsx", buf.getvalue())], at)
      self.assertTrue(at.get("download_button"))
    at = self._upload([("b.xlsx", buf.getvalue())], at)
    self.assertFalse(at.get("download_button"))
    self.assertIn("已用完", at.info[0].value)

  def test_excel_failure_refunds(self):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
      zf.writestr("x", b"not excel")
    at = self._upload([("a.xlsx", buf.getvalue())], self._at("excel"))
    self.assertIn("转换失败", at.error[0].value)
    self.assertIn("免费体验 1 次", at.info[0].value)

  def test_expand_once(self):
    api = mock.Mock(pending={"x": 1})
    api.upload_image.return_value, api.submit_image_expand.return_value = "A", "R"
    api.get_image_expand_result.return_value = ["https://example.com/a.png"]
    files = [("a.png", _png())]
    with mock.patch.object(exp_app, "get_api", return_value=api):
      at = self._upload(files, self._at("expand"))
      next(b for b in at.button if b.label == "生成").click()
      at = self._upload(files, at)
      self.assertEqual(api.submit_image_expand.call_args.kwargs["generated_num"], 1)
      at = self._upload(files, at)
    self.assertTrue(next(b for b in at.button if b.label == "生成").disabled)
    self.assertFalse(at.text_input)  # 没有宝尊验证码框
    self.assertEqual(api.submit_image_expand.call_count, 1)

  def test_expand_failure_refunds(self):
    api = mock.Mock(pending=None)
    api.upload_image.side_effect = RuntimeError("内部地址")
    files = [("a.png", _png())]
    with mock.patch.object(exp_app, "get_api", return_value=api):
      at = self._upload(files, self._at("expand"))
      next(b for b in at.button if b.label == "生成").click()
      at = self._upload(files, at)
      self.assertIn("未扣除", at.status[0].label)
      at = self._upload(files, at)
    self.assertIn("免费体验 1 次", at.info[0].value)


class SiteTests(Base):
  def test_guest_sees_home_not_login(self):
    script = (f"exec(compile(open({APP!r}, encoding='utf-8').read(), {APP!r}, 'exec'),"
              f" {{'__file__': {APP!r}, '__name__': '__main__'}})\n")
    with mock.patch.object(dam_app, "get_dam_api") as warm:
      at = AppTest.from_string(script).run(timeout=30)
    self.assertEqual(len(at.exception), 0)
    from modules import mod_home
    self.assertEqual(len(at.header), len(mod_home.SECTIONS))  # 首页每个工具章节一个标题（网站标题屏是 h1，不算）
    self.assertIn(mod_home.TRIAL[1], [e.proto.label for e in at.get("page_link")])  # 第一屏「免费试用生图」
    self.assertFalse(at.text_input)
    warm.assert_not_called()  # 访客打开首页不预热宝尊


if __name__ == "__main__":
  unittest.main()

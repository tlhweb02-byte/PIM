"""生图记录：图片存档、站长页面、权限、补录匹配（离线）：python -m unittest test_gen_log"""
import datetime
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image
from streamlit.testing.v1 import AppTest

from modules import gallery, mod_gen_log, usage
from tools import backfill_gallery

APP = str(Path(__file__).resolve().parent / "app.py")


def png(size=(1600, 800), mode="RGB"):
  buf = io.BytesIO()
  Image.new(mode, size).save(buf, format="PNG")
  return buf.getvalue()


class Base(unittest.TestCase):
  def setUp(self):
    tmp = tempfile.TemporaryDirectory()
    self.addCleanup(tmp.cleanup)
    p = mock.patch.object(usage, "DB_PATH", Path(tmp.name) / "stats.db")
    p.start()
    self.addCleanup(p.stop)


class GalleryTests(Base):
  def test_save_and_load(self):
    ts = datetime.datetime(2026, 12, 3, 17, 30, tzinfo=datetime.timezone.utc).timestamp()  # 北京 12-04
    imgs = [{"id": 7, "bytes": png(), "size": "1600×800"}, {"id": 8, "bytes": png((50, 50), "RGBA")}]
    self.assertEqual(gallery.save(imgs, "一只猫", "GPT", "小明", ts), 2)
    self.assertEqual(gallery.save(imgs, "一只猫", "GPT", "小明", ts), 0)  # 不重复存
    rows = gallery.load("2026-12-04", "2026-12-04")
    self.assertEqual([(r["image_id"], r["user"], r["prompt"]) for r in rows], [(7, "小明", "一只猫"), (8, "小明", "一只猫")])
    path = gallery.image_path(rows[0])
    self.assertEqual(Image.open(path).size, (1024, 512))
    self.assertEqual(Image.open(gallery.image_path(rows[1])).size, (50, 50))
    self.assertEqual(path.stat().st_mode & 0o777, 0o600)
    self.assertEqual(gallery.folder().stat().st_mode & 0o777, 0o700)
    self.assertEqual(gallery.load("2026-12-05"), [])

  def test_errors_never_raise(self):
    self.assertEqual(gallery.save([{"id": 1, "bytes": b"bad"}, {"id": 2, "bytes": png()}], user="a"), 1)
    with mock.patch.object(gallery, "_connect", side_effect=OSError("disk full")):
      self.assertEqual(gallery.save([{"id": 3, "bytes": png()}], user="a"), 0)

  def test_generated_images_are_archived(self):
    """素材生成页出图成功后存档，编号、描述、使用者都对"""
    from modules.baozun_dam import app as dam
    api = mock.Mock()
    api.wait.return_value = [{"id": 11, "width": 1600, "height": 800}]
    api.image_bytes.return_value = png()
    job = {"message": 5, "submitted_at": 0, "prompt": "苹果", "model_name": "GPT", "refs": [], "target": None,
           "payload": {"model": "m", "outputFormat": "png", "size": "1600x800"}}
    with mock.patch.object(dam, "get_dam_api", return_value=api), mock.patch.object(dam, "record_timing"), \
         mock.patch.object(dam, "st"), mock.patch("modules.auth.current_user", return_value={"username": "阿龙"}):
      dam._archive(job, dam._run_job(job, mock.Mock()))
    self.assertEqual([(r["image_id"], r["user"], r["prompt"], r["model"], r["size"]) for r in gallery.load()],
                     [(11, "阿龙", "苹果", "GPT", "1600×800")])


class SummaryTests(unittest.TestCase):
  EVENTS = [{"tool": "dam", "ok": ok, "images": n, "user": u, "day": d, "ts": ts} for ok, n, u, d, ts in (
      (1, 3, "a", "2026-12-01", 1), (1, 1, "a", "2026-12-02", 2), (0, 0, "b", "2026-12-02", 3),
      (1, 1, usage.GUEST, "2026-12-02", 4), (1, 2, usage.HISTORY, "2026-12-02", 5))]

  def test_people(self):
    self.assertEqual(mod_gen_log.named_users(self.EVENTS), {"a", "b"})
    self.assertEqual([(r["使用者"], r["出图张数"]) for r in mod_gen_log.by_user(self.EVENTS)][0], ("a", 4))

  def test_buckets(self):
    s, e = datetime.date(2026, 12, 1), datetime.date(2026, 12, 3)
    got = mod_gen_log.by_bucket(self.EVENTS, s, e, "按日").values.tolist()
    self.assertEqual(got, [["2026-12-01", 3, 1], ["2026-12-02", 4, 2], ["2026-12-03", 0, 0]])
    self.assertEqual(mod_gen_log.by_bucket(self.EVENTS, s, e, "按月").values.tolist(), [["2026-12", 7, 2]])


def _page():
  from modules import mod_gen_log
  mod_gen_log.render_ui()


class PageTests(Base):
  def _run(self, name):
    user = {"username": name} if name else None
    with mock.patch("modules.auth.current_user", return_value=user), mock.patch.object(mod_gen_log, "registered", return_value=9):
      return AppTest.from_function(_page).run(timeout=30)

  def test_owner_sees_numbers_and_images(self):
    usage.record("dam", True, images=30, user="小明")
    usage.record("cutout", True, images=5, user="别的工具")
    gallery.save([{"id": i, "bytes": png((40, 40))} for i in range(30)], "<b>猫</b>", "GPT", "小明")
    at = self._run("longhui")
    self.assertEqual(len(at.exception), 0, at.exception)
    body = "\n".join(e.proto.body for e in at.get("html"))
    self.assertIn("累计 1 人用过 / 共注册 9 人", body)
    self.assertIn("&lt;b&gt;猫", body)
    self.assertNotIn("别的工具", body)
    self.assertEqual(sum(b.label == "查看详情" for b in at.button), mod_gen_log.PAGE)
    with mock.patch("modules.auth.current_user", return_value={"username": "longhui"}):
      at.button(key="genlog_more").click().run(timeout=30)
      self.assertEqual(sum(b.label == "查看详情" for b in at.button), 30)
      for choice in mod_gen_log.RANGES:
        at.segmented_control(key="genlog_range").set_value(choice).run(timeout=30)
        self.assertEqual(len(at.exception), 0, choice)
      at.button(key="genlog_3").click().run(timeout=30)
      self.assertEqual(len(at.exception), 0, at.exception)

  def test_empty(self):
    at = self._run("longhui")
    self.assertEqual(len(at.exception), 0, at.exception)
    self.assertIn("没有人用过", at.info[0].value)

  def test_others_see_nothing(self):
    usage.record("dam", True, images=1, user="小明")
    for name in ("MR WANG", "Longhui", "longhui2", None):
      at = self._run(name)
      self.assertEqual([e.value for e in at.error], ["没有权限查看"], name)
      self.assertEqual(len(at.get("html")) + len(at.title), 0, name)


class NavTests(unittest.TestCase):
  """导航：只有 longhui 有入口"""

  def _pages(self, name):
    user = {"username": name} if name else None
    script = (
        "from unittest import mock\nimport streamlit as st\nfrom modules import auth, mod_gen_log\n"
        "from modules.baozun_dam import app as dam\n"
        "def nav(pages, **kw):\n"
        "    st.session_state['p'] = [(p.title, p._page is mod_gen_log.render_ui, p._visibility)\n"
        "                             for ps in pages.values() for p in ps if p.url_path == 'gen-log']\n"
        "    return mock.Mock()\n"
        f"with mock.patch.object(auth, 'current_user', return_value={user!r}), \\\n"
        "     mock.patch.object(dam, 'get_dam_api'), mock.patch.object(st, 'navigation', nav):\n"
        f"    exec(compile(open({APP!r}, encoding='utf-8').read(), {APP!r}, 'exec'),"
        f" {{'__file__': {APP!r}, '__name__': '__main__'}})\n")
    at = AppTest.from_string(script).run(timeout=30)
    self.assertEqual(len(at.exception), 0, at.exception)
    return at.session_state["p"]

  def test_entry(self):
    self.assertEqual(self._pages("longhui"), [("生图记录", True, "visible")])
    for name in ("MR WANG", "Longhui", "longhui2"):
      self.assertEqual(self._pages(name), [], name)
    self.assertEqual(self._pages(None), [("生图记录", False, "hidden")])  # 未登录只看到登录页


class MatchTests(unittest.TestCase):
  def test_match(self):
    t = backfill_gallery.conv_ts("2026-12-11T18:00:00")
    ev = lambda ts, n=1, model="GPT", ok=1: {"tool": "dam", "ok": ok, "images": n, "seconds": 30, "model": model, "ts": ts}
    conv = lambda i, at, m="gpt": {"id": i, "updatedAt": at, "modelCode": m}
    events = [ev(t + 30), ev(t + 100, 2), ev(t + 30, model="别的"), ev(t + 30, ok=0), ev(t + 9999)]
    convs = [conv(1, "2026-12-11T18:00:01"), conv(2, "2026-12-11T18:01:00"), conv(3, "2026-12-11T18:01:09")]
    images = {1: [{"id": 10}], 2: [{"id": 20}, {"id": 21}], 3: []}
    got = backfill_gallery.match(events, convs, {"gpt": "GPT"}, lambda c: images[c["id"]])
    self.assertEqual([(events.index(e), c["id"]) for e, c, _ in got], [(0, 1), (1, 2)])


if __name__ == "__main__":
  unittest.main()

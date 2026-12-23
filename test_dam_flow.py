"""素材生成页：技能、接着改、任务找回、历史按用户分开（离线，假平台接口）：python -m unittest test_dam_flow"""
import io
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

import requests
from PIL import Image
from streamlit.testing.v1 import AppTest

from modules import auth, gallery, trial, usage
from modules.baozun_dam import app as dam_app
from modules.baozun_dam import dam_api as da
from modules.baozun_dam import jobs

CAPS = {"provider": "openai", "defaultSize": "1024x1024", "sizes": ["1024x1024"], "kLevels": [],
        "outputFormats": ["jpeg"], "maxSourceImages": 4}
SKILLS = [{"code": "skill_1", "name": "白底主图", "selectable": True}, {"code": "skill_2", "name": "商品锁定skill", "required": True},
          {"code": "skill_3", "name": "大促海报Skill", "selectable": True}, {"code": "main", "name": "白底主图", "selectable": True},
          {"code": "skill_4", "name": "停用", "selectable": False}]


def png(color="red"):
  buf = io.BytesIO()
  Image.new("RGB", (60, 40), color).save(buf, format="PNG")
  return buf.getvalue()


class FakeDam:
  def __init__(self):
    self.sent, self.uploaded, self.outcome = [], [], None

  def models(self):
    return [{"code": "m", "name": "模型"}], "m"

  def capabilities(self, model):
    return CAPS

  def skills(self):
    return da.skill_options(SKILLS, {"main": "纯白底"})

  def create_conversation(self, *a):
    return 1

  def upload_references(self, conv, refs):
    self.uploaded.append(refs)
    return [f"k{i}" for i in range(len(refs))]

  def send(self, conv, payload):
    self.sent.append(dict(payload))
    return 100 + len(self.sent)

  def wait(self, message, **kw):
    if self.outcome:
      raise self.outcome
    return [{"id": message * 10, "width": 60, "height": 40}]

  def image_bytes(self, *a, **kw):
    return png()


def page():
  from modules.baozun_dam import app
  app.render_ui()


class SkillTests(unittest.TestCase):
  def test_options(self):
    opts = da.skill_options(SKILLS, {"main": "**纯白** 底\n居中"})
    self.assertEqual([(o["code"], o["name"], o["desc"]) for o in opts], [("main", "白底主图", "纯白 底 居中"), ("skill_3", "大促海报", "")])

  def test_reference_conflict(self):
    need = [{"name": "换鞋", "refs": True}]
    self.assertIn("需要先上传", da.skill_error(need, False))
    self.assertEqual(da.skill_error(need, True), "")
    self.assertIn("不能", da.skill_error([{"name": "x", "refs": False}], True))
    self.assertEqual(da.skill_error([{"name": "x", "refs": None}], False), "")


class PageBase(unittest.TestCase):
  def setUp(self):
    tmp = tempfile.TemporaryDirectory()
    self.addCleanup(tmp.cleanup)
    d = Path(tmp.name)
    self.dam = FakeDam()
    for p in (mock.patch.object(usage, "DB_PATH", d / "stats.db"), mock.patch.object(trial, "DB_PATH", d / "trials.db"),
              mock.patch.object(auth, "DB_PATH", d / "users.db"), mock.patch.object(dam_app, "TIMINGS_FILE", d / "t.json"),
              mock.patch.object(dam_app, "get_dam_api", return_value=self.dam),
              mock.patch.object(dam_app, "get_api", return_value=mock.Mock(pending=None))):
      p.start()
      self.addCleanup(p.stop)

  def open(self, user="小明"):
    at = AppTest.from_function(page)
    if user:
      at.session_state["auth_user"] = {"username": user, "id": 1}
    return self.run_(at)

  def run_(self, at):
    at.run(timeout=20)
    self.assertEqual(len(at.exception), 0, at.exception)
    return at

  def click(self, at, label):
    next(b for b in at.button if b.label == label).click()
    return self.run_(at)

  def generate(self, at):
    at.text_area[0].input("一只猫")
    return self.click(self.run_(at), "生成 1 张")

  def labels(self, at):
    return [b.label for b in at.button]

  def images(self, at):
    return at.session_state["dam_results"]["images"]


class FlowTests(PageBase):
  def test_skills_are_sent(self):
    at = self.open()
    at.multiselect(key="dam_skills").select("main")
    self.generate(at)
    self.assertEqual(self.dam.sent[0]["skillCodes"], ["main"])

  def test_guest_sees_no_skills_history_or_edit(self):
    at = self.generate(self.open(None))
    self.assertEqual(self.dam.sent[0]["skillCodes"], [])
    self.assertFalse(at.multiselect)
    self.assertFalse(at.expander)
    self.assertFalse({"再来一张", "当参考图", "继续查询"} & set(self.labels(at)))

  def test_again_keeps_old_image_and_sends_one(self):
    at = self.click(self.generate(self.open()), "再来一张")
    self.assertEqual([p["n"] for p in self.dam.sent], [1, 1])
    self.assertEqual([i["id"] for i in self.images(at)], [1020, 1010])
    self.assertFalse(next(b for b in at.button if b.label == "生成 1 张").disabled)
    self.assertEqual(len(usage.load()), 2)
    self.run_(at)
    self.assertEqual(len(self.dam.sent), 2)  # 重画页面不会再提交

  def test_double_click_again_only_once(self):
    state = {"dam_results": {"images": [], "again": {"payload": {"n": 1}}}}
    with mock.patch.object(dam_app.st, "session_state", state):
      dam_app._start_again()
      first = state["dam_job"]
      dam_app._start_again()
    self.assertIs(state["dam_job"], first)

  def test_result_as_reference(self):
    at = self.click(self.generate(self.open()), "当参考图")
    self.click(at, "生成 1 张")
    self.assertEqual(len(self.dam.uploaded[0]), 1)
    self.assertEqual(len(self.dam.sent[1]["sourceReferences"]), 1)

  def test_timeout_keeps_job_and_new_session_can_resume(self):
    self.dam.outcome = TimeoutError("等了 18 分钟")
    at = self.generate(self.open())
    self.assertIn("任务没有丢", at.status[0].label)
    self.assertIn("继续查询", self.labels(at))
    self.assertEqual(usage.load(), [])  # 还没结论，不记失败
    self.assertNotIn("继续查询", self.labels(self.open("别人")))
    self.dam.outcome = None
    at = self.click(self.open(), "继续查询")  # 刷新后的新会话
    self.assertEqual(len(self.dam.sent), 1)  # 没有重复提交
    self.assertEqual(self.images(at)[0]["id"], 1010)
    self.assertNotIn("继续查询", self.labels(at))
    rows = usage.load()
    self.assertEqual([(r["ok"], r["images"], r["seconds"]) for r in rows], [(1, 1, None)])
    self.assertEqual(len(gallery.load()), 1)

  def test_download_failure_is_recoverable(self):
    with mock.patch.object(self.dam, "image_bytes", side_effect=ValueError("下载失败"), create=True):
      at = self.generate(self.open())
    self.assertIn("继续查询", self.labels(at))
    self.click(at, "继续查询")
    self.assertEqual(len(self.dam.sent), 1)

  def test_real_failure_is_final(self):
    self.dam.outcome = da.JobFailed("内容违规")
    at = self.generate(self.open())
    self.assertIn("内容违规", at.status[0].label)
    self.assertNotIn("继续查询", self.labels(at))
    self.assertEqual([r["ok"] for r in usage.load()], [0])

  def test_drop(self):
    self.dam.outcome = requests.ConnectionError("断网")
    at = self.click(self.generate(self.open()), "不要了")
    self.assertNotIn("继续查询", self.labels(at))
    self.assertEqual([r["ok"] for r in usage.load()], [0])

  def test_two_tabs_count_once(self):
    job = {"message": 5, "user": "小明", "submitted_at": time.time(), "payload": {}, "refs": [1, 2]}
    jobs.add(job)
    self.assertEqual(jobs.pending("小明")[0]["inputs"], 2)
    self.assertTrue(jobs.finish(job, jobs.DONE))
    self.assertFalse(jobs.finish(job, jobs.DONE))
    self.assertEqual(jobs.pending("小明"), [])

  def test_resumed_job_with_references_cannot_repeat(self):
    self.assertIsNone(dam_app._again({"resumed": True, "inputs": 1, "payload": {}}))
    self.assertIsNotNone(dam_app._again({"resumed": True, "inputs": 0, "payload": {}}))

  def test_history_only_own(self):
    gallery.save([{"id": 1, "bytes": png()}], "我的猫", "GPT", "小明", time.time())
    gallery.save([{"id": 2, "bytes": png()}], "别人的狗", "GPT", "小红", time.time())
    gallery.save([{"id": 3, "bytes": png()}], "访客的鸟", "GPT", usage.GUEST, time.time())
    texts = [t.value for t in self.open().text]
    self.assertIn("我的猫", texts)
    self.assertNotIn("别人的狗", texts)
    self.assertEqual(dam_app.my_images(usage.GUEST), [])


def cutout_page():
  from modules.baozun_dam import tools
  tools.render_cutout()


def expand_page():
  from modules.baozun_expand import app
  app.render_ui()


class CarryTests(PageBase):
  def test_tools_receive_image(self):
    from modules.carry import Carried
    from modules.baozun_expand import app as exp
    for fn, key, start in ((cutout_page, "cut_files", "抠图（1 张）"), (expand_page, "exp_file", "生成")):
      with self.subTest(key=key), mock.patch.object(exp, "get_api", return_value=mock.Mock(pending=None)), \
           mock.patch("modules.baozun_dam.tools.get_dam_api", return_value=self.dam), \
           mock.patch("modules.baozun_dam.tools._login_box"):
        at = AppTest.from_function(fn)
        at.session_state["auth_user"] = {"username": "小明", "id": 1}
        at.session_state[f"carry_{key}"] = Carried("dam_1.png", png())
        self.run_(at)
        self.assertFalse(next(b for b in at.button if b.label == start).disabled)
        self.click(at, "移除")
        self.assertNotIn("移除", self.labels(at))


if __name__ == "__main__":
  unittest.main()

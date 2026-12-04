"""数据统计：浣客生图使用记录与统计页（离线，不连 Google、不连宝尊）：python -m unittest test_usage"""
import datetime
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from streamlit.testing.v1 import AppTest

from modules import mod_stats, usage
from tools import backfill_usage

D = datetime.date


class Base(unittest.TestCase):
  def setUp(self):
    tmp = tempfile.TemporaryDirectory()
    self.addCleanup(tmp.cleanup)
    p = mock.patch.object(usage, "DB_PATH", Path(tmp.name) / "stats.db")
    p.start()
    self.addCleanup(p.stop)


class StoreTests(Base):
  def test_record_and_load_by_beijing_day(self):
    ts = datetime.datetime(2026, 12, 3, 17, 30, tzinfo=datetime.timezone.utc).timestamp()  # 北京时间 12-04 01:30
    usage.record("dam", True, images=3, inputs=1, seconds=42.26, model="GPT", user="小明", ts=ts)
    usage.record("expand", False, user="访客", ts=ts + 1)
    rows = usage.load("2026-12-04", "2026-12-04")
    self.assertEqual([(r["tool"], r["ok"], r["images"], r["day"]) for r in rows],
                     [("dam", 1, 3, "2026-12-04"), ("expand", 0, 0, "2026-12-04")])
    self.assertEqual(rows[0]["seconds"], 42.3)
    self.assertEqual(usage.load("2026-12-03", "2026-12-03"), [])
    self.assertEqual(usage.first_day(), "2026-12-04")
    self.assertTrue(usage.exists("dam", ts))
    self.assertFalse(usage.exists("cutout", ts))
    self.assertEqual(usage.DB_PATH.stat().st_mode & 0o777, 0o600)

  def test_errors_never_raise(self):
    usage.record("unknown", True)  # 未知工具只打印
    with mock.patch.object(usage, "_connect", side_effect=OSError("disk full")):
      usage.record("dam", True)
    self.assertEqual(usage.load(), [])

  def test_no_db_returns_empty(self):
    self.assertEqual(usage.load(), [])
    self.assertIsNone(usage.first_day())

  def test_tests_do_not_touch_live_db(self):
    # AppTest 已导入时，没换路径就不写线上库
    with mock.patch.object(usage, "DB_PATH", usage.DEFAULT_DB), \
         mock.patch.object(usage, "_connect", side_effect=AssertionError("不该写")):
      usage.record("dam", True)

  def test_username_from_login(self):
    with mock.patch("modules.auth.current_user", return_value={"username": "阿龙"}):
      usage.record("cutout", True, images=1)
    with mock.patch("modules.auth.current_user", return_value=None):
      usage.record("cutout", True, images=1)
    self.assertEqual([r["user"] for r in usage.load()], ["阿龙", usage.GUEST])


class SummaryTests(unittest.TestCase):
  EVENTS = [
      {"tool": "dam", "ok": 1, "images": 3, "seconds": 30, "model": "GPT", "user": "a", "day": "2026-12-01"},
      {"tool": "dam", "ok": 1, "images": 1, "seconds": 50, "model": "GPT", "user": "b", "day": "2026-12-02"},
      {"tool": "dam", "ok": 0, "images": 0, "seconds": None, "model": "Gemini", "user": "a", "day": "2026-12-02"},
      {"tool": "layers", "ok": 1, "images": 6, "seconds": None, "model": "", "user": "a", "day": "2026-12-03"},
  ]

  def test_period(self):
    today = D(2026, 12, 4)
    self.assertEqual(mod_stats.period("今天", today), (today, today))
    self.assertEqual(mod_stats.period("近 7 天", today), (D(2026, 11, 28), today))
    self.assertEqual(mod_stats.period("本月", today), (D(2026, 12, 1), today))
    self.assertEqual(mod_stats.period("今年", today), (D(2026, 1, 1), today))
    self.assertEqual(mod_stats.period("全部", today, D(2025, 3, 1)), (D(2025, 3, 1), today))
    self.assertEqual(mod_stats.period("全部", today, None), (today, today))
    self.assertEqual(mod_stats.period("自定义", today, custom=(D(2026, 12, 3), D(2026, 11, 1))), (D(2026, 11, 1), D(2026, 12, 3)))
    self.assertEqual(mod_stats.period("自定义", today, custom=(D(2026, 11, 5),)), (D(2026, 11, 5), D(2026, 11, 5)))
    self.assertEqual(mod_stats.previous(D(2026, 12, 1), D(2026, 12, 7)), (D(2026, 11, 24), D(2026, 11, 30)))

  def test_summarize_tools(self):
    rows = {r["工具"]: r for r in mod_stats.summarize_tools(self.EVENTS)}
    self.assertEqual(list(rows), list(usage.TOOLS.values()))
    dam = rows["素材生成"]
    self.assertEqual((dam["任务"], dam["成功"], dam["失败"], dam["出图张数"], dam["平均耗时（秒）"]), (3, 2, 1, 4, 40))
    self.assertAlmostEqual(dam["成功率"], 2 / 3)
    self.assertIsNone(rows["图层拆分"]["平均耗时（秒）"])
    self.assertIsNone(rows["高清放大"]["成功率"])

  def test_group_events(self):
    users = mod_stats.group_events(self.EVENTS, lambda e: e["user"], "使用者")
    self.assertEqual(users[0], {"使用者": "a", "任务": 3, "成功": 2, "出图张数": 9})

  def test_daily_rows(self):
    sheet = {"2026-12-02": {"compressed_images": 5, "saved_bytes": 100, "excel_cleaned": 1}, "bad": {}, "2026-10-01": {}}
    rows = {r["日期"]: r for r in mod_stats.daily_rows(self.EVENTS, sheet, D(2026, 12, 1), D(2026, 12, 3))}
    self.assertEqual(list(rows), ["2026-12-01", "2026-12-02", "2026-12-03"])
    self.assertEqual((rows["2026-12-02"]["素材生成"], rows["2026-12-02"]["压缩图片"]), (1, 5))
    self.assertEqual(rows["2026-12-03"]["图层拆分"], 6)


class BackfillTests(unittest.TestCase):
  LOG = """\
1764055293.000001 host streamlit[1]: [扩图] 2240x2240 1.1MB 上传 34 秒 · 提交 2 秒 · 生成 23 秒
1764240000.5 host streamlit[1]: [素材生成] gpt-image-2.5-sunburst 1024x1024 1 张 296 秒
1764240100.5 host streamlit[1]: [素材生成] gpt-image-2 1024x1024 质量 low 3 张 参考图 1 张 出图 54 秒 下载 20 秒
1764240200.5 host streamlit[1]: [素材生成] 保活失败（连续 1 次）：Read timed out.
1764240300.5 host streamlit[1]: [素材生成] 后台刷新 options 失败：Read timed out.
1764240400.5 host streamlit[1]: [素材生成] 访客体验失败：上传参考图 a.jpg 超时，请重试
1764240500.5 host streamlit[1]: [扩图] DAM TUKELI 5800x8700 2 张 上传 7 秒 · 生成 17 秒
1764240600.5 host streamlit[1]: [图层拆分] 完成 上传 2 秒 · 生成 110 秒
1764240700.5 host streamlit[1]: [抠图] 失败：网络错误
1764240800.5 host systemd[1]: Started PIM Streamlit App.
"""

  def test_parse(self):
    recs = backfill_usage.parse(self.LOG.splitlines(), {"gpt-image-2": "GPT Image 2"})
    got = [(r["tool"], r["ok"], r.get("images", 0), r.get("inputs", 0), r.get("model", ""), r["user"]) for r in recs]
    self.assertEqual(got, [
        ("expand", True, 1, 1, "快速", usage.HISTORY),
        ("dam", True, 1, 0, "gpt-image-2.5-sunburst", usage.HISTORY),
        ("dam", True, 3, 1, "GPT Image 2", usage.HISTORY),
        ("dam", False, 0, 0, "", usage.GUEST),
        ("expand", True, 2, 1, "图可丽", usage.HISTORY),
        ("layers", True, 1, 1, "", usage.HISTORY),
        ("cutout", False, 0, 0, "", usage.HISTORY),
    ])
    self.assertEqual(recs[1]["seconds"], 296)
    self.assertEqual(recs[2]["seconds"], 54)


class FormatTests(unittest.TestCase):
  def test_grain_and_bucket(self):
    self.assertEqual(mod_stats.default_grain(30), "按日")
    self.assertEqual(mod_stats.default_grain(90), "按周")
    self.assertEqual(mod_stats.default_grain(365), "按月")
    self.assertEqual(mod_stats.bucket_key("2026-12-04", "按周"), "2026-11-30")  # 周一
    self.assertEqual(mod_stats.bucket_key("2026-12-04", "按月"), "2026-12")
    import pandas as pd
    df = pd.DataFrame([{"日期": "2026-12-01", "a": 1}, {"日期": "2026-12-03", "a": 2}, {"日期": "2026-12-08", "a": 4}])
    self.assertEqual(mod_stats.bucketed(df, "按周").to_dict("records"),
                     [{"日期": "2026-11-30", "a": 3}, {"日期": "2026-12-07", "a": 4}])

  def test_delta_not_color_only(self):
    self.assertIn("▲ +1,200", mod_stats.delta_html(1300, 100, True))
    self.assertIn("▼ −3", mod_stats.delta_html(2, 5, True))
    self.assertIn("持平", mod_stats.delta_html(2, 2, True))
    self.assertEqual(mod_stats.delta_html(2, 5, False), "")

  def test_kpi_escapes(self):
    self.assertIn("&lt;b&gt;", mod_stats.kpi_html("<b>", "1", "张"))

  def test_insight(self):
    tools = mod_stats.summarize_tools(SummaryTests.EVENTS)
    totals = {"excel_cleaned": 2, "compressed_images": 1200, "saved_bytes": 0}
    text = mod_stats.insight("近 7 天", 10, 4, tools, 4, 3, totals, True)
    self.assertEqual(text, "近 7 天浣客生图出图 10 张，比上期多 6 张，图层拆分最多（6 张，占 60%）；任务成功率 75%。"
                           "表格转化 2 个，图片压缩 1,200 张。")
    self.assertTrue(mod_stats.insight("今天", 0, 0, tools, 0, 0, totals, True).startswith("今天没有浣客生图任务。"))


def _page():
  from modules import mod_stats
  mod_stats.render_ui()


class PageTests(Base):
  def _run(self, sheet=None, err=None):
    with mock.patch.object(mod_stats, "_load_all_records", return_value=(sheet or {}, err)):
      return AppTest.from_function(_page).run(timeout=30)

  @staticmethod
  def _html(at):
    return "\n".join(e.proto.body for e in at.get("html"))

  def test_empty(self):
    at = self._run(err="未连通")
    self.assertEqual(len(at.exception), 0)
    self.assertEqual(at.title[0].value, "数据统计")
    body = self._html(at)
    self.assertIn("这段时间没有浣客生图任务", body)
    self.assertIn('href="/dam"', body)
    self.assertTrue(any("未连通" in w.value for w in at.warning))
    self.assertEqual(at.button(key="stats_retry").label, "重试")

  def test_with_data_and_ranges(self):
    today = usage.today().isoformat()
    usage.record("dam", True, images=2, seconds=30, model="GPT", user="小明")
    usage.record("expand", False, model="快速", user=usage.GUEST)
    at = self._run({today: {"compressed_images": 4, "saved_bytes": 2048, "excel_cleaned": 1}})
    self.assertEqual(len(at.exception), 0)
    body = self._html(at)
    self.assertIn("近 30 天浣客生图出图 2 张", body)
    for label in ("浣客生图出图", "生图任务", "图片压缩", "表格转化", "节约工时"):
      self.assertIn(f'stats-kpi-label">{label}<', body)
    self.assertIn("成功率 50%", body)
    self.assertEqual(len(at.get("vega_lite_chart")), 3)  # 生图 1 张 + 压缩、表格各 1 张
    self.assertEqual(at.selectbox(key="stats_grain_近 30 天").value, "按日")
    for choice in mod_stats.RANGES:
      with self.subTest(choice=choice):
        with mock.patch.object(mod_stats, "_load_all_records", return_value=({}, None)):
          at.segmented_control(key="stats_range").set_value(choice).run(timeout=30)
        self.assertEqual(len(at.exception), 0)
    with mock.patch.object(mod_stats, "_load_all_records", return_value=({}, None)):
      at.selectbox(key="stats_grain_自定义").set_value("按月").run(timeout=30)
    self.assertEqual(len(at.exception), 0)


class HookTests(Base):
  def test_tools_record_counts_outputs(self):
    from modules.baozun_dam import tools
    job = {"files": [("a.png", b""), ("b.png", b"")], "timing": {"生成": 12.0}, "model": "图可丽"}
    with mock.patch("modules.auth.current_user", return_value={"username": "阿龙"}):
      tools._record("cut", job, True, [{"url": "u"}, {"error": "x", "label": "b"}])
      tools._record("lay", {"files": [1]}, False)
    rows = usage.load()
    self.assertEqual([(r["tool"], r["ok"], r["images"], r["inputs"], r["model"], r["seconds"]) for r in rows],
                     [("cutout", 1, 1, 2, "图可丽", 12.0), ("layers", 0, 0, 1, "", None)])

  def test_expand_record_route_name(self):
    from modules.baozun_expand import app
    with mock.patch("modules.auth.current_user", return_value=None):
      app._record({"provider": "VOLCENGINE", "timing": {"生成": 9}}, True, ["u1", "u2"])
      app._record({"provider": None}, False)
    self.assertEqual([(r["model"], r["images"], r["user"]) for r in usage.load()],
                     [("火山云", 2, usage.GUEST), ("快速", 0, usage.GUEST)])


if __name__ == "__main__":
  unittest.main()

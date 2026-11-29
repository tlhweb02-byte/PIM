"""合租分摊测试（离线，用临时文件，不碰线上 data/）：python -m unittest test_vpn_split。"""
import json
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

from modules import vpn_split as vs

EXAMPLE = {"total": "458.64", "start": "2026-11-24", "end": "2027-11-24",
           "members": ["我", "成员2", "成员3", "成员4", "成员5", "成员6"],
           "joiners": [{"name": "新人（示例）", "date": "2027-03-01"}]}


class ComputeTests(unittest.TestCase):
    def test_example_matches_original_page(self):
        r = vs.compute(EXAMPLE)
        self.assertEqual((r["C"], r["D"], r["n0"]), (45864, 365, 6))
        self.assertEqual(r["init"], [7644] * 6)
        ev = r["events"][0]
        # 2026-11-24 → 2027-03-01 为第 97 天，剩余 268 天；45864×268÷365÷7 = 4810.78… → 4811 分
        self.assertEqual((ev["R"], ev["n"], ev["pay"]), (268, 6, 4811))
        self.assertEqual([t["amt"] for t in ev["transfers"]], [802, 802, 802, 802, 802, 801])
        self.assertEqual(sum(p["net"] for p in r["people"]), 45864)

    def test_net_close_to_exact(self):
        st = dict(EXAMPLE, joiners=[{"name": "A", "date": "2027-01-10"}, {"name": "B", "date": "2027-06-30"},
                                    {"name": "C", "date": "2027-06-30"}])
        r = vs.compute(st)
        self.assertEqual(sum(p["net"] for p in r["people"]), r["C"])
        self.assertEqual(sum(p["exact"] for p in r["people"]), Fraction(r["C"]))
        for p in r["people"]:
            self.assertLess(abs(p["net"] - p["exact"]), 4, p["name"])  # 每次取整最多差 1 分

    def test_same_day_joiners_keep_input_order(self):
        st = dict(EXAMPLE, joiners=[{"name": "后", "date": "2027-05-01"}, {"name": "先", "date": "2027-02-01"}])
        r = vs.compute(st)
        self.assertEqual([e["who"] for e in r["events"]], ["先", "后"])
        self.assertEqual(r["events"][1]["n"], 7)

    def test_errors(self):
        self.assertIn("总价", vs.compute(dict(EXAMPLE, total="0"))["err"])
        self.assertIn("总价", vs.compute(dict(EXAMPLE, total="abc"))["err"])
        self.assertIn("晚于", vs.compute(dict(EXAMPLE, end="2026-11-01"))["err"])
        self.assertIn("早于开始", vs.compute(dict(EXAMPLE, joiners=[{"name": "X", "date": "2026-01-01"}]))["err"])
        self.assertIn("无需付费", vs.compute(dict(EXAMPLE, joiners=[{"name": "X", "date": "2027-11-24"}]))["err"])

    def test_uneven_initial(self):
        r = vs.compute(dict(EXAMPLE, total="100", members=["a", "b", "c"]))
        self.assertEqual(r["init"], [3334, 3333, 3333])

    def test_notice_text(self):
        t = vs.notice_text(vs.compute(EXAMPLE)["events"][0])
        self.assertTrue(t.startswith("新人（示例） 于 2027-03-01 加入，剩余 268 天，应付 48.11 元。"))
        self.assertIn("  成员6 收 8.01 元", t)

    def test_yuan(self):
        self.assertEqual([vs.yuan(c) for c in (0, 5, 4811, -120)], ["0.00", "0.05", "48.11", "-1.20"])


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "data" / "vpn_split.json"

    def tearDown(self):
        self.tmp.cleanup()

    def test_default_when_missing(self):
        st = vs.load(self.path)
        self.assertEqual(st["members"][0], "我")
        self.assertEqual(st["rev"], 0)

    def test_save_roundtrip(self):
        saved = vs.save(dict(EXAMPLE, members=[" 甲 ", "", None, "乙"]), self.path, by="longhui")
        self.assertEqual(saved["rev"], 1)
        st = vs.load(self.path)
        self.assertEqual(st["members"], ["甲", "乙"])  # 去空格、去空行
        self.assertEqual(st["by"], "longhui")
        self.assertEqual(oct(self.path.stat().st_mode & 0o777), "0o600")
        self.assertEqual(vs.save(st, self.path)["rev"], 2)

    def test_bad_file(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_text("{oops", encoding="utf-8")
        self.assertEqual(vs.load(self.path)["total"], "458.64")

    def test_normalize_joiners(self):
        st = vs.normalize({"joiners": [{"name": "", "date": "2027-01-01T00:00:00"}, {"name": "无日期"}]})
        self.assertEqual(st["joiners"], [{"name": "新人", "date": "2027-01-01"}])
        self.assertEqual(st["members"], ["我"])  # 没有成员时至少保留一人


if __name__ == "__main__":
    unittest.main()

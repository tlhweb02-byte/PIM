"""注册用户同步的离线测试（不连 Google）：python -m unittest test_users_sheet"""
import datetime
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from modules import auth, users_sheet as us

T = datetime.datetime(2026, 11, 30, 17, 0, tzinfo=datetime.timezone.utc).timestamp()  # 北京时间 12-01 01:00
NOW = datetime.datetime(2026, 12, 1, 12, 0, tzinfo=us.TZ)


class UsersSheetTests(unittest.TestCase):
  def test_build_beijing_time_and_counts(self):
    out = us.build([(1, "甲", T - 86400), (3, "乙", T), (4, "丙", T + 60)], NOW)
    self.assertEqual(out[us.USERS_TAB][2], [3, "乙", "2026-12-01 01:00:00"])
    stats = out[us.STATS_TAB]
    self.assertEqual([r[1] for r in stats[:2]], [3, 2])
    self.assertEqual(stats[5:], [["2026-12-01", 2, 3], ["2026-11-30", 1, 1]])

  def test_only_safe_columns_and_change_detection(self):
    with tempfile.TemporaryDirectory() as d:
      db = Path(d) / "users.db"
      with mock.patch.object(auth, "DB_PATH", db), mock.patch.object(us, "DB_PATH", db), \
          mock.patch.object(auth, "invite_code", return_value="c"), mock.patch.object(us, "push") as push:
        us._wake.clear()
        auth.register("tom", "secret1", "secret1", "c")
        self.assertTrue(us._wake.is_set())  # 注册后立刻叫醒同步
        self.assertEqual([len(r) for r in us.read_users()], [3])
        last = us.sync_if_changed("id", None)
        us.sync_if_changed("id", last)
        self.assertEqual(push.call_count, 1)  # 没变化不写
        auth.login("tom", "secret1")
        us.sync_if_changed("id", last)
        self.assertEqual(push.call_count, 1)  # 登录不算变化
        auth.register("amy", "secret1", "secret1", "c")
        us.sync_if_changed("id", last)
        self.assertEqual(push.call_count, 2)

  def test_push_failure_is_retried(self):
    with mock.patch.object(us, "read_users", return_value=[(1, "a", T)]), \
        mock.patch.object(us, "push", side_effect=[OSError("断网"), None]) as push:
      with self.assertRaises(OSError):
        us.sync_if_changed("id", None)
      us.sync_if_changed("id", None)
      self.assertEqual(push.call_count, 2)

  def test_not_started_without_env(self):
    with mock.patch.dict(os.environ, {us.SHEET_ENV: ""}), mock.patch.object(us.threading, "Thread") as thread:
      us.start()
      thread.assert_not_called()

  def test_push_uses_raw_and_clears_tail(self):
    ws = mock.Mock(title=us.USERS_TAB, row_count=1000)
    ws2 = mock.Mock(title=us.STATS_TAB, row_count=1000)
    client = mock.Mock()
    client.open_by_key.return_value.worksheets.return_value = [ws, ws2]
    from modules import mod_stats
    with mock.patch.object(mod_stats.get_gspread_client, "__wrapped__", lambda: (client, None)):
      us.push("id", [(1, "a", T)], NOW)
    self.assertEqual(ws.update.call_args.kwargs["value_input_option"], "RAW")
    ws.batch_clear.assert_called_once_with(["A3:C1000"])
    client.open_by_key.return_value.add_worksheet.assert_not_called()


if __name__ == "__main__":
  unittest.main()

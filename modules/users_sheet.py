"""把注册用户同步到站长的 Google 表格（只单向写出，不从表格读回网站）。

- 环境变量 PIM_USERS_SHEET_ID 为表格 ID，写在 pim.service.d/users-sheet.conf；没有这个变量就不启动，
  所以跑测试、本地调试都不会写到真实表格；
- 有人注册后立即同步，另外每分钟核对一次，Google 连不上时稍后重试，不影响注册；
- 只写编号、用户名、注册时间和人数统计，不写密码哈希、登录令牌。
"""
import datetime
import logging
import os
import sqlite3
import threading
from collections import Counter
from contextlib import closing
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "users.db"
SHEET_ENV = "PIM_USERS_SHEET_ID"
USERS_TAB, STATS_TAB = "用户明细", "注册统计"
TZ = datetime.timezone(datetime.timedelta(hours=8))  # 服务器是 UTC，表格里统一写北京时间
CHECK_SECONDS, MAX_RETRY_SECONDS = 60, 600

log = logging.getLogger(__name__)
_wake = threading.Event()
_lock = threading.Lock()
_thread = None


def read_users(path=None):
  """[(编号, 用户名, 注册时间戳)]，只读打开，不碰密码字段"""
  with closing(sqlite3.connect(f"file:{path or DB_PATH}?mode=ro", uri=True, timeout=10)) as conn:
    return conn.execute("SELECT id, username, created_at FROM users ORDER BY created_at, id").fetchall()


def build(users, now):
  """返回两个工作表的内容（二维列表）"""
  times = [datetime.datetime.fromtimestamp(t, TZ) for _, _, t in users]
  detail = [["用户编号", "用户名", "注册时间（北京时间）"]]
  detail += [[uid, name, f"{t:%Y-%m-%d %H:%M:%S}"] for (uid, name, _), t in zip(users, times)]
  daily = Counter(f"{t:%Y-%m-%d}" for t in times)
  rows, total = [], 0
  for day in sorted(daily):
    total += daily[day]
    rows.append([day, daily[day], total])
  stats = [["注册用户总数", len(users), ""],
           ["今日新增", daily[f"{now:%Y-%m-%d}"], ""],
           ["最后更新（北京时间）", f"{now:%Y-%m-%d %H:%M:%S}", ""],
           ["", "", ""],
           ["日期", "新增用户", "累计用户"]]
  return {STATS_TAB: stats + rows[::-1], USERS_TAB: detail}


def push(sheet_id, users, now):
  from modules import mod_stats
  client, err = mod_stats.get_gspread_client.__wrapped__()  # 不用页面的缓存连接：它会把失败结果也缓存住
  if not client:
    raise RuntimeError(err)
  client.set_timeout(20)
  book = client.open_by_key(sheet_id)
  tabs = {ws.title: ws for ws in book.worksheets()}
  for title, values in build(users, now).items():
    ws = tabs.get(title)
    if ws is None:
      ws = book.add_worksheet(title, rows=1000, cols=3)
      header = 5 if title == STATS_TAB else 1
      ws.format(f"A{header}:C{header}", {"textFormat": {"bold": True}})
      if title == USERS_TAB:
        ws.freeze(rows=1)
      ws.columns_auto_resize(0, 3)
    if ws.row_count < len(values) + 1:
      ws.add_rows(len(values) + 500 - ws.row_count)
    # RAW：用户名不会被当成公式。先写后清尾，中途失败也不会留下空表
    ws.update(range_name="A1", values=values, value_input_option="RAW")
    ws.batch_clear([f"A{len(values) + 1}:C{ws.row_count}"])


def sync_if_changed(sheet_id, last):
  """数据有变化或跨天（今日新增要归零）才写表格；返回新的比对标记"""
  users, now = read_users(), datetime.datetime.now(TZ)
  mark = (tuple(users), now.date())
  if mark != last:
    push(sheet_id, users, now)
    log.warning("注册用户已同步到 Google 表格：%d 人", len(users))
  return mark


def _run(sheet_id):
  last, wait = None, CHECK_SECONDS
  while True:
    _wake.clear()
    try:
      last, wait = sync_if_changed(sheet_id, last), CHECK_SECONDS
    except Exception as e:
      log.warning("注册用户同步失败，%d 秒后重试：%s %s", wait, type(e).__name__, e)
      retry, wait = wait, min(wait * 2, MAX_RETRY_SECONDS)
      _wake.wait(retry)
      continue
    _wake.wait(wait)


def start():
  """启动后台同步（重复调用只启动一次）；没有配置表格 ID 时不启动"""
  global _thread
  sheet_id = os.environ.get(SHEET_ENV, "").strip()
  if not sheet_id:
    return
  with _lock:
    if _thread is None or not _thread.is_alive():
      _thread = threading.Thread(target=_run, args=(sheet_id,), name="users-sheet", daemon=True)
      _thread.start()


def notify():
  """有人注册了：叫醒后台线程马上同步；不联网、不抛错"""
  _wake.set()

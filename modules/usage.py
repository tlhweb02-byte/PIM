"""浣客生图的使用记录：每次任务（成功或失败）记一行，供「数据统计」页汇总。

- 记在 data/stats.db（SQLite，权限 600，data/ 不入库）；写失败只打印日志，不影响出图。
- 宝尊账号是所有人共用的，DAM 历史里还有不经过本站的任务，所以只认本站自己记的这份。
- 日期一律按北京时间（day 列），与「注册统计」一致。
- 表格转化、图片压缩仍记在 Google 表格（mod_stats），这里只管浣客生图。
"""
import datetime
import os
import sqlite3
import sys
import time
from contextlib import closing
from pathlib import Path

DEFAULT_DB = Path(__file__).resolve().parent.parent / "data" / "stats.db"
DB_PATH = DEFAULT_DB
BEIJING = datetime.timezone(datetime.timedelta(hours=8))
TOOLS = {"dam": "素材生成", "expand": "智能扩图", "cutout": "一键抠图", "layers": "图层拆分", "upscale": "高清放大"}
GUEST = "访客"
HISTORY = "历史日志"  # 从 journal 回填的旧记录，不知道是谁用的（tools/backfill_usage.py）
COLUMNS = ("ts", "day", "tool", "ok", "images", "inputs", "seconds", "model", "user")


def _connect():
  DB_PATH.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
  conn = sqlite3.connect(DB_PATH, timeout=10, isolation_level=None)
  os.chmod(DB_PATH, 0o600)
  conn.execute("""CREATE TABLE IF NOT EXISTS events (
      id INTEGER PRIMARY KEY,
      ts REAL NOT NULL,
      day TEXT NOT NULL,
      tool TEXT NOT NULL,
      ok INTEGER NOT NULL,
      images INTEGER NOT NULL DEFAULT 0,
      inputs INTEGER NOT NULL DEFAULT 0,
      seconds REAL,
      model TEXT NOT NULL DEFAULT '',
      user TEXT NOT NULL DEFAULT '')""")
  conn.execute("CREATE INDEX IF NOT EXISTS events_day ON events(day)")
  return conn


def today() -> datetime.date:
  return datetime.datetime.now(BEIJING).date()


def day_of(ts: float) -> str:
  return datetime.datetime.fromtimestamp(ts, BEIJING).date().isoformat()


def _skip() -> bool:
  # 页面测试（AppTest）会走完整个出图流程；没把 DB_PATH 换成临时文件时不写线上统计
  return DB_PATH == DEFAULT_DB and "streamlit.testing.v1" in sys.modules


def _username() -> str:
  try:
    from modules import auth
    user = auth.current_user()
  except Exception:
    user = None
  return user["username"] if user else GUEST


def record(tool: str, ok: bool, images: int = 0, inputs: int = 0, seconds=None, model: str = "",
           user: str | None = None, ts: float | None = None):
  """记一次任务。images：出图张数（图层拆分是图层数）；inputs：上传的图片数（素材生成是参考图数）；
  seconds：生成耗时；model：模型或线路的中文名。任何错误都只打印，不抛给页面"""
  try:
    if tool not in TOOLS:
      raise ValueError(f"未知工具 {tool}")
    if _skip():
      return
    ts = time.time() if ts is None else float(ts)
    with closing(_connect()) as conn:
      conn.execute("INSERT INTO events (ts, day, tool, ok, images, inputs, seconds, model, user) "
                   "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                   (ts, day_of(ts), tool, int(bool(ok)), max(0, int(images or 0)), max(0, int(inputs or 0)),
                    None if seconds is None else round(float(seconds), 1), model or "",
                    _username() if user is None else user))
  except Exception as e:
    print(f"[数据统计] 记录 {tool} 失败：{e}")


def exists(tool: str, ts: float) -> bool:
  """回填时去重：同一工具同一时刻的记录已经有了"""
  with closing(_connect()) as conn:
    return bool(conn.execute("SELECT 1 FROM events WHERE tool = ? AND abs(ts - ?) < 0.001",
                             (tool, float(ts))).fetchone())


def load(start: str | None = None, end: str | None = None) -> list[dict]:
  """北京时间 [start, end]（含两端，YYYY-MM-DD）内的记录，按时间排序；没有数据库或读失败返回空列表"""
  if not DB_PATH.exists():
    return []
  sql, where, args = f"SELECT {', '.join(COLUMNS)} FROM events", [], []
  if start:
    where.append("day >= ?")
    args.append(str(start))
  if end:
    where.append("day <= ?")
    args.append(str(end))
  if where:
    sql += " WHERE " + " AND ".join(where)
  try:
    with closing(_connect()) as conn:
      return [dict(zip(COLUMNS, row)) for row in conn.execute(sql + " ORDER BY ts", args)]
  except Exception as e:
    print(f"[数据统计] 读取失败：{e}")
    return []


def first_day() -> str | None:
  if not DB_PATH.exists():
    return None
  try:
    with closing(_connect()) as conn:
      return conn.execute("SELECT min(day) FROM events").fetchone()[0]
  except Exception:
    return None

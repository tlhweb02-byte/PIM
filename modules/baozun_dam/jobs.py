"""素材生成的任务编号存盘：页面刷新、断开、等太久之后，本人还能「继续查询」，不会丢图，也不会重复扣额度。

- 记在 data/stats.db 的 dam_jobs 表；提交成功后立刻记一行，拿到结果或确认失败后改状态。
- 只记登录用户；访客失败会退还次数，不提供找回。
- 读写失败只打印，不影响出图。
"""
import json
import time
from contextlib import closing

from modules import usage

KEEP_DAYS = 7  # 超过这个天数的未完成任务不再提示
PENDING, DONE, FAILED = "pending", "done", "failed"


def _connect():
  conn = usage._connect()
  conn.execute("""CREATE TABLE IF NOT EXISTS dam_jobs (
      message INTEGER PRIMARY KEY,
      conversation INTEGER,
      user TEXT NOT NULL,
      ts REAL NOT NULL,
      status TEXT NOT NULL,
      job TEXT NOT NULL)""")
  return conn


def add(job: dict):
  """提交成功后登记；job["user"] 为空（访客）时不记"""
  if not job.get("user") or usage._skip():
    return
  try:
    data = {k: job.get(k) for k in ("prompt", "model_name", "payload", "target", "skills")}
    data["inputs"] = len(job.get("refs") or [])
    with closing(_connect()) as conn:
      conn.execute("INSERT OR IGNORE INTO dam_jobs (message, conversation, user, ts, status, job) VALUES (?, ?, ?, ?, ?, ?)",
                   (job["message"], job.get("conversation"), job["user"], job["submitted_at"], PENDING,
                    json.dumps(data, ensure_ascii=False)))
  except Exception as e:
    print(f"[素材生成] 登记任务失败：{e}")


def finish(job: dict, status: str) -> bool:
  """标记结束。返回 False 表示别的标签页已经处理过这个任务，不要再记一次统计"""
  if not job.get("user") or not job.get("message") or usage._skip():
    return True
  try:
    with closing(_connect()) as conn:
      changed = conn.execute("UPDATE dam_jobs SET status = ? WHERE message = ? AND status = ?",
                             (status, job["message"], PENDING)).rowcount
      return bool(changed) or not conn.execute("SELECT 1 FROM dam_jobs WHERE message = ?", (job["message"],)).fetchone()
  except Exception as e:
    print(f"[素材生成] 更新任务状态失败：{e}")
    return True


def pending(user: str) -> list[dict]:
  """这个用户还没拿到结果的任务，新的在前；返回的就是可以接着跑的 job"""
  if not user or not usage.DB_PATH.exists() or usage._skip():
    return []
  try:
    with closing(_connect()) as conn:
      rows = conn.execute("SELECT message, conversation, ts, job FROM dam_jobs WHERE user = ? AND status = ? AND ts > ? "
                          "ORDER BY ts DESC", (user, PENDING, time.time() - KEEP_DAYS * 86400)).fetchall()
    return [{**json.loads(data), "message": message, "conversation": conversation, "submitted_at": ts, "user": user,
             "refs": [], "resumed": True} for message, conversation, ts, data in rows]
  except Exception as e:
    print(f"[素材生成] 读取未完成任务失败：{e}")
    return []

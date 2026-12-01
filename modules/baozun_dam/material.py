"""宝尊 DAM 任务系统 /api/ai/material-tasks：智能扩图、一键抠图、高清放大共用。

建任务（拿 OSS 临时凭证）→ 直传 OSS → 确认上传 → 启动（扣额度）→ 轮询结果。
"""
import time
from urllib.parse import quote, urlparse

import requests

from modules.baozun_expand.baozun_api import LoginRequired

from .dam_api import MAX_POLL_ERRORS, NETWORK_ERRORS, oss_put_headers

WAIT_TIMEOUT = 720  # DAM 前端等 10 分钟，多等一会儿以拿到真正的失败原因
FINISHED = ("SUCCEEDED", "FAILED", "CANCELED", "EXPIRED")
NOT_SENT = ("提交时网络中断，没有查到 DAM 开始处理。为避免重复扣额度没有自动重发，"
            "请先到 DAM 对应工具的历史记录确认，再决定是否重新生成")


def create(dam, payload: dict) -> dict:
  """建任务（还没开始，不扣额度），返回 {id, upload}"""
  task = dam._request("post", "/api/ai/material-tasks", retries=2, json=payload)
  if not (isinstance(task, dict) and task.get("taskId") and task.get("upload")):
    raise ValueError("DAM 没有返回任务，请稍后重试")
  return {"id": task["taskId"], "upload": task["upload"]}


def put_oss(up: dict, item: dict, data: bytes) -> str:
  """直传一个文件到 OSS，返回 ETag"""
  host = urlparse(up["endpoint"] if "://" in up["endpoint"] else "https://" + up["endpoint"]).netloc
  url = f"https://{up['bucket']}.{host}/{quote(item['objectKey'])}"
  for attempt in range(3):
    try:
      headers = oss_put_headers(up["bucket"], item["objectKey"], item["contentType"], up["credentials"])
      r = requests.put(url, data=data, headers=headers, timeout=(15, 120))
      if r.status_code != 200:
        raise ValueError(f"上传图片失败: OSS 返回 {r.status_code}")
      return r.headers.get("ETag", "")
    except NETWORK_ERRORS as e:
      if attempt == 2:
        raise ValueError(f"上传图片超时（{len(data) / 1024 / 1024:.1f}MB），网络较慢，请稍后重试") from e
      time.sleep(3)


def upload(dam, task: dict, files: dict):
  """上传全部文件 {clientFileId: 字节} 并通知 DAM；不扣额度，网络出错可重试"""
  done = [{"clientFileId": i["clientFileId"], "etag": put_oss(task["upload"], i, files[i["clientFileId"]])}
          for i in task["upload"]["items"]]
  dam._request("post", f"/api/ai/material-tasks/{task['id']}/uploads/complete", retries=2, json={"items": done})


def status(dam, task_id) -> dict:
  return dam._request("get", f"/api/ai/material-tasks/{task_id}", retries=1) or {}


def run(dam, task_id, params=None):
  """启动（扣额度），只发一次；超时后由 started() 判断 DAM 有没有收到，不重发"""
  dam._request("post", f"/api/ai/material-tasks/{task_id}/run", json=params or {}, timeout=(10, 60))


def started(dam, task_id, before: str, checks: int = 3) -> bool:
  """状态已经和启动前不同，说明 DAM 收到了启动请求"""
  for i in range(checks):
    try:
      if status(dam, task_id).get("status") != before:
        return True
    except NETWORK_ERRORS:
      pass
    if i < checks - 1:
      time.sleep(3)
  return False


def wait(dam, task_id, timeout: int = WAIT_TIMEOUT, poll_interval: float = 3, on_tick=None) -> list:
  """轮询到结束，返回每张图的结果 [{clientFileId, imageIndex, status, imageUrl, errorMessage}]；全部失败时抛出原因"""
  begin, errors, last = time.time(), 0, None
  while time.time() - begin < timeout:
    try:
      data = status(dam, task_id)
      errors, last = 0, data.get("status")
      if last in FINISHED:
        items = sorted((data.get("result") or {}).get("items") or [], key=lambda i: i.get("imageIndex") or 1)
        if any(i.get("status") == "SUCCEEDED" and i.get("imageUrl") for i in items):
          return items
        reason = next((i["errorMessage"] for i in items if i.get("errorMessage")), "") or data.get("errorMessage")
        raise ValueError(reason or f"DAM 处理失败（{last}）")
    except NETWORK_ERRORS:
      errors += 1
      if errors >= MAX_POLL_ERRORS:
        raise ValueError(f"连续 {errors} 次连不上 DAM，任务可能仍在进行，可到 DAM 对应工具的历史记录里查看")
    if on_tick:
      on_tick(int(time.time() - begin))
    time.sleep(poll_interval)
  raise TimeoutError(f"处理超时（{timeout // 60} 分钟），DAM 最新状态 {last}，可到 DAM 对应工具的历史记录里查看")


def execute(dam, job: dict, prepare, write, on_tick=None) -> list:
  """执行（或继续）一个任务，进度记在 job 里，页面被打断后接着做。
  prepare() 返回 (建任务的请求体, {clientFileId: 字节})；write(文字) 显示进度。
  启动只发一次：先记 run_sent 再发，被打断后只查状态，不会重复扣额度。"""
  timing = job.setdefault("timing", {})
  if not job.get("uploaded"):
    write("准备图片...")
    payload, files = prepare()
    write(f"上传图片（{sum(map(len, files.values())) / 1024 / 1024:.1f}MB）...")
    t0 = time.time()
    task = create(dam, payload)
    upload(dam, task, files)
    timing["上传"] = time.time() - t0
    job["before"] = status(dam, task["id"]).get("status")
    job["record"], job["uploaded"] = task["id"], True
  if not job.get("running"):
    if not job.get("run_sent"):
      write("提交任务...")
      job["run_sent"] = True
      try:
        run(dam, job["record"], job.get("run_params"))
        job["running"] = True
      except LoginRequired:
        job["run_sent"] = False  # 还没发出去，登录后可以再发
        raise
      except NETWORK_ERRORS:
        pass
    if not job.get("running"):
      if not started(dam, job["record"], job["before"]):
        raise ValueError(NOT_SENT)
      job["running"] = True
    job["submitted_at"] = time.time()
  write("AI 处理中...")
  items = wait(dam, job["record"], on_tick=on_tick)
  timing["生成"] = time.time() - job["submitted_at"]
  return items

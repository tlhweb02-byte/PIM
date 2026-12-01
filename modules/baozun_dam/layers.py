"""宝尊 DAM「图层拆分」：POST /api/ai/layer-decompositions 建任务后立即开始（扣额度），再轮询到结束。"""
import time

from modules.baozun_expand.baozun_api import LoginRequired

from .dam_api import MAX_POLL_ERRORS, NETWORK_ERRORS
from .material import NOT_SENT

SIZES = {"自动": "auto", "1K": "1K", "1.5K": "1.5K", "2K": "2K"}
WAIT_TIMEOUT = 1080  # 与素材生成一样多等一会儿，拿到宝尊真正的失败原因
PATH = "/api/ai/layer-decompositions"


def submit(dam, job: dict, object_key: str) -> dict:
  """提交（扣额度）只发一次：网络中断时不重发，提示用户去 DAM 历史确认"""
  if job.get("run_sent"):
    raise ValueError(NOT_SENT)  # 上次发出后页面被打断，不知道 DAM 收到没有
  job["run_sent"] = True
  try:
    return dam._request("post", PATH, timeout=(10, 60), json={
        "source": {"type": "TEMP_UPLOAD", "objectKey": object_key, "sourceName": job["name"]},
        "recognitionMode": "SMART", "regions": [], "size": job["size"],
        "workspaceSessionId": job["session"], "attempt": 0})
  except LoginRequired:
    job["run_sent"] = False  # 还没发出去，登录后可以再发
    raise
  except NETWORK_ERRORS as e:
    raise ValueError(NOT_SENT) from e


def wait(dam, task_id, timeout: int = WAIT_TIMEOUT, poll_interval: float = 3, on_tick=None) -> dict:
  begin, errors, last = time.time(), 0, None
  while time.time() - begin < timeout:
    try:
      task = dam._request("get", f"{PATH}/{task_id}", retries=1) or {}
      errors, last = 0, task.get("status")
      if last == "SUCCEEDED":
        return task
      if last not in ("QUEUED", "RUNNING", None):
        raise ValueError(task.get("errorMessage") or f"图层拆分失败（{last}）")
    except NETWORK_ERRORS:
      errors += 1
      if errors >= MAX_POLL_ERRORS:
        raise ValueError(f"连续 {errors} 次连不上 DAM，任务可能仍在进行，可到 DAM 图层拆分的历史记录里查看")
    if on_tick:
      on_tick(int(time.time() - begin))
    time.sleep(poll_interval)
  raise TimeoutError(f"图层拆分超时（{timeout // 60} 分钟），DAM 最新状态 {last}，可到 DAM 图层拆分的历史记录里查看")


def execute(dam, job: dict, prepare, write, on_tick=None) -> dict:
  timing = job.setdefault("timing", {})
  if not job.get("record"):
    if not job.get("object_key"):
      write("准备图片...")
      data, name, _ = prepare()
      write(f"上传图片（{len(data) / 1024 / 1024:.1f}MB）...")
      t0 = time.time()
      job["object_key"] = dam.upload_references(None, [(data, name)], purpose="LAYER_DECOMPOSITION_SOURCE")[0]
      timing["上传"] = time.time() - t0
    write("提交任务...")
    job["record"] = submit(dam, job, job["object_key"])["id"]
    job["submitted_at"] = time.time()
  write("AI 拆分中...")
  task = wait(dam, job["record"], on_tick=on_tick)
  timing["生成"] = time.time() - job["submitted_at"]
  return task


def results(task: dict) -> list:
  """底图在前，图层按叠放顺序：[{kind, id, label, url, size}]"""
  out = []
  if task.get("baseReadUrl"):
    out.append({"kind": "base", "id": task.get("id"), "label": "底图", "url": task["baseReadUrl"],
                "size": f"{task.get('sourceWidth') or '-'}×{task.get('sourceHeight') or '-'}"})
  for i, y in enumerate(sorted(task.get("layers") or [], key=lambda y: y.get("zIndex") or 0), start=1):
    out.append({"kind": "layer", "id": y.get("id"), "label": y.get("name") or f"图层 {i}", "url": y.get("readUrl") or "",
                "size": f"{y.get('width') or '-'}×{y.get('height') or '-'}"})
  return out


def fresh_url(dam, item: dict) -> str:
  """打包下载前换新的签名地址；换不到就用原来的"""
  path = f"{PATH}/{item['id']}/base/read-url" if item["kind"] == "base" else f"{PATH}/layers/{item['id']}/read-url"
  try:
    data = dam._request("get", path, retries=2)
  except (ValueError, *NETWORK_ERRORS):
    return item["url"]
  if isinstance(data, dict):
    data = data.get("readUrl") or data.get("url") or data.get("ossUrl")
  return data or item["url"]

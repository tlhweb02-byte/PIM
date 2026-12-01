"""宝尊 DAM「智能扩图」（dam.baozun.com/dam/generation/outpainting），与素材生成共用 DamAPI 的凭据和连接。

流程（同 DAM 前端）：
  POST /api/ai/material-tasks                          {taskType, outpainting, sources} → taskId + OSS 临时凭证
  PUT  阿里云 OSS
  POST /api/ai/material-tasks/{id}/uploads/complete    {items: [{clientFileId, etag}]}
  POST /api/ai/material-tasks/{id}/run                 开始扩图（扣额度，不能自动重发）
  GET  /api/ai/material-tasks/{id}                     → status，result.items[{status, imageUrl, errorMessage}]
只用「画面扩展」（FREE_EDGES）模式：四边比例由网站自己算好，其他比例都能换算成它。
"""
import io
import time
import uuid
from urllib.parse import quote, urlparse

import requests
from PIL import Image, ImageOps

from .dam_api import MAX_POLL_ERRORS, NETWORK_ERRORS, oss_put_headers

TUKELI, VOLC = "TUKELI", "VOLCENGINE"
MAX_PROMPT = 800
MAX_EDGE, MAX_RATIO, MAX_EDGE_RATIO = 4096, 3.0, 1.0  # 扩展后的画布上限、宽高比上限、单边最多扩 100%
# 上传上限：官方图可丽 15MB、火山云 4.7MB；香港到上海线路慢，图可丽的透明 PNG 再压小一些
UPLOAD_LIMIT = {TUKELI: 8 * 1024 * 1024, VOLC: 4_900_000}
SHRINK = (1, 0.85, 0.7, 0.55, 0.4)  # 超过上限时依次缩小（同 DAM 前端）
WAIT_TIMEOUT = 720  # DAM 前端等 10 分钟，多等一会儿以拿到真正的失败原因
FINISHED = ("SUCCEEDED", "FAILED", "CANCELED", "EXPIRED")


def image_size(data: bytes):
  """按 EXIF 转正后的宽高（只读文件头）"""
  with Image.open(io.BytesIO(data)) as img:
    w, h = img.size
    return (h, w) if img.getexif().get(0x0112, 1) in (5, 6, 7, 8) else (w, h)


def edges_of(ow: int, oh: int, canvas: dict) -> dict:
  """画布四边距换算成相对原图的比例"""
  return {"top": canvas["top_d"] / oh, "bottom": canvas["bottom_d"] / oh,
          "left": canvas["left_d"] / ow, "right": canvas["right_d"] / ow}


def check(ow: int, oh: int, canvas: dict) -> str:
  """DAM 不接受的参数：返回原因；可以提交时为空"""
  if max(edges_of(ow, oh, canvas).values()) > MAX_EDGE_RATIO + 1e-9:
    return "DAM 扩图单边最多扩展 100%，请调小扩展幅度或换原图位置"
  w, h = canvas["bg_w"], canvas["bg_h"]
  if max(w, h) / min(w, h) > MAX_RATIO + 1e-9:
    return "DAM 扩图的画布宽高比不能超过 3:1"
  return ""


def fit_scale(canvas: dict) -> float:
  """画布超过 4096 时，原图要先缩小的比例"""
  return min(1.0, MAX_EDGE / max(canvas["bg_w"], canvas["bg_h"]))


def build_source(data: bytes, filename: str, canvas: dict, provider: str):
  """生成要上传的图，返回 (字节, 文件名, 类型)。透明部分先合成白底（同 DAM 前端）。
  - 火山云：原图 JPEG，由四边比例决定扩展范围；
  - 图可丽：带透明边的 PNG，透明区域就是扩展区域。"""
  img = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
  if img.mode in ("RGBA", "LA", "PA") or "transparency" in img.info:
    rgba = img.convert("RGBA")
    img = Image.new("RGB", rgba.size, "white")
    img.paste(rgba, mask=rgba.getchannel("A"))
  else:
    img = img.convert("RGB")
  base, limit, scale = filename.rsplit(".", 1)[0], UPLOAD_LIMIT[provider], fit_scale(canvas)
  for step in SHRINK:
    k = scale * step
    small = img if k == 1 else img.resize((max(1, int(img.width * k)), max(1, int(img.height * k))), Image.LANCZOS)
    for quality in (95, 90, 85) if provider == VOLC else (None,):
      buf = io.BytesIO()
      if provider == VOLC:
        small.save(buf, format="JPEG", quality=quality, optimize=True)
      else:
        size = (max(small.width, min(MAX_EDGE, int(canvas["bg_w"] * k))),
                max(small.height, min(MAX_EDGE, int(canvas["bg_h"] * k))))
        layer = Image.new("RGBA", size, (0, 0, 0, 0))
        layer.paste(small, (min(size[0] - small.width, int(canvas["left_d"] * k)),
                            min(size[1] - small.height, int(canvas["top_d"] * k))))
        layer.save(buf, format="PNG")
      if buf.tell() <= limit:
        if provider == VOLC:
          return buf.getvalue(), base + ".jpg", "image/jpeg"
        return buf.getvalue(), base + "-transparent.png", "image/png"
  raise ValueError("图片太大，缩小后仍超过 DAM 的上传上限，请换小一点的图")


# ------------------------------------------------------------------ 接口
def create(dam, source, edges: dict, provider: str, count: int, prompt: str = "") -> dict:
  """建任务（还没开始，不扣额度），返回 {id, client_id, upload}"""
  data, name, ctype = source
  client_id = str(uuid.uuid4())
  task = dam._request("post", "/api/ai/material-tasks", retries=2, json={
      "taskType": "IMAGE_OUTPAINTING",
      "outpainting": {"provider": provider, "mode": "FREE_EDGES", "ratio": None, "aspectRatio": None,
                      "prompt": prompt.strip() or None, "imageCount": int(count)},
      "sources": [{"clientFileId": client_id, "kind": "UPLOAD", "originalFilename": name,
                   "contentType": ctype, "fileSize": len(data), **edges}]})
  if not (isinstance(task, dict) and task.get("taskId") and task.get("upload")):
    raise ValueError("DAM 没有返回扩图任务，请稍后重试")
  return {"id": task["taskId"], "client_id": client_id, "upload": task["upload"]}


def upload(dam, task: dict, data: bytes):
  """直传 OSS 并通知 DAM；不扣额度，网络出错可重试"""
  up = task["upload"]
  item = next(i for i in up["items"] if i["clientFileId"] == task["client_id"])
  host = urlparse(up["endpoint"] if "://" in up["endpoint"] else "https://" + up["endpoint"]).netloc
  url = f"https://{up['bucket']}.{host}/{quote(item['objectKey'])}"
  for attempt in range(3):
    try:
      headers = oss_put_headers(up["bucket"], item["objectKey"], item["contentType"], up["credentials"])
      r = requests.put(url, data=data, headers=headers, timeout=(15, 120))
      if r.status_code != 200:
        raise ValueError(f"上传图片失败: OSS 返回 {r.status_code}")
      break
    except NETWORK_ERRORS as e:
      if attempt == 2:
        raise ValueError(f"上传图片超时（{len(data) / 1024 / 1024:.1f}MB），网络较慢，请稍后重试") from e
      time.sleep(3)
  dam._request("post", f"/api/ai/material-tasks/{task['id']}/uploads/complete", retries=2,
               json={"items": [{"clientFileId": task["client_id"], "etag": r.headers.get("ETag", "")}]})


def status(dam, task_id) -> dict:
  return dam._request("get", f"/api/ai/material-tasks/{task_id}", retries=1) or {}


def run(dam, task_id):
  """开始扩图（扣额度），只发一次；超时后由 started() 判断 DAM 有没有收到，不重发"""
  dam._request("post", f"/api/ai/material-tasks/{task_id}/run", json={}, timeout=(10, 60))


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
  """轮询到结束，返回成功的图片地址（临时签名地址，会过期）"""
  begin, errors, last = time.time(), 0, None
  while time.time() - begin < timeout:
    try:
      data = status(dam, task_id)
      errors, last = 0, data.get("status")
      if last in FINISHED:
        items = sorted((data.get("result") or {}).get("items") or [], key=lambda i: i.get("imageIndex") or 1)
        urls = [i["imageUrl"] for i in items if i.get("status") == "SUCCEEDED" and i.get("imageUrl")]
        if urls:
          return urls
        reason = next((i["errorMessage"] for i in items if i.get("errorMessage")), "") or data.get("errorMessage")
        raise ValueError(reason or f"DAM 扩图失败（{last}）")
    except NETWORK_ERRORS:
      errors += 1
      if errors >= MAX_POLL_ERRORS:
        raise ValueError(f"连续 {errors} 次连不上 DAM，任务可能仍在进行，可到 DAM 智能扩图的历史记录里查看")
    if on_tick:
      on_tick(int(time.time() - begin))
    time.sleep(poll_interval)
  raise TimeoutError(f"扩图超时（{timeout // 60} 分钟），DAM 最新状态 {last}，可到 DAM 智能扩图的历史记录里查看")

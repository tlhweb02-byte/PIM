"""宝尊 ROSS「图片生成」接口（与智能扩图共用同一个登录会话 BaozunExpandAPI）。

接口来自 ross.baozun.com/aegis/art-image-generate 前端：
  上传参考图  POST /iforce/art/image/uploadMjImage?empCode=工号   (multipart file)
  翻译提示词  POST /iforce/art/image/translatePrompt               {prompt}
  提交生成    POST /iforce/art/image/batch/createArtImageGenerate   → data.batchCode
  查询结果    POST /iforce/art/image/batch/getArtImageGenerateBatch [{batchCode}]
批次状态：1 / 10 生成中，20 完成，30 失败。
"""
import time
from datetime import datetime, timedelta, timezone

import requests

from .baozun_api import BaozunExpandAPI, _as_code, _json

UAAC_USERINFO = "https://api-base-ecs.baozun.com/api/uaac/account/userinfo"

# 与 ROSS 前端 MODEL_LIST 一致
MODELS = {
    "即梦 v4.5": {"channel": 261, "refs": 5},
    "即梦 v4.1": {"channel": 260, "refs": 5},
    "可灵 v2.1": {"channel": 241, "refs": 0},
    "可灵 v2.0": {"channel": 240, "refs": 0},
    "悠船 v6.1": {"channel": 250, "refs": 0},
}
RATIOS = ["1:1", "2:3", "3:2", "3:4", "4:3", "9:16", "16:9", "9:21", "21:9"]
KELING_RATIOS = [r for r in RATIOS if r != "9:21"]
MAX_PROMPT = 2500
GENERATE_NUMBER = 4  # ROSS 前端固定 4 张；接口也接受 1–3 张（按张数扣额度）
MAX_NUMBER = 4
# 香港 VPS 到宝尊网关偶尔超时：网络错误时继续查，连续失败这么多次才放弃
MAX_POLL_ERRORS = 10
NETWORK_ERRORS = (requests.ConnectionError, requests.Timeout)
CST = timezone(timedelta(hours=8))  # 宝尊返回的时间是北京时间

RUNNING, DONE, FAILED = (1, 10), 20, 30


def ok(data) -> bool:
  return isinstance(data, dict) and (data.get("success") is True or str(data.get("code")) in ("0", "200"))


def build_payload(emp_code, emp_name, prompt, model, ratio, ref_codes=(), number=GENERATE_NUMBER):
  """拼出提交生成的请求体（与前端 onSendClick + paramsFormat 一致）"""
  refs = [{"imageAttachmentCode": c, "sort": i + 1, "type": 1} for i, c in enumerate(ref_codes)]
  return {
      "empCode": emp_code,
      "empName": emp_name,
      "prompt": (prompt or "").strip(),
      "generateChannel": MODELS[model]["channel"],
      "type": 2 if refs else 1,
      "proportion": ratio,
      "artImageGenerateOriginalImageDTOList": refs,
      "generateNumber": max(1, min(MAX_NUMBER, int(number))),
  }


def validate(prompt, model, ref_count) -> str:
  """返回错误提示；空串表示可以提交（规则同前端 validateGenerateCondition）"""
  n = len((prompt or "").strip())
  if n > MAX_PROMPT:
    return f"提示词不能超过 {MAX_PROMPT} 字"
  if ref_count > MODELS[model]["refs"]:
    return f"{model} 最多上传 {MODELS[model]['refs']} 张参考图"
  if not n:
    return "请输入提示词"
  return ""


def image_urls(batch: dict) -> list:
  """从批次结果里取出图片地址；超过 19.9MB 的原图用压缩图（同前端 computedImageSrc）"""
  urls = []
  for rec in batch.get("artImageGenerateRecordVOList") or []:
    if not isinstance(rec, dict):
      continue
    url = rec.get("responseImageUrl")
    size = str(rec.get("imageSize") or "").replace("MB", "")
    try:
      if float(size) > 19.9 and rec.get("compressImageUrl"):
        url = rec["compressImageUrl"]
    except ValueError:
      pass
    if url and url != "null":
      urls.append(url)
  return urls


class BaozunGenerateAPI:

  def __init__(self, api: BaozunExpandAPI):
    self.api = api
    self._emp = None

  def employee(self):
    """当前宝尊账号的 (工号, 姓名)，前端提交时必须带上"""
    if self._emp:
      return self._emp
    self.api.ensure_login()
    with self.api._lock:
      resp = self.api.session.post(UAAC_USERINFO, json={}, headers=self.api._auth_headers(), timeout=(30, 45))
    data = _json(resp)
    info = data.get("data") if isinstance(data, dict) else None
    if not info or not info.get("jobNumber"):
      raise ValueError("读取平台账号工号失败，请稍后重试")
    self._emp = (str(info["jobNumber"]), info.get("userName") or "")
    return self._emp

  def upload_reference(self, file_bytes: bytes, filename: str) -> dict:
    """上传参考图，返回 {code, url}"""
    emp_code, _ = self.employee()
    data = _json(self.api._request(
        "post", f"/iforce/art/image/uploadMjImage?empCode={emp_code}",
        files={"file": (filename, file_bytes)}, timeout=(60, 120),
    ))
    inner = data.get("data") if isinstance(data, dict) else None
    code = _as_code(inner.get("attachmentCode")) if isinstance(inner, dict) else None
    if not ok(data) or not code:
      msg = data.get("message") if isinstance(data, dict) else str(data)[:120]
      raise ValueError(f"上传参考图失败: {msg}")
    return {"code": code, "url": inner.get("attachmentUrl") or inner.get("attachmentPath") or ""}

  def translate(self, prompt: str) -> str:
    data = _json(self.api._request(
        "post", "/iforce/art/image/translatePrompt", json={"prompt": prompt}, timeout=30))
    inner = data.get("data") if isinstance(data, dict) else None
    if not ok(data) or not isinstance(inner, dict) or not inner.get("prompt"):
      raise ValueError(f"翻译失败: {data.get('message') if isinstance(data, dict) else data}")
    return inner["prompt"]

  def create(self, prompt, model, ratio, ref_codes=(), number=GENERATE_NUMBER) -> str:
    """提交生成任务，返回批次编号。
    提交请求超时时宝尊可能已经收到任务：先到最近的批次里找，找到就沿用，避免丢图或重复扣费。"""
    emp_code, emp_name = self.employee()
    payload = build_payload(emp_code, emp_name, prompt, model, ratio, ref_codes, number)
    sent_at = datetime.now(CST).replace(tzinfo=None)
    try:
      data = _json(self.api._request(
          "post", "/iforce/art/image/batch/createArtImageGenerate", json=payload, timeout=(15, 60)))
    except NETWORK_ERRORS as e:
      code = self._find_recent_batch(payload, sent_at)
      if code:
        return code
      raise ValueError("提交时网络超时，平台没有收到任务（未扣额度），请重试") from e
    inner = data.get("data") if isinstance(data, dict) else None
    code = None
    if isinstance(inner, dict):
      code = _as_code(inner.get("batchCode")) or _as_code(inner.get("recordCode"))
    if not ok(data) or not code:
      msg = data.get("message") if isinstance(data, dict) else str(data)[:120]
      raise ValueError(f"提交生成任务失败: {msg}")
    return code

  def _find_recent_batch(self, payload: dict, sent_at: datetime):
    """在最近的批次里找刚才超时的那次提交（同提示词、同模型、提交前后 2 分钟内创建）"""
    for _ in range(3):
      try:
        data = _json(self.api._request(
            "post", "/iforce/art/image/batch/listArtImageGenerateBatch",
            json={"pageNum": 1, "pageSize": 5, "model": {}}, timeout=(15, 40)))
        break
      except NETWORK_ERRORS:
        time.sleep(3)
    else:
      return None
    for b in (data.get("data") if isinstance(data, dict) else None) or []:
      try:
        created = datetime.strptime(b.get("createTime", ""), "%Y-%m-%d %H:%M:%S")
      except ValueError:
        continue
      if (b.get("generateChannel") == payload["generateChannel"]
          and (b.get("prompt") or "").strip() == payload["prompt"]
          and abs((created - sent_at).total_seconds()) < 120):
        return _as_code(b.get("batchCode"))
    return None

  def get_batch(self, batch_code: str) -> dict:
    data = _json(self.api._request(
        "post", "/iforce/art/image/batch/getArtImageGenerateBatch",
        json=[{"batchCode": batch_code}], timeout=(30, 45)))
    if isinstance(data, dict) and data.get("success") is False:
      raise ValueError(f"查询生成结果失败: {data.get('message')}")
    items = data.get("data") if isinstance(data, dict) else None
    for item in items or []:
      if isinstance(item, dict) and (item.get("batchCode") or item.get("recordCode")) == batch_code:
        return item
    return (items or [{}])[0] if isinstance(items, list) and items else {}

  def wait(self, batch_code: str, timeout: int = 420, poll_interval: float = 3.5, on_tick=None) -> list:
    """轮询到完成，返回图片地址列表。网络超时只记一次失败继续查，不会把已扣费的任务丢掉。"""
    start, status, errors = time.time(), None, 0
    while time.time() - start < timeout:
      try:
        batch = self.get_batch(batch_code)
        errors = 0
      except NETWORK_ERRORS:
        errors += 1
        if errors >= MAX_POLL_ERRORS:
          raise ValueError(f"连续 {errors} 次连不上平台，任务仍在平台生成（批次 {batch_code[:8]}），可稍后到 ROSS「我的创作」查看")
        batch = {}
      status = batch.get("status")
      if status == FAILED:
        raise ValueError(batch.get("failReason") or batch.get("errorMsg") or "平台返回生成失败（该模型当前可能不可用，可换个模型重试）")
      if status == DONE:
        urls = image_urls(batch)
        if urls:
          return urls
        raise ValueError("生成完成，但没有返回图片（可能被审核拦截）")
      if on_tick:
        on_tick(int(time.time() - start))
      time.sleep(poll_interval)
    raise TimeoutError(f"生成超时（{timeout // 60} 分钟），最新状态 status={status}；任务仍可能在平台完成，可到 ROSS「我的创作」查看")

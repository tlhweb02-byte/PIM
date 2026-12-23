"""宝尊 DAM「素材生成」直接出图接口（dam.baozun.com/dam/generation）。

与智能扩图共用同一个宝尊账号会话（BaozunExpandAPI）：用它的统一认证登录态换取 DAM 凭据：
  1. GET  api-base-ecs /api/uaac/account/token?appkey=dam  → token
  2. POST api-base-ecs /api/uaac/account/findSaas          → saasTenantToken
  3. GET  /api/user/userinfo                               → catalogCode（如 BZ_NIKE）
出图流程（不走智能体反问，等同 DAM 前端的直接发送）：
  POST /api/ai/conversations/create              {title, modelCode, sceneCode: FREE_PLAY, expertCode: DEFAULT}
  （有参考图时）POST /api/ai/uploads/sts/init → 用 STS 临时凭证直传阿里云 OSS → POST /api/ai/uploads/sts/complete
  POST /api/ai/conversations/{id}/messages/async {prompt, model, size, quality, outputFormat, n, ...} → 消息 id
  GET  /api/ai/conversations/messages/{id}/status  → status COMPLETED / FAILED，images[]
  GET  /api/ai/conversations/images/{id}/download-url → 原图签名地址
平台强制技能（如商品锁定）由 DAM 服务端自动附加。
"""
import base64
import hashlib
import hmac
import io
import json
import math
import re
import threading
import time
from email.utils import formatdate
from pathlib import Path
from urllib.parse import quote, urlparse

import requests
from PIL import Image, ImageOps

from modules.baozun_expand.baozun_api import BaozunExpandAPI, LoginRequired, _json

UAAC = "https://api-base-ecs.baozun.com"
BASE = "https://ross-api.baozun.com/ddc-dam-backend"
EXPERT = "DEFAULT"
MAX_PROMPT = 1000
# 改了 DamAPI 后加 1：页面的 st.cache_resource 会因此换用新对象（热重载不会清缓存）
API_VERSION = 11
MAX_N = 4
QUALITIES = {"标准": "low", "高": "medium", "超高": "high"}  # 与 DAM 前端档位一致
NETWORK_ERRORS = (requests.ConnectionError, requests.Timeout)
# 香港到宝尊（上海）线路丢包严重：连接（含 TLS 握手）卡住时不长等，尽快换新连接重试，往往比干等更快
DAM_TIMEOUT = (10, 30)
RETRY_BACKOFF = (1, 2, 4)
SLOW_PIXELS = 1_600_000  # 带参考图时超过这个像素数就提醒可能超时（见 slow_hint）
KEEPALIVE_SECONDS = 50  # 后台定时访问一次 DAM，保持连接不断，用户操作时免去重新握手
MAX_POLL_ERRORS = 10
# 宝尊自己约 15 分钟判「任务运行超时」（2026-12-01 实测在 15 分 06 秒～15 分 26 秒之间）。要比它多等一会儿，才能拿到真正的失败原因
WAIT_TIMEOUT = 1080
DONE, FAILED = "COMPLETED", "FAILED"
SKILLS_KEY = "_skills"  # 技能说明借用 _caps 的磁盘缓存和后台刷新，不会和模型代码重名


class JobFailed(ValueError):
  """平台明确说任务失败了。等结果时的其他错误（断网、超时、下载中断）任务可能还在跑，可以继续查询"""

# 模型列表 / 模型参数的磁盘缓存：服务重启后页面直接用它渲染，不必等登录宝尊和请求 DAM
OPTIONS_CACHE = Path(__file__).resolve().parents[2] / "data" / "dam_options.json"
ORIENTATION_NAMES = {"1024x1024": "方图", "1536x1024": "横版", "1024x1536": "竖版", "auto": "自动"}


def is_range_mode(caps: dict) -> bool:
  """可以自由填写宽高的模型（GPT / Seedream / Qwen）；Gemini 是按比例校验的 aspectRatio 模式"""
  mode = (caps.get("sizeValidation") or {}).get("mode") or ("range" if caps.get("customSize") else "preset")
  return mode == "range" and bool(caps.get("customSize"))


def size_options(caps: dict) -> list:
  """把模型能力转成可选尺寸：[{label, size, level, custom}]。
  - 有分辨率档位（kLevels）的模型按「档位 · 方图/横版/竖版」列出；
  - 按比例校验的模型（Gemini）再把每个档位支持的全部比例列出来；
  - 能自由填宽高的模型最后加一项「自定义宽高」。"""
  opts, seen = [], set()

  def add(label, size, level):
    if (size, level) not in seen:
      seen.add((size, level))
      opts.append({"label": label, "size": size, "level": level, "custom": False})

  for lv in caps.get("kLevels") or []:
    for o in lv.get("orientations") or []:
      add(f"{lv['level']} · {o['name']} {o['size']}", o["size"], lv["level"])
  if not is_range_mode(caps):
    for lv in caps.get("kLevels") or []:
      for ns in lv.get("nativeSizes") or []:
        add(f"{lv['level']} · {ns['aspectRatio']} {ns['size']}", ns["size"], lv["level"])
  if not opts:
    for s in caps.get("sizes") or []:
      name = ORIENTATION_NAMES.get(s)
      add(f"{name} {s}" if name and s != "auto" else (name or s), s, None)
  if is_range_mode(caps):
    opts.append({"label": "自定义宽高", "size": None, "level": None, "custom": True})
  return opts


def custom_size_rule(caps: dict) -> str:
  """自定义宽高的规则说明（与 DAM 给模型的说明一致）"""
  parts = []
  if (caps.get("edgeMultiple") or 1) > 1:
    parts.append(f"宽高为 {caps['edgeMultiple']} 的倍数")
  parts.append(f"总像素 {caps.get('minPixels')}～{caps.get('maxPixels')}")
  if (caps.get("maxLongEdge") or 0) < 100000:
    parts.append(f"最长边 ≤ {caps['maxLongEdge']}")
  parts.append(f"长宽比 ≤ {caps.get('maxAspectRatio'):g}")
  return "；".join(parts)


def check_custom_size(width: int, height: int, caps: dict) -> str:
  """校验自定义宽高，返回错误提示；空串表示可用"""
  w, h = int(width or 0), int(height or 0)
  if w <= 0 or h <= 0:
    return "宽高必须为正整数"
  m = int(caps.get("edgeMultiple") or 1)
  if w % m or h % m:
    return f"宽高必须为 {m} 的倍数"
  px = w * h
  if caps.get("minPixels") and px < caps["minPixels"]:
    return f"总像素 {px} 太小，至少 {caps['minPixels']}"
  if caps.get("maxPixels") and px > caps["maxPixels"]:
    return f"总像素 {px} 太大，最多 {caps['maxPixels']}"
  if caps.get("maxLongEdge") and max(w, h) > caps["maxLongEdge"]:
    return f"最长边不能超过 {caps['maxLongEdge']}"
  if caps.get("maxAspectRatio") and max(w, h) / min(w, h) > caps["maxAspectRatio"] + 1e-9:
    return f"长宽比不能超过 {caps['maxAspectRatio']:g}"
  return ""


def fit_custom_size(width: int, height: int, caps: dict):
  """目标宽高达不到模型要求（总像素太小、不是 edgeMultiple 的倍数）时，
  按原比例放大到最小的合规生成尺寸，例如 GPT 的 800x800 → 816x816。
  本身合规时原样返回；放大也无法满足（太大、长宽比或最长边超限）时返回 None。"""
  w, h = int(width or 0), int(height or 0)
  if w <= 0 or h <= 0:
    return None
  if not check_custom_size(w, h, caps):
    return w, h
  m = int(caps.get("edgeMultiple") or 1)
  min_px = caps.get("minPixels") or 0
  scale = max(1.0, math.sqrt(min_px / (w * h))) if min_px else 1.0
  gw, gh = math.ceil(w * scale / m) * m, math.ceil(h * scale / m) * m
  return None if check_custom_size(gw, gh, caps) else (gw, gh)


def resize_to(data: bytes, width: int, height: int, output_format: str) -> bytes:
  """把生成图缩放到目标宽高（比例有细微差别时居中裁掉多出的一点，不拉伸）"""
  img = Image.open(io.BytesIO(data))
  if img.size == (width, height):
    return data
  img = ImageOps.fit(img, (width, height), Image.LANCZOS)
  buf = io.BytesIO()
  if output_format == "jpeg":
    img.convert("RGB").save(buf, format="JPEG", quality=95, subsampling=0)
  else:
    img.save(buf, format="PNG", optimize=True)
  return buf.getvalue()


def content_type(data: bytes) -> str:
  """按文件头判断图片类型（同 DAM 前端，只认 jpeg / png / webp）"""
  if data[:3] == b"\xff\xd8\xff":
    return "image/jpeg"
  if data[:8] == b"\x89PNG\r\n\x1a\n":
    return "image/png"
  if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
    return "image/webp"
  return ""


def oss_put_headers(bucket, object_key, ctype, creds, date=None):
  """阿里云 OSS V1 签名（STS 临时凭证）"""
  date = date or formatdate(usegmt=True)
  to_sign = (f"PUT\n\n{ctype}\n{date}\nx-oss-security-token:{creds['securityToken']}\n"
             f"/{bucket}/{object_key}")
  sig = base64.b64encode(hmac.new(creds["accessKeySecret"].encode(), to_sign.encode(), hashlib.sha1).digest()).decode()
  return {"Date": date, "Content-Type": ctype, "x-oss-security-token": creds["securityToken"],
          "Authorization": f"OSS {creds['accessKeyId']}:{sig}"}


def skill_options(skills: list, descs: dict) -> list:
  """可以勾选的技能 [{code, name, desc, refs}]：去掉平台强制的；同名的只留一个，优先平台内置的那份（代码不是 skill_ 开头）。
  refs：True 要有参考图才能用，False 只能在没有参考图时用，None 不限"""
  usable = [s for s in skills or [] if s.get("code") and s.get("selectable") and not s.get("required")]
  out, seen = [], set()
  for s in sorted(usable, key=lambda s: s["code"].startswith("skill_")):  # 内置的排前面，其余保持平台的顺序
    name = re.sub(r"\s*skill$", "", (s.get("name") or s["code"]).strip(), flags=re.I)
    if name not in seen:
      seen.add(name)
      out.append({"code": s["code"], "name": name, "refs": s.get("whenHasSourceImages"),
                  "desc": " ".join((descs.get(s["code"]) or "").replace("*", "").split())})
  return out


def skill_error(chosen: list, has_refs: bool) -> str:
  """选中的技能和参考图是否冲突，chosen 为 skill_options 里的项；空串表示可用"""
  for s in chosen:
    if s["refs"] is True and not has_refs:
      return f"技能「{s['name']}」需要先上传参考图"
    if s["refs"] is False and has_refs:
      return f"技能「{s['name']}」不能和参考图一起用"
  return ""


def slow_hint(model: str, size_opt: dict, has_refs: bool) -> str:
  """GPT 图片模型带参考图时，「自动」或大尺寸容易在宝尊卡满 15 分钟后失败（样本少，只提醒、不拦截）。
  实测：带参考图且成功的都不超过 1254×1254；失败的是 1920×1088 和「自动」+ 横图参考图"""
  if not has_refs or not model.startswith("gpt-image"):
    return ""
  size = size_opt.get("size") or ""
  if size != "auto":
    w, _, h = size.partition("x")
    if not (w.isdigit() and h.isdigit() and int(w) * int(h) > SLOW_PIXELS):
      return ""
  return ("带参考图时用「自动」或较大的尺寸，可能等很久，甚至约 15 分钟后失败。建议改用 1024x1024；"
          "只想扩展画面的话，请用「智能扩图」页面")


def build_payload(prompt, model, caps, size_opt, quality="low", output_format=None, n=1, ref_keys=()):
  """拼出直接出图的请求体（字段取舍同 DAM 前端 Nd() 校验逻辑）"""
  fmts = caps.get("outputFormats") or ["png"]
  fmt = output_format if output_format in fmts else fmts[0]
  body = {
      "prompt": prompt.strip(),
      "displayPrompt": prompt.strip(),
      "model": model,
      "skillCodes": [],
      "size": size_opt["size"] or "",
      "outputFormat": fmt,
      "n": max(1, min(MAX_N, int(n))),
      "sourceReferences": [{"objectKey": k, "index": i} for i, k in enumerate(ref_keys, start=1)],
  }
  if caps.get("provider") == "gemini" and size_opt.get("level"):
    body["resolutionLevel"] = size_opt["level"]
  if caps.get("supportsQuality"):
    body["quality"] = quality
  if caps.get("supportsOutputCompression") and fmt == "jpeg":
    body["outputCompression"] = 100
  if fmt == "png":
    body["background"] = "opaque"
  return body


def validate(prompt: str) -> str:
  n = len((prompt or "").strip())
  if not n:
    return "请输入描述"
  if n > MAX_PROMPT:
    return f"描述不能超过 {MAX_PROMPT} 字"
  return ""


def _is_auth_fail(resp) -> bool:
  return resp.status_code == 401 or "鉴权验证失败" in resp.text or '"code":"30100"' in resp.text


def _ok(data) -> bool:
  return isinstance(data, dict) and str(data.get("code")) in ("0", "200")


class DamAPI:

  def __init__(self, api: BaozunExpandAPI):
    self.api = api
    self.headers = None
    self._caps = {}
    self._options = None
    self._lock = threading.RLock()  # 只保护 headers 等状态，持有时间很短，不在里面发网络请求
    # 换 DAM 凭据单独一把锁：登录可能要几十秒，只让同样缺凭据的请求排队，已有凭据的请求不受影响
    self._login_lock = threading.Lock()
    # DAM 后台只认请求头里的凭据，不依赖统一认证的 Cookie：用独立连接池，不占智能扩图 / 图片生成共用的 api._lock
    self.http = requests.Session()
    self.http.mount("https://", requests.adapters.HTTPAdapter(pool_connections=4, pool_maxsize=8))
    self._keepalive_started = False
    self._refreshing = set()  # 正在后台刷新的缓存项，避免重复刷新
    # 缓存状态单独一把锁：self._lock 在登录宝尊时会被占用好几分钟，页面渲染不能等它
    self._cache_lock = threading.Lock()
    self._load_disk_cache()

  # ------------------------------------------------------------------ 磁盘缓存
  def _load_disk_cache(self):
    try:
      data = json.loads(OPTIONS_CACHE.read_text(encoding="utf-8"))
      self._options = data.get("options")
      self._caps = data.get("caps") or {}
      # 磁盘上的是旧数据：先用着，首次使用时在后台刷新一次
      self._stale = {"options", *self._caps}
    except Exception:
      self._stale = set()

  def _save_disk_cache(self):
    try:
      tmp = OPTIONS_CACHE.with_suffix(".tmp")
      tmp.write_text(json.dumps({"options": self._options, "caps": self._caps}, ensure_ascii=False), encoding="utf-8")
      tmp.replace(OPTIONS_CACHE)
    except Exception as e:
      print(f"[素材生成] 保存模型参数缓存失败：{e}")

  def _refresh_later(self, key, fetch):
    """后台重新拉取一项缓存；失败就继续用旧数据"""
    with self._cache_lock:
      if key not in self._stale or key in self._refreshing:
        return
      self._refreshing.add(key)

    def run():
      try:
        value = fetch()
        with self._cache_lock:
          if key == "options":
            self._options = value
          else:
            self._caps[key] = value
          self._stale.discard(key)
          self._save_disk_cache()
      except Exception as e:
        print(f"[素材生成] 后台刷新 {key} 失败：{e}")
      finally:
        with self._cache_lock:
          self._refreshing.discard(key)

    threading.Thread(target=run, daemon=True).start()

  # ------------------------------------------------------------------ 登录
  def _http(self, method, url, **kw):
    """用共享的宝尊统一认证会话发请求（只用于换凭据的 UAAC 接口，它们依赖统一认证的 Cookie）。
    会话不能多线程同时使用，与智能扩图、图片生成共用 api._lock 串行化。"""
    with self.api._lock:
      return getattr(self.api.session, method)(url, **kw)

  def _uaac(self, method, path, **kw):
    return _json(self._http(method, UAAC + path, timeout=(15, 30), **kw))

  def _dam(self, method, url, retries=0, **kw):
    """用 DAM 独立连接池发请求；网络错误时按 RETRY_BACKOFF 快速重试 retries 次（只用于可重复的请求）"""
    kw.setdefault("timeout", DAM_TIMEOUT)
    for attempt in range(retries + 1):
      try:
        return getattr(self.http, method)(url, **kw)
      except NETWORK_ERRORS:
        if attempt == retries:
          raise
        time.sleep(RETRY_BACKOFF[min(attempt, len(RETRY_BACKOFF) - 1)])

  def _login(self):
    """用宝尊统一认证会话换 DAM 凭据；统一认证会话失效时重新登录一次（可能需要邮箱验证码）"""
    tenant = self.api.tenant or "baozun"
    for attempt in range(2):
      self.api.ensure_login()
      r = self._uaac("get", "/api/uaac/account/token", params={"saasTenantCode": tenant, "appkey": "dam"})
      if isinstance(r, dict) and str(r.get("code")) == "0" and r.get("data"):
        break
      if attempt:
        raise ValueError(f"获取 DAM 访问凭据失败: {r.get('message') if isinstance(r, dict) else r}")
      with self.api._lock:
        self.api._login()  # 需要人工验证码时抛出 LoginRequired
    token = r["data"]
    fs = self._uaac("post", "/api/uaac/account/findSaas", json={}, headers={"token": token, "Saastenantcode": tenant})
    data = fs.get("data") if isinstance(fs, dict) else None
    if isinstance(data, dict) and isinstance(data.get("data"), dict):
      data = data["data"]
    if not isinstance(data, dict) or not data.get("saasTenantToken"):
      raise ValueError("获取 DAM 租户凭据失败")
    headers = {"token": token, "saastenantcode": data.get("saasTenantCode") or tenant,
               "saastenanttoken": data["saasTenantToken"], "accept": "application/json"}
    info = _json(self._dam("get", BASE + "/api/user/userinfo", retries=2, headers=headers))
    info = info.get("data") if isinstance(info, dict) else None
    catalogs = (info or {}).get("catalogCodes") or [c.get("catalogCode") for c in (info or {}).get("catalogs") or []]
    catalog = (info or {}).get("lastUsedCatalogCode") or (catalogs[0] if catalogs else None)
    if not catalog:
      raise ValueError("当前平台账号没有可用的 DAM 素材库")
    headers["catalogcode"] = catalog
    self.headers = headers

  def _login_with_retry(self, attempts: int = 3):
    """香港 VPS 到宝尊认证接口偶尔超时：网络错误时重试"""
    for i in range(attempts):
      try:
        return self._login()
      except NETWORK_ERRORS:
        if i == attempts - 1:
          raise
        time.sleep(RETRY_BACKOFF[min(i, len(RETRY_BACKOFF) - 1)])

  def _current_headers(self) -> dict:
    """当前 DAM 凭据；没有时换一次（同一时间只有一个线程在换，其他缺凭据的线程等它的结果）"""
    with self._lock:
      if self.headers:
        return dict(self.headers)
    with self._login_lock:
      with self._lock:
        if self.headers:  # 排队期间别人已经换好了
          return dict(self.headers)
      self._login_with_retry()
      with self._lock:
        return dict(self.headers)

  def _request(self, method, path, retries=0, **kw):
    """带 DAM 鉴权头的请求；鉴权失效时重新换凭据重试一次；retries 为网络错误重试次数（只用于可重复的请求）"""
    for auth_attempt in range(2):
      headers = self._current_headers()
      if "json" in kw:
        headers["content-type"] = "application/json"
      resp = self._dam(method, BASE + path, retries=retries, headers=headers, **kw)
      if not _is_auth_fail(resp):
        data = _json(resp)
        if isinstance(data, dict) and not _ok(data) and data.get("code") is not None:
          raise ValueError(f"DAM 返回错误: {data.get('message') or data.get('code')}")
        return data.get("data") if isinstance(data, dict) else data
      with self._lock:
        if self.headers and self.headers.get("token") == headers.get("token"):
          self.headers = None
    raise ValueError("DAM 鉴权失败，重新登录后仍被拒绝，请稍后重试")

  # ------------------------------------------------------------------ 预热 / 保活
  def start_keepalive(self):
    """服务启动后在后台预先换好 DAM 凭据，之后每 KEEPALIVE_SECONDS 秒访问一次 DAM：
    连接不断、凭据过期也能提前续上，用户打开页面或点生成时不用现场登录、重新握手。
    只读接口，不扣额度；需要人工邮箱验证码时停止，不反复触发验证码邮件。"""
    with self._lock:
      if self._keepalive_started:
        return
      self._keepalive_started = True

    def run():
      fails = 0
      while True:
        try:
          options = self._request("get", f"/api/ai/experts/{EXPERT}/generation-options", retries=1)
          if options and options != self._options:
            with self._cache_lock:
              self._options = options
              self._stale.discard("options")
              self._save_disk_cache()
          fails = 0
        except Exception as e:
          if isinstance(e, LoginRequired):
            print("[素材生成] 保活：宝尊需要邮箱验证码，暂停后台保活，等有人在页面上登录")
            with self._lock:
              self._keepalive_started = False
            return
          fails += 1
          if fails in (1, 5) or fails % 30 == 0:
            print(f"[素材生成] 保活失败（连续 {fails} 次）：{e}")
        # 连续失败时逐步拉长间隔，最长 5 分钟
        time.sleep(KEEPALIVE_SECONDS if fails == 0 else min(300, KEEPALIVE_SECONDS * (fails + 1)))

    threading.Thread(target=run, name="dam-keepalive", daemon=True).start()

  # ------------------------------------------------------------------ 参数
  def models(self) -> list:
    """可用的图片模型 [{code, name, description}]，以及默认模型"""
    fetch = lambda: self._request("get", f"/api/ai/experts/{EXPERT}/generation-options", retries=2)
    if self._options is None:
      self._options = fetch()
      self._save_disk_cache()
    else:
      self._refresh_later("options", fetch)
    for m in self._options.get("models") or []:
      code = m.get("code")
      if code and code not in self._caps:
        with self._cache_lock:
          self._stale.add(code)
        self._refresh_later(code, lambda c=code: self._request(
            "get", "/api/ai/models/capabilities", params={"model": c}, retries=2))
    return self._options.get("models") or [], self._options.get("defaultModelCode")

  def skills(self) -> list:
    """可以勾选的技能（见 skill_options）。说明在后台取，取到之前先只显示名字"""
    if SKILLS_KEY not in self._caps:
      with self._cache_lock:
        self._stale.add(SKILLS_KEY)
    self._refresh_later(SKILLS_KEY, lambda: {
        s["code"]: s.get("description") or "" for s in self._request("get", "/api/ai/skills", retries=2) or []})
    return skill_options((self._options or {}).get("skills"), self._caps.get(SKILLS_KEY) or {})

  def capabilities(self, model: str) -> dict:
    fetch = lambda: self._request("get", "/api/ai/models/capabilities", params={"model": model}, retries=2)
    if model not in self._caps:
      self._caps[model] = fetch()
      self._save_disk_cache()
    else:
      self._refresh_later(model, fetch)
    return self._caps[model]

  # ------------------------------------------------------------------ 出图
  def create_conversation(self, prompt: str, model: str) -> int:
    data = self._request("post", "/api/ai/conversations/create", retries=3, json={
        "title": prompt.strip()[:255], "modelCode": model, "sceneCode": "FREE_PLAY", "expertCode": EXPERT})
    return int(data["id"])

  def upload_references(self, conversation_id: int, files: list, purpose: str = "AI_CONVERSATION_SOURCE") -> list:
    """上传参考图到 DAM，返回 objectKey 列表。files: [(字节, 文件名)]，须为 jpeg / png / webp"""
    items = []
    for i, (data, name) in enumerate(files):
      ctype = content_type(data)
      if not ctype:
        raise ValueError(f"参考图 {name} 不是 JPG / PNG / WEBP 格式")
      items.append({"clientFileId": f"conv-{i}-{int(time.time() * 1000)}", "originalFilename": name,
                    "size": len(data), "contentType": ctype, "data": data})
    init = self._request("post", "/api/ai/uploads/sts/init", retries=2, json={
        "purpose": purpose, "conversationId": conversation_id,
        "files": [{k: v for k, v in it.items() if k != "data"} for it in items]})
    by_id = {it["clientFileId"]: it for it in items}
    ep = init["endpoint"]
    host = urlparse(ep if "://" in ep else "https://" + ep).netloc
    done = []
    for slot in init["items"]:
      src = by_id[slot["clientFileId"]]
      url = f"https://{init['bucket']}.{host}/{quote(slot['objectKey'])}"
      for attempt in range(3):
        try:
          headers = oss_put_headers(init["bucket"], slot["objectKey"], slot["contentType"], init["credentials"])
          r = requests.put(url, data=src["data"], headers=headers, timeout=(15, 120))
          if r.status_code == 200:
            break
          raise ValueError(f"上传参考图失败: OSS 返回 {r.status_code}")
        except NETWORK_ERRORS:
          if attempt == 2:
            raise ValueError(f"上传参考图 {src['originalFilename']} 超时，请重试")
          time.sleep(3)
      done.append({"clientFileId": slot["clientFileId"], "objectKey": slot["objectKey"], "etag": r.headers.get("ETag", ""),
                   "size": src["size"], "contentType": slot["contentType"]})
    comp = self._request("post", "/api/ai/uploads/sts/complete", retries=2,
                         json={"uploadBatchId": init["uploadBatchId"], "items": done})
    keys = {it["clientFileId"]: it["objectKey"] for it in comp.get("items") or []}
    return [keys.get(it["clientFileId"]) or it["objectKey"] for it in done]

  def send(self, conversation_id: int, payload: dict) -> int:
    """提交出图，返回消息 id。提交超时时 DAM 可能已收到：到这个新会话里找回，避免丢图或重复扣费。"""
    try:
      data = self._request("post", f"/api/ai/conversations/{conversation_id}/messages/async",
                           json=payload, timeout=(10, 60))
      return int(data["id"])
    except NETWORK_ERRORS as e:
      for _ in range(3):
        try:
          msgs = self._request("get", f"/api/ai/conversations/{conversation_id}/messages", retries=2) or []
          ours = [m for m in msgs if m.get("role") == "assistant"]
          if ours:
            return int(ours[-1]["id"])
          break
        except NETWORK_ERRORS:
          time.sleep(3)
      raise ValueError("提交时网络超时，DAM 没有收到任务（未扣额度），请重试") from e

  def wait(self, message_id: int, timeout: int = WAIT_TIMEOUT, poll_interval: float = 5, on_tick=None) -> list:
    """轮询到完成，返回图片列表 [{id, width, height, objectKey}]；网络偶尔超时会继续查"""
    start, errors, status = time.time(), 0, None
    while time.time() - start < timeout:
      try:
        data = self._request("get", f"/api/ai/conversations/messages/{message_id}/status", retries=1)
        errors = 0
        status = data.get("status")
        if status == FAILED:
          raise JobFailed(data.get("errorMessage") or "DAM 返回生成失败")
        if status == DONE:
          images = data.get("images") or []
          if not images:
            raise JobFailed("生成完成，但没有返回图片（可能被审核拦截）")
          return images
      except NETWORK_ERRORS:
        errors += 1
        if errors >= MAX_POLL_ERRORS:
          raise ValueError(f"连续 {errors} 次连不上平台")
      if on_tick:
        on_tick(int(time.time() - start))
      time.sleep(poll_interval)
    raise TimeoutError(f"等了 {timeout // 60} 分钟还没有结果（最新状态 {status}）")

  def image_url(self, image_id: int) -> str:
    """原图的临时签名地址（约 20 分钟有效），用于页面预览"""
    data = self._request("get", f"/api/ai/conversations/images/{image_id}/read-url", retries=2,
                         params={"original": "true"})
    return data.get("ossUrl") or ""

  def image_bytes(self, image_id: int, on_progress=None) -> bytes:
    """下载原图（签名地址很快过期，所以直接取字节保存在页面里）。
    on_progress(已下载字节, 总字节或 None)：分块下载时回报进度"""
    data = self._request("get", f"/api/ai/conversations/images/{image_id}/download-url", retries=2)
    url = data.get("downloadUrl") or data.get("ossUrl")
    for attempt in range(3):
      try:
        with requests.get(url, timeout=(15, 60), stream=True) as resp:
          resp.raise_for_status()
          total = int(resp.headers.get("content-length") or 0) or None
          buf = bytearray()
          for chunk in resp.iter_content(chunk_size=128 * 1024):
            buf.extend(chunk)
            if on_progress:
              on_progress(len(buf), total)
          return bytes(buf)
      except (requests.RequestException,) as e:
        if attempt == 2:
          raise ValueError(f"下载生成图片失败: {e}") from e
        time.sleep(3)

"""智能扩图对外接口：给 AI / 脚本调用（2026-12-08 用户要求）。

跑在网站（pim.service，Streamlit）进程里的一个后台线程上，只监听 127.0.0.1:8503，
nginx 把 https://rako.im/api/expand/ 反代过来（deploy/nginx-pim-expand-api.conf）。
放在网站进程里而不是 pim-api：要和网站共用同一个平台登录会话（BaozunExpandAPI）和 DAM 连接 / 保活，
两个进程各自登录会各自触发邮箱验证码、互相顶掉。代价是重启 pim 时进行中的接口任务会丢（结果可到 DAM 历史里找）。

鉴权：Authorization: Bearer <密钥>。密钥用 tools/api_keys.py 创建（rk_ 开头，见 modules/api_keys.py），
也接受网站 / Figma 插件登录拿到的令牌（POST /api/plugin/login）。只给注册用户用，不走访客体验。

- GET  /api/expand/health                          → {ok}
- GET  /api/expand/options                         → 参数说明（给 AI 看）
- POST /api/expand/jobs                            → 202 {id, status, ...}；JSON（image 为 base64）或 multipart（image 文件）
- GET  /api/expand/jobs/<id>[?wait=秒]             → 任务状态；wait 最多 50 秒，任务结束会立刻返回
出错时返回 {error: "中文提示"}。结果是平台的临时签名地址，会过期，要尽快下载。

出图、扣额度的流程与网站页面（modules/baozun_expand/app.py）完全相同：快速线路走 ROSS，图可丽 / 火山云走 DAM，
启动（扣额度）只发一次，网络中断不重发。
"""
import base64
import binascii
import io
import json
import os
import secrets
import sys
import threading
import time
from email.parser import BytesParser
from email.policy import HTTP
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from PIL import Image

from modules import api_keys, auth, usage

PREFIX = "/api/expand"
HOST = os.environ.get("PIM_EXPAND_API_HOST", "127.0.0.1")
PORT = int(os.environ.get("PIM_EXPAND_API_PORT", "8503"))
MAX_IMAGE = 15 * 1024 * 1024        # 图片原始大小
MAX_BODY = MAX_IMAGE * 4 // 3 + 64 * 1024  # base64 后再留点余量
MAX_PIXELS = 60_000_000             # 同一键抠图等工具，服务器内存小
MAX_COUNT = 4
MAX_WAIT = 50                       # 长轮询最多等多久（nginx 读超时 90 秒）
USER_RUNNING, ALL_RUNNING = 2, 4    # 同一用户 / 全部接口任务最多同时进行几个
DAILY_LIMIT = 100                   # 同一用户每天（北京时间）最多提交几个；只存内存，重启清零
KEEP_SECONDS = 24 * 3600            # 结束的任务保留多久可查

ROUTES = {"quick": "快速", "tukeli": "图可丽", "volcengine": "火山云"}  # 接口里的英文名 → 网站上的中文名
RATIOS = {"original": None, "1:1": (1, 1), "3:4": (3, 4), "4:3": (4, 3), "9:16": (9, 16), "16:9": (16, 9)}
ANCHORS = {"center": "居中", "top": "靠上", "bottom": "靠下", "left": "靠左", "right": "靠右"}
SIDES = ("top", "bottom", "left", "right")
FORMATS = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}

OPTIONS = {
  "说明": "上传一张图，AI 把画面向四周扩展。先 POST /api/expand/jobs 提交，再 GET /api/expand/jobs/<id>?wait=50 "
          "反复查询直到 status 为 succeeded（urls 是结果图，临时地址，尽快下载）或 failed（看 error）。一般 30 秒～3 分钟。",
  "鉴权": "请求头 Authorization: Bearer <密钥>",
  "提交方式": "JSON：{\"image\": \"<base64 或 data:image/...;base64,...>\", \"filename\": \"a.jpg\", 其他参数}；"
             "或 multipart/form-data：image 字段放文件，其他参数作普通字段。图片支持 JPG / PNG / WEBP，最大 15MB。",
  "参数": {
    "route": "线路：quick（默认，快速）、tukeli（图可丽）、volcengine（火山云）。后两个是 DAM 线路：画布最大 4096、宽高比不超过 3:1、单边最多扩 100%",
    "count": "生成几张，1～4，默认 1",
    "扩展方式（三选一）": {
      "按比例": "ratio：original（默认，保持原比例）、1:1、3:4、4:3、9:16、16:9；expand：扩展幅度 10～100（%），默认 40；"
              "anchor：原图在画布里的位置 center（默认）/ top / bottom / left / right",
      "指定画布": "width、height：画布像素，不小于原图；anchor 同上",
      "四边": "top、bottom、left、right：各边扩展原图边长的百分之几，0～100",
    },
    "prompt": "提示词，可选，最多 800 字，只对 tukeli / volcengine 生效；填了有概率出图异常或不生效",
  },
  "任务状态": "queued 排队 → running 进行中（stage 是当前步骤）→ succeeded / failed",
  "限制": f"每人同时最多 {USER_RUNNING} 个任务，每天最多 {DAILY_LIMIT} 个；所有人共用平台额度，请勿批量刷图",
}


class ApiError(Exception):
  def __init__(self, status: int, message: str):
    super().__init__(message)
    self.status = status


def public(message) -> str:
  return str(message).replace("宝尊", "平台")  # 同网站页面，不出现「宝尊」


# ---------------------------------------------------------------- 参数（纯函数，可单独测试）
def _number(fields: dict, key: str, default, low, high, integer=True):
  value = fields.get(key, default)
  if value is None or value == "":
    return default
  try:
    value = float(value)
  except (TypeError, ValueError):
    raise ApiError(400, f"参数 {key} 要填数字") from None
  if integer and value != int(value):
    raise ApiError(400, f"参数 {key} 要填整数")
  if not low <= value <= high:
    raise ApiError(400, f"参数 {key} 要在 {low}～{high} 之间")
  return int(value) if integer else value


def parse_params(fields: dict) -> dict:
  """把请求里的参数整理成 {route, count, prompt, ratio, pad, anchor, custom, edges}（compute_canvas 的入参）"""
  route = str(fields.get("route") or "quick").strip().lower()
  if route not in ROUTES:
    raise ApiError(400, f"route 只能是 {' / '.join(ROUTES)}")
  prompt = fields.get("prompt") or ""
  if not isinstance(prompt, str) or len(prompt) > 800:
    raise ApiError(400, "prompt 要是文字，最多 800 字")
  anchor = str(fields.get("anchor") or "center").strip().lower()
  if anchor not in ANCHORS:
    raise ApiError(400, f"anchor 只能是 {' / '.join(ANCHORS)}")
  p = {"route": route, "count": _number(fields, "count", 1, 1, MAX_COUNT), "prompt": prompt.strip(),
       "ratio": None, "pad": 0.0, "anchor": ANCHORS[anchor], "custom": None, "edges": None}
  sides = [k for k in SIDES if fields.get(k) not in (None, "")]
  custom = [k for k in ("width", "height") if fields.get(k) not in (None, "")]
  ratio = fields.get("ratio") not in (None, "") or fields.get("expand") not in (None, "")
  if sum(map(bool, (sides, custom, ratio))) > 1:
    raise ApiError(400, "扩展方式只能选一种：ratio / expand、width / height、top / bottom / left / right")
  if sides:
    p["edges"] = {k: _number(fields, k, 0, 0, 100, integer=False) / 100 for k in SIDES}
  elif custom:
    if len(custom) < 2:
      raise ApiError(400, "width 和 height 要一起填")
    p["custom"] = (_number(fields, "width", 0, 1, 20000), _number(fields, "height", 0, 1, 20000))
  else:
    name = str(fields.get("ratio") or "original").strip().lower()
    if name not in RATIOS:
      raise ApiError(400, f"ratio 只能是 {' / '.join(RATIOS)}")
    p["ratio"], p["pad"] = RATIOS[name], _number(fields, "expand", 40, 10, 100) / 100
  return p


def read_image(data: bytes) -> tuple[int, int, str]:
  """检查图片，返回 (宽, 高, 扩展名)"""
  if not data:
    raise ApiError(400, "缺少图片 image")
  if len(data) > MAX_IMAGE:
    raise ApiError(413, f"图片不能超过 {MAX_IMAGE // 1024 // 1024}MB")
  try:
    with Image.open(io.BytesIO(data)) as img:
      fmt, (w, h) = img.format, img.size
  except Exception:
    raise ApiError(400, "看不懂这张图片，请传 JPG / PNG / WEBP") from None
  if fmt not in FORMATS:
    raise ApiError(400, "只支持 JPG / PNG / WEBP")
  if w * h > MAX_PIXELS:
    raise ApiError(400, f"图片像素太多（最多 {MAX_PIXELS // 1_000_000} 百万像素）")
  return w, h, FORMATS[fmt]


def decode_base64(value) -> bytes:
  if not isinstance(value, str):
    raise ApiError(400, "image 要是 base64 文字")
  if value.startswith("data:"):
    value = value.partition(",")[2]
  try:
    return base64.b64decode(value, validate=False)
  except (binascii.Error, ValueError):
    raise ApiError(400, "image 不是有效的 base64") from None


def parse_multipart(content_type: str, raw: bytes) -> tuple[dict, bytes, str]:
  """multipart/form-data → (普通字段, 图片字节, 文件名)"""
  msg = BytesParser(policy=HTTP).parsebytes(b"Content-Type: " + content_type.encode() + b"\r\n\r\n" + raw)
  if not msg.is_multipart():
    raise ApiError(400, "请求格式不正确")
  fields, image, filename = {}, b"", ""
  for part in msg.iter_parts():
    name = part.get_param("name", header="content-disposition")
    if not name:
      continue
    payload = part.get_payload(decode=True) or b""
    if name == "image":
      image, filename = payload, part.get_filename() or ""
    else:
      fields[name] = payload.decode("utf-8", "replace")
  return fields, image, filename


# ---------------------------------------------------------------- 任务
class Service:
  """任务表和执行。get_quick() 返回 BaozunExpandAPI，get_dam() 返回 DamAPI（网站进程里共用的那两个）"""

  def __init__(self, get_quick, get_dam):
    self.get_quick, self.get_dam = get_quick, get_dam
    self.jobs = {}
    self.daily = {}  # (用户编号, 北京日期) -> 已提交次数
    self.lock = threading.Lock()

  # ------------------------------------------------ 提交
  def submit(self, user: dict, fields: dict, data: bytes, filename: str) -> dict:
    from modules.baozun_dam import outpaint
    from modules.baozun_expand.app import compute_canvas, prepare_image

    p = parse_params(fields)
    w, h, ext = read_image(data)
    base = os.path.basename(str(filename or fields.get("filename") or "")).rsplit(".", 1)[0][:60] or "image"
    filename = base + ext
    provider = dict(zip(ROUTES, (None, outpaint.TUKELI, outpaint.VOLC)))[p["route"]]
    if provider:  # DAM 用原图，执行时再处理（同网站）
      ow, oh = outpaint.image_size(data)
    else:
      data, filename, ow, oh = prepare_image(data, filename)
    canvas = compute_canvas(ow, oh, p["ratio"], p["pad"], p["anchor"], p["custom"], p["edges"])
    if canvas["bg_w"] == ow and canvas["bg_h"] == oh:
      raise ApiError(400, "画布和原图一样大，没有要扩展的部分")
    if provider and (error := outpaint.check(ow, oh, canvas)):
      raise ApiError(400, error.replace("DAM 扩图", f"{ROUTES[p['route']]}线路"))
    if max(canvas["bg_w"], canvas["bg_h"]) > 20000:
      raise ApiError(400, "画布太大")

    now = time.time()
    day = (user["id"], usage.day_of(now))
    with self.lock:
      self._prune(now)
      running = [j for j in self.jobs.values() if j["status"] in ("queued", "running")]
      if sum(j["user"]["id"] == user["id"] for j in running) >= USER_RUNNING:
        raise ApiError(429, f"你已有 {USER_RUNNING} 个任务在进行，等它们完成再提交")
      if len(running) >= ALL_RUNNING:
        raise ApiError(429, "当前排队的任务较多，请稍后再试")
      if self.daily.get(day, 0) >= DAILY_LIMIT:
        raise ApiError(429, f"今天已提交 {DAILY_LIMIT} 个任务，明天再来")
      self.daily[day] = self.daily.get(day, 0) + 1
      job = {"id": secrets.token_urlsafe(12), "user": user, "route": p["route"], "status": "queued", "stage": "排队中",
             "created_at": now, "file": data, "filename": filename, "record": None, "provider": provider,
             "prompt": p["prompt"] if provider else "", "urls": [], "error": "", "done": threading.Event(),
             "params": {**canvas, "orig_w": ow, "orig_h": oh, "generated_num": p["count"]}}
      self.jobs[job["id"]] = job
    threading.Thread(target=self._run, args=(job,), name=f"expand-api-{job['id']}", daemon=True).start()
    return self.view(job)

  def _prune(self, now):
    for key in [k for k, j in self.jobs.items() if j.get("finished_at") and now - j["finished_at"] > KEEP_SECONDS]:
      del self.jobs[key]
    today = usage.day_of(now)
    for key in [k for k in self.daily if k[1] != today]:
      del self.daily[key]

  # ------------------------------------------------ 执行
  def _stage(self, job, text):
    job["stage"] = text

  def _run(self, job):
    from modules.baozun_expand.baozun_api import LoginRequired
    job["status"] = "running"
    try:
      urls = self._run_dam(job) if job["provider"] else self._run_quick(job)
      if not urls:
        raise ValueError("平台没有返回图片")
      job["urls"], job["status"], job["stage"] = list(urls), "succeeded", "完成"
    except LoginRequired:
      job["status"], job["stage"] = "failed", "失败"
      job["error"] = "平台登录需要邮箱验证码，请站长到网站「智能扩图」页面点一次生成并输入验证码后再试"
    except Exception as e:
      job["status"], job["stage"], job["error"] = "failed", "失败", public(e) or type(e).__name__
      print(f"[扩图接口] 任务 {job['id']}（{job['user']['username']}）失败：{type(e).__name__} {e}", flush=True)
    finally:
      job["finished_at"] = time.time()
      job.pop("file", None)  # 图片字节不再需要，释放内存
      job["done"].set()
    ok = job["status"] == "succeeded"
    usage.record("expand", ok, images=len(job["urls"]), inputs=1, model=ROUTES[job["route"]],
                 seconds=job.get("timing", {}).get("生成") if ok else None, user=job["user"]["username"])
    p = job["params"]
    print(f"[扩图接口] {job['user']['username']} {ROUTES[job['route']]} {p['bg_w']}x{p['bg_h']} "
          f"{'成功 %d 张' % len(job['urls']) if ok else '失败'} 用时 {job['finished_at'] - job['created_at']:.0f} 秒",
          flush=True)

  def _run_quick(self, job):
    api, p, timing = self.get_quick(), job["params"], job.setdefault("timing", {})
    self._stage(job, "上传图片")
    t0 = time.time()
    attachment = api.upload_image(job["file"], job["filename"])
    timing["上传"] = time.time() - t0
    self._stage(job, "提交任务")
    job["record"] = api.submit_image_expand(
        original_attachment_code=attachment,
        top_distance=p["top_d"], bottom_distance=p["bottom_d"], left_distance=p["left_d"], right_distance=p["right_d"],
        background_weight=p["bg_w"], background_height=p["bg_h"], original_weight=p["orig_w"],
        original_height=p["orig_h"], generated_num=p["generated_num"])
    job["submitted_at"] = time.time()
    self._stage(job, "AI 生成中")
    urls = api.get_image_expand_result(job["record"], expected_count=p["generated_num"])
    timing["生成"] = time.time() - job["submitted_at"]
    return urls

  def _run_dam(self, job):
    from modules.baozun_dam import material, outpaint
    p = job["params"]

    def prepare():
      source = outpaint.build_source(job["file"], job["filename"], p, job["provider"])
      return outpaint.task_payload(source, outpaint.edges_of(p["orig_w"], p["orig_h"], p),
                                   job["provider"], p["generated_num"], job["prompt"])

    items = material.execute(self.get_dam(), job, prepare, lambda text: self._stage(job, text.rstrip(".")))
    return [i["imageUrl"] for i in items if i.get("status") == "SUCCEEDED" and i.get("imageUrl")]

  # ------------------------------------------------ 查询
  def get(self, user: dict, job_id: str, wait: float = 0) -> dict:
    with self.lock:
      job = self.jobs.get(job_id)
    if not job or job["user"]["id"] != user["id"]:
      raise ApiError(404, "没有这个任务（任务结束 24 小时后、或网站重启后就查不到了）")
    if wait > 0:
      job["done"].wait(min(wait, MAX_WAIT))
    return self.view(job)

  @staticmethod
  def view(job: dict) -> dict:
    p = job["params"]
    out = {"id": job["id"], "status": job["status"], "stage": job["stage"], "route": job["route"],
           "count": p["generated_num"], "source": {"width": p["orig_w"], "height": p["orig_h"]},
           "canvas": {"width": p["bg_w"], "height": p["bg_h"]},
           "padding": {"top": p["top_d"], "bottom": p["bottom_d"], "left": p["left_d"], "right": p["right_d"]},
           "created_at": int(job["created_at"]),
           "elapsed": round((job.get("finished_at") or time.time()) - job["created_at"], 1)}
    if job["status"] == "succeeded":
      out["urls"] = job["urls"]
    if job["status"] == "failed":
      out["error"] = job["error"]
    return out


# ---------------------------------------------------------------- HTTP
def authenticate(token: str):
  if not token:
    return None
  return api_keys.user_from_key(token) if token.startswith(api_keys.PREFIX) else auth.user_from_token(token)


class Handler(BaseHTTPRequestHandler):
  server_version = "rako-expand-api"
  sys_version = ""
  protocol_version = "HTTP/1.1"

  @property
  def service(self) -> Service:
    return self.server.service

  def _client_ip(self) -> str:
    return (self.headers.get("X-Real-IP") or self.client_address[0]).strip()

  def _send(self, status: int, payload):
    data = b"" if payload is None else json.dumps(payload, ensure_ascii=False).encode()
    self.send_response(status)
    # 给 AI / 脚本用，用 Bearer 不用 Cookie，放开 CORS 不会让别的网站借用登录状态
    self.send_header("Access-Control-Allow-Origin", "*")
    self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
    self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type")
    self.send_header("Cache-Control", "no-store")
    if payload is not None:
      self.send_header("Content-Type", "application/json; charset=utf-8")
      self.send_header("X-Content-Type-Options", "nosniff")
    self.send_header("Content-Length", str(len(data)))
    self.end_headers()
    if self.command != "HEAD":
      self.wfile.write(data)

  def _user(self) -> dict:
    scheme, _, value = self.headers.get("Authorization", "").partition(" ")
    user = authenticate(value.strip()) if scheme.lower() == "bearer" and len(value) <= 256 else None
    if not user:
      raise ApiError(401, "缺少或无效的密钥：请求头要带 Authorization: Bearer <密钥>")
    return user

  def _read_body(self) -> bytes:
    try:
      length = int(self.headers.get("Content-Length") or 0)
    except ValueError:
      raise ApiError(400, "请求格式不正确") from None
    if length > MAX_BODY:
      self.close_connection = True
      raise ApiError(413, f"请求太大（图片最大 {MAX_IMAGE // 1024 // 1024}MB）")
    return self.rfile.read(length) if length > 0 else b""

  def _submit(self, user):
    ctype = self.headers.get("Content-Type", "")
    raw = self._read_body()
    if ctype.lower().startswith("multipart/form-data"):
      fields, data, filename = parse_multipart(ctype, raw)
    else:
      try:
        fields = json.loads(raw or b"{}")
      except (UnicodeDecodeError, json.JSONDecodeError):
        raise ApiError(400, "请求要是 JSON 或 multipart/form-data") from None
      if not isinstance(fields, dict):
        raise ApiError(400, "请求格式不正确")
      data, filename = decode_base64(fields.pop("image", None) or ""), fields.get("filename") or ""
    return self.service.submit(user, fields, data, filename)

  def _handle(self, method: str):
    url = urlsplit(self.path)
    sub = url.path[len(PREFIX):].rstrip("/") if url.path.startswith(PREFIX + "/") else None
    try:
      if sub == "/health" and method in ("GET", "HEAD"):
        return self._send(200, {"ok": True})
      if sub == "/options" and method == "GET":
        return self._send(200, OPTIONS)
      if sub == "/jobs" and method == "POST":
        user = self._user()
        return self._send(202, self._submit(user))
      if sub and sub.startswith("/jobs/") and sub.count("/") == 2 and method == "GET":
        user = self._user()
        try:
          wait = float((parse_qs(url.query).get("wait") or ["0"])[0])
        except ValueError:
          wait = 0
        return self._send(200, self.service.get(user, sub.split("/")[2], wait))
      raise ApiError(404, "接口不存在，参数说明见 GET /api/expand/options")
    except ApiError as e:
      self._send(e.status, {"error": str(e)})
    except Exception as e:  # 不把内部报错给调用方看，细节在 journalctl -u pim
      print(f"[扩图接口] {method} {url.path} 出错：{type(e).__name__} {e}", file=sys.stderr, flush=True)
      self._send(500, {"error": "服务器出错，请稍后再试"})

  def do_GET(self):
    self._handle("GET")

  def do_POST(self):
    self._handle("POST")

  def do_HEAD(self):
    self._handle("HEAD")

  def do_OPTIONS(self):
    self._send(204, None)

  def log_message(self, fmt, *args):
    # 只记方法、路径、状态码和 IP，不记请求体和请求头（含密钥）
    print(f"[扩图接口] {self._client_ip()} {fmt % args}", file=sys.stderr, flush=True)


def make_server(service: Service, host: str = HOST, port: int = PORT) -> ThreadingHTTPServer:
  server = ThreadingHTTPServer((host, port), Handler)
  server.daemon_threads = True
  server.service = service
  return server


_server = None
_start_lock = threading.Lock()


def start(get_quick, get_dam):
  """在网站进程里起接口（重复调用只起一次）；端口被占用时只打印，不影响网站"""
  global _server
  with _start_lock:
    if _server is not None:
      return
    try:
      _server = make_server(Service(get_quick, get_dam))
    except OSError as e:
      _server = False
      print(f"[扩图接口] 监听 {HOST}:{PORT} 失败，接口不可用：{e}", file=sys.stderr, flush=True)
      return
    threading.Thread(target=_server.serve_forever, name="expand-api", daemon=True).start()
    print(f"[扩图接口] 监听 http://{HOST}:{PORT}{PREFIX}/", file=sys.stderr, flush=True)

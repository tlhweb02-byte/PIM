"""Figma 插件的账号接口：让 rako.im 的注册用户在插件里直接登录（浣客·图层搬家、浣客·妙笔排图）。

Streamlit 不能提供普通的 HTTP 接口，所以单独起一个小服务（只用标准库，不加依赖）：
- systemd `pim-api.service` → `python plugin_api.py`，只监听 127.0.0.1:8502；
- nginx 把 https://rako.im/api/plugin/ 反向代理过来（配置见 deploy/nginx-pim-api.conf）。

账号与网站是同一套（modules/auth.py、data/users.db）：
- POST /api/plugin/login     {username, password}                     → {token, user, expires_at}
- POST /api/plugin/register  {username, password, confirm, invite}    → {token, user, expires_at}
- GET  /api/plugin/me        Authorization: Bearer <token>             → {user}
- POST /api/plugin/logout    Authorization: Bearer <token>             → {ok}
- GET  /api/plugin/health                                              → {ok}
- GET  /api/plugin/update/<插件>                                       → 最新版本信息（热更新，不需要登录）
- GET  /api/plugin/update/<插件>/app.js | ui.html                       → 新版本文件
- GET  /api/plugin/scene/<文件名>                                       → 表格转化上传的场景图（暂存 7 天，modules/scene_store.py）
- POST /api/plugin/scene     Authorization: Bearer <token>，请求体是图片本身 → {url, expires_at}
                             给本机小工具（tools/scene_uploader.py）从公司共享盘自动上传；请求体上限 15MB（nginx 单独放宽）
出错时返回 {error: "中文提示"}。

热更新：插件的启动器（FigmaPSD 仓库 src/loader.ts，妙笔排图照搬了同一份）每次打开时运行本机已下载的最新版本，
界面向这里查询新版本、下载 app.js（主线程代码）+ ui.html 并按 SHA-256 校验。文件就是 figma_plugins/<插件>/
里同步好的那份（tools/sync_figma_plugins.py），所以网站同步了新版本就等于发布了更新，不用重启本服务。
妙笔排图的 ui.html 在同步时已经用 mod_figma.scrub() 清空了预填的表格 ID 和 API Key，这里发出去的就是清空后的那份。

插件界面跑在 Figma 的 iframe 里（Origin 为 null），带不了 Cookie，所以用 Bearer 令牌；
令牌和网站登录一样存在 sessions 表（只存 SHA-256 摘要），30 天有效，改密码后失效。

作品集 /cv、/cv2、/cv3 的访问口令也由本服务处理（逻辑在 modules/cv_gate.py，nginx 配置见 deploy/nginx-pim-cv.conf、nginx-pim-cv2.conf、nginx-pim-cv3.conf）：
- GET  /_cv/check    nginx auth_request 的内部子请求（外部访问不到）：204 放行 / 401 未解锁
- GET  /cv... /cv2... /cv3...  nginx 在 401 时转过来的原网址 → 口令页（HTML，状态 401）
- POST /cv/unlock    口令页表单 → 对了 303 跳回并写 Cookie pim_cv（/cv、/cv2、/cv3 各一份），错了重新显示口令页
这几个不走 /api/plugin/ 前缀，也不加 CORS 头。
"""
import hashlib
import json
import os
import sys
import threading
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from modules import auth, cv_gate, scene_store

PREFIX = "/api/plugin"
CV_CHECK = "/_cv/check"  # 作品集口令检查，只由 nginx 的 auth_request 内部调用
HOST = os.environ.get("PIM_API_HOST", "127.0.0.1")
PORT = int(os.environ.get("PIM_API_PORT", "8502"))
MAX_BODY = 4096  # 登录 / 注册的请求体很小，多了直接拒绝
MAX_TOKEN = 128
IP_LIMIT, IP_WINDOW = 20, 600  # 同一 IP 10 分钟内最多 20 次登录 / 注册（另有 auth 里按用户名的锁定）

SCENE_DAILY = 300  # 每个账号 24 小时内最多上传的场景图张数（只存内存）
_scene_hits = {}  # 用户 id -> [次数, 窗口开始时间]

_hits = {}  # IP -> [本窗口次数, 窗口开始时间]
_hits_lock = threading.Lock()

PLUGINS_DIR = Path(__file__).resolve().parent / "figma_plugins"
# 支持热更新的插件及下发的文件（浣客·图层搬家 v1.9.0 起、浣客·妙笔排图 v1.3.0 起、浣客·表格转稿 v1.1.0 起、浣客·切图命名 v1.1.0 起）
UPDATE_FILES = {"figma2psd": ("app.js", "ui.html"), "product-image": ("app.js", "ui.html"),
                "table-to-figma": ("app.js", "ui.html"), "slice-naming": ("app.js", "ui.html")}
_files = {}  # 路径 -> (mtime_ns, 大小, 内容, sha256)，文件变了自动换
_files_lock = threading.Lock()


class ApiError(Exception):
  def __init__(self, status: int, message: str):
    super().__init__(message)
    self.status = status


def _rate_limit(ip: str):
  now = time.time()
  with _hits_lock:
    count, start = _hits.get(ip, (0, now))
    if now - start > IP_WINDOW:
      count, start = 0, now
    if count >= IP_LIMIT:
      raise ApiError(429, f"尝试次数过多，请 {IP_WINDOW // 60} 分钟后再试")
    _hits[ip] = [count + 1, start]


def _session_payload(user: dict) -> dict:
  token = auth.create_session(user["id"], remember=True)
  return {"token": token, "user": _public(user), "expires_at": int(time.time() + auth.SESSION_DAYS * 86400)}


def _public(user: dict) -> dict:
  return {"id": user["id"], "username": user["username"], "created_at": int(user["created_at"])}


def _text(body: dict, key: str) -> str:
  value = body.get(key, "")
  if not isinstance(value, str):
    raise ApiError(400, "请求格式不正确")
  return value


# ---------------------------------------------------------------- 各接口
def do_login(body: dict, ip: str, token: str) -> dict:
  _rate_limit(ip)
  try:
    user = auth.login(_text(body, "username"), _text(body, "password"))
  except ValueError as e:
    raise ApiError(401, str(e)) from None
  return _session_payload(user)


def do_register(body: dict, ip: str, token: str) -> dict:
  _rate_limit(ip)
  password = _text(body, "password")
  confirm = _text(body, "confirm") if "confirm" in body else password
  try:
    user = auth.register(_text(body, "username"), password, confirm, _text(body, "invite"))
  except ValueError as e:
    raise ApiError(400, str(e)) from None
  return _session_payload(user)


def do_me(body: dict, ip: str, token: str) -> dict:
  user = auth.user_from_token(token)
  if not user:
    raise ApiError(401, "登录已过期，请重新登录")
  return {"user": _public(user)}


def do_logout(body: dict, ip: str, token: str) -> dict:
  auth.delete_session(token)
  return {"ok": True}


def do_health(body: dict, ip: str, token: str) -> dict:
  return {"ok": True}


# ---------------------------------------------------------------- 热更新
def _plugin_file(slug: str, name: str):
  """(内容, sha256)；同步脚本写新文件后按修改时间自动重新读"""
  path = PLUGINS_DIR / slug / name
  try:
    st = path.stat()
  except FileNotFoundError:
    raise ApiError(404, "暂无可用更新") from None
  key = (st.st_mtime_ns, st.st_size)
  with _files_lock:
    hit = _files.get(path)
    if hit and hit[0] == key:
      return hit[1], hit[2]
  data = path.read_bytes()
  sha = hashlib.sha256(data).hexdigest()
  with _files_lock:
    _files[path] = (key, data, sha)
  return data, sha


def update_info(slug: str) -> dict:
  if slug not in UPDATE_FILES:
    raise ApiError(404, "这个插件不支持在线更新")
  try:
    source = json.loads((PLUGINS_DIR / slug / "SOURCE.json").read_text(encoding="utf-8"))
  except (FileNotFoundError, json.JSONDecodeError):
    raise ApiError(404, "暂无可用更新") from None
  info = {"version": source.get("version", ""), "commit": source.get("commit", ""), "date": source.get("date", ""),
          "manifest_sha256": _plugin_file(slug, "manifest.json")[1]}
  for name in UPDATE_FILES[slug]:
    data, sha = _plugin_file(slug, name)
    info[name.split(".")[0]] = {"url": f"{PREFIX}/update/{slug}/{name}", "sha256": sha, "size": len(data)}
  if source.get("min_loader"):
    info["min_loader"] = int(source["min_loader"])
  return info


ROUTES = {
  ("POST", "/login"): do_login,
  ("POST", "/register"): do_register,
  ("GET", "/me"): do_me,
  ("POST", "/logout"): do_logout,
  ("GET", "/health"): do_health,
}


# ---------------------------------------------------------------- HTTP
class Handler(BaseHTTPRequestHandler):
  server_version = "rako-plugin-api"
  sys_version = ""
  protocol_version = "HTTP/1.1"

  def _client_ip(self) -> str:
    # 只监听本机，请求都来自 nginx；真实 IP 在 X-Real-IP
    return (self.headers.get("X-Real-IP") or self.client_address[0]).strip()

  def _cors(self):
    # 插件 iframe 的 Origin 是 null，只能放开 *；不用 Cookie，所以不会被别的网站借用登录状态
    self.send_header("Access-Control-Allow-Origin", "*")
    self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
    self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type")
    self.send_header("Access-Control-Max-Age", "600")

  def _send(self, status: int, payload: dict | None):
    data = b"" if payload is None else json.dumps(payload, ensure_ascii=False).encode()
    self._send_raw(status, data, "application/json; charset=utf-8" if payload is not None else None)

  def _send_raw(self, status: int, data: bytes, content_type: str | None, cors: bool = True, headers=(),
                cache: str = "no-store"):
    self.send_response(status)
    if cors:
      self._cors()
    self.send_header("Cache-Control", cache)
    if content_type:
      self.send_header("Content-Type", content_type)
      self.send_header("X-Content-Type-Options", "nosniff")
    for k, v in headers:
      self.send_header(k, v)
    self.send_header("Content-Length", str(len(data)))
    self.end_headers()
    if self.command != "HEAD":
      self.wfile.write(data)

  def _token(self) -> str:
    header = self.headers.get("Authorization", "")
    scheme, _, value = header.partition(" ")
    value = value.strip()
    if scheme.lower() != "bearer" or not value or len(value) > MAX_TOKEN:
      return ""
    return value

  def _raw_body(self) -> bytes:
    try:
      length = int(self.headers.get("Content-Length") or 0)
    except ValueError:
      raise ApiError(400, "请求格式不正确") from None
    if length > MAX_BODY:
      self.close_connection = True  # 没读走的请求体会搅乱同一连接上的下一个请求
      raise ApiError(413, "请求内容过大")
    return self.rfile.read(length) if length > 0 else b""

  def _body(self) -> dict:
    raw = self._raw_body()
    if not raw:
      return {}
    try:
      body = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError):
      raise ApiError(400, "请求格式不正确") from None
    if not isinstance(body, dict):
      raise ApiError(400, "请求格式不正确")
    return body

  # ------------------------------------------------ 作品集口令（modules/cv_gate.py）
  def _cv(self, method: str, path: str):
    try:
      if path == CV_CHECK:
        ok = cv_gate.allowed(self.headers.get("Cookie", ""))
        return self._send_raw(204 if ok else 401, b"", None, cors=False)
      if path == "/cv/unlock" and method == "POST":
        return self._cv_unlock()
      return self._cv_gate(401, self.path)
    except ApiError as e:
      return self._send_raw(e.status, str(e).encode(), "text/plain; charset=utf-8", cors=False)
    except Exception as e:  # secrets.toml 写坏等：返回 500，nginx 不会放行
      print(f"[作品集口令] {method} {path} 出错：{type(e).__name__} {e}", file=sys.stderr, flush=True)
      return self._send_raw(500, "服务器出错，请稍后再试".encode(), "text/plain; charset=utf-8", cors=False)

  def _cv_gate(self, status: int, next_path: str, error: str = ""):
    data = cv_gate.gate_html(next_path, error).encode()
    headers = (("Content-Security-Policy", cv_gate.GATE_CSP), ("X-Robots-Tag", "noindex"),
               ("Referrer-Policy", "same-origin"))
    return self._send_raw(status, data, "text/html; charset=utf-8", cors=False, headers=headers)

  def _cv_unlock(self):
    form = parse_qs(self._raw_body().decode("utf-8", "replace"), max_num_fields=10)
    next_path = cv_gate.safe_next((form.get("next") or ["/cv"])[0])
    error = cv_gate.try_password((form.get("password") or [""])[0], self._client_ip())
    if error:
      return self._cv_gate(401, next_path, error)
    token = cv_gate.make_token(cv_gate.password())
    return self._send_raw(303, b"", None, cors=False,
                          headers=(("Location", next_path), *(("Set-Cookie", cv_gate.set_cookie_header(token, p)) for p in cv_gate.PATHS)))

  def _handle(self, method: str):
    path = urlsplit(self.path).path
    if path == CV_CHECK or cv_gate.covers(path):
      return self._cv(method, path)
    if not path.startswith(PREFIX + "/"):
      return self._send(404, {"error": "接口不存在"})
    sub = path[len(PREFIX):].rstrip("/") or "/"
    try:
      if method == "GET" and sub.startswith("/update/"):
        return self._update(sub.split("/")[2:])
      if method == "POST" and sub == "/scene":
        return self._scene_upload()
      if method in ("GET", "HEAD") and sub.startswith("/scene/"):
        return self._scene(sub[len("/scene/"):])
      route = ROUTES.get((method, sub))
      if route is None:
        raise ApiError(404, "接口不存在")
      body = self._body() if method == "POST" else {}
      self._send(200, route(body, self._client_ip(), self._token()))
    except ApiError as e:
      self._send(e.status, {"error": str(e)})
    except Exception as e:  # 不把内部报错给客户端看，细节在 journalctl -u pim-api
      print(f"[插件接口] {method} {path} 出错：{type(e).__name__} {e}", file=sys.stderr, flush=True)
      self._send(500, {"error": "服务器出错，请稍后再试"})

  def _update(self, parts: list):
    if len(parts) == 1:
      return self._send(200, update_info(parts[0]))
    if len(parts) == 2 and parts[0] in UPDATE_FILES and parts[1] in UPDATE_FILES[parts[0]]:
      # 一律按纯文本发：只给插件的脚本读取，不让 ui.html 在 rako.im 域名下被当成网页打开
      return self._send_raw(200, _plugin_file(*parts)[0], "text/plain; charset=utf-8")
    raise ApiError(404, "接口不存在")

  def _scene(self, name: str):
    """场景图：内容哈希命名、不会变，浏览器可缓存一天；过期或不存在返回 404"""
    hit = scene_store.load(name)
    if hit is None:
      raise ApiError(404, "图片不存在或已过期（场景图只保留 7 天）")
    data, content_type = hit
    return self._send_raw(200, data, content_type, cache="public, max-age=86400")

  def _scene_upload(self):
    """本机小工具上传场景图：要登录令牌（网站 / 插件 / 小工具登录都行），请求体就是图片"""
    user = auth.user_from_token(self._token())
    if not user:
      self.close_connection = True  # 请求体没读，不能复用这个连接
      raise ApiError(401, "请先登录 rako.im 账号")
    try:
      length = int(self.headers.get("Content-Length") or 0)
    except ValueError:
      length = -1
    if length <= 0:
      self.close_connection = True
      raise ApiError(400, "没有收到图片")
    if length > scene_store.MAX_BYTES:
      self.close_connection = True
      raise ApiError(413, f"图片不能超过 {scene_store.MAX_BYTES // 1024 // 1024}MB")
    now = time.time()
    with _hits_lock:
      count, start = _scene_hits.get(user["id"], (0, now))
      if now - start > 86400:
        count, start = 0, now
      if count >= SCENE_DAILY:
        self.close_connection = True
        raise ApiError(429, f"今天上传的场景图已达 {SCENE_DAILY} 张，请明天再试")
      _scene_hits[user["id"]] = [count + 1, start]
    data = self.rfile.read(length)
    try:
      url = scene_store.save(data)
    except ValueError as e:
      raise ApiError(400, str(e)) from None
    print(f"[插件接口] {user['username']} 上传场景图 {url.rsplit('/', 1)[1]}（{len(data) // 1024}KB）", file=sys.stderr, flush=True)
    return self._send(200, {"url": url, "expires_at": int(now + scene_store.KEEP_DAYS * 86400),
                            "keep_days": scene_store.KEEP_DAYS})

  def do_GET(self):
    self._handle("GET")

  def do_POST(self):
    self._handle("POST")

  def do_HEAD(self):
    self._handle("HEAD")

  def do_OPTIONS(self):
    self._send(HTTPStatus.NO_CONTENT, None)

  def log_message(self, fmt, *args):
    # 只记方法、路径、状态码和 IP，不记请求体（含密码）
    if urlsplit(getattr(self, "path", "")).path == CV_CHECK:
      return  # 作品集每个文件都要检查一次，不记，免得刷屏
    print(f"[插件接口] {self._client_ip()} {fmt % args}", file=sys.stderr, flush=True)


def _cleanup_scenes():
  """每小时删一次过期场景图（网站上传时也会顺手清理，这里兜底没人上传的时候）"""
  while True:
    try:
      n = scene_store.cleanup()
      if n:
        print(f"[插件接口] 清理过期场景图 {n} 张", file=sys.stderr, flush=True)
    except Exception as e:
      print(f"[插件接口] 清理场景图出错：{type(e).__name__} {e}", file=sys.stderr, flush=True)
    time.sleep(3600)


def make_server(host: str = HOST, port: int = PORT) -> ThreadingHTTPServer:
  server = ThreadingHTTPServer((host, port), Handler)
  server.daemon_threads = True
  return server


if __name__ == "__main__":
  if not auth.invite_code():
    print("[插件接口] 没有配置 INVITE_CODE，插件里暂不开放注册（登录不受影响）", file=sys.stderr, flush=True)
  srv = make_server()
  threading.Thread(target=_cleanup_scenes, daemon=True, name="scene-cleanup").start()
  print(f"[插件接口] 监听 http://{HOST}:{PORT}{PREFIX}/", file=sys.stderr, flush=True)
  try:
    srv.serve_forever()
  except KeyboardInterrupt:
    pass

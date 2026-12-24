"""作品集 /cv、/cv2、/cv3 的访问口令（用户要求，2026-12-07，做法借鉴 /vpn）。

/cv 是 nginx 直接提供的静态网页，不经过 Streamlit，所以口令门放在 nginx：
- 每个 /cv 请求先由 `auth_request` 问 plugin_api.py（pim-api，127.0.0.1:8502）的 /_cv/check：
  204 放行，401 时 nginx 转到口令页（同一服务的 gate_html）；
- 口令页的表单 POST /cv/unlock，口令对了写 Cookie `pim_cv` 并跳回原网址。

/cv2、/cv3（作品集第二、三版，2026-12-24）共用同一个口令、检查接口和口令页；Cookie 按路径 /cv、/cv2、/cv3 各写一份，
输一次三个网址都能看，也不会把 Cookie 发给主站的其他页面。

放行条件（任一即可）：
1. 没有配置口令（secrets.toml 的 [cv] password 为空）—— 作品集对所有人公开，和加口令前一样；
2. Cookie `pim_cv` 是有效签名（输对口令后 30 天内免重输）；
3. Cookie `pim_session` 是网站 longhui 账号的有效登录（用户要求：只有 longhui 免口令，其他注册用户也要输）。

口令读 .streamlit/secrets.toml（按修改时间缓存，改了口令不用重启）：

    [cv]
    password = "访问口令"

签名密钥在 data/cv_cookie.key（不入库，权限 600）；口令参与签名，改口令或删掉密钥文件，所有人都要重输。
同一 IP 连续输错 5 次锁 10 分钟（只存内存，重启 pim-api 即清空）。

只用标准库 + modules.auth，不要在这里导入 mod_pc（会带上 paramiko 等，pim-api 限制 200M 内存）。
"""
import hashlib
import hmac
import html
import os
import re
import secrets as pysecrets
import threading
import time
import tomllib
from pathlib import Path
from urllib.parse import urlsplit

from modules import auth

ROOT = Path(__file__).resolve().parent.parent
SECRETS_PATH = ROOT / ".streamlit" / "secrets.toml"
KEY_PATH = ROOT / "data" / "cv_cookie.key"  # Cookie 签名密钥，不入库
COOKIE = "pim_cv"
PATHS = ("/cv", "/cv2", "/cv3")  # 用同一个口令的网址，Cookie 每个路径写一份
UNLOCK_DAYS = 30  # 输对口令后，同一浏览器多少天内不用再输
MAX_FAILS, LOCK_SECONDS = 5, 600  # 同一 IP 连续输错 5 次锁 10 分钟
OWNER = "longhui"  # 免口令的网站账号，与 mod_pc.OWNER 相同（test_cv_gate 会核对）
MAX_COOKIE = 256

_fails = {}  # IP -> [失败次数, 第一次失败时间]，只存内存
_lock = threading.Lock()
_secrets_cache = [None, ""]  # [(mtime_ns, size, 读取时间), 口令]
SECRETS_TTL = 10  # 修改时间和大小都没变时（同一瞬间改成等长口令），最多 10 秒也会重新读
NEXT_RE = re.compile(r"/cv[23]?(?:/[A-Za-z0-9._~/-]*)?")


# ---------------------------------------------------------------- 口令与签名 Cookie
def password() -> str:
  """当前口令；空字符串表示没加口令。secrets.toml 写坏时抛异常（nginx 返回 500，不会放行）。"""
  try:
    st = SECRETS_PATH.stat()
  except FileNotFoundError:
    return ""
  key, now = (st.st_mtime_ns, st.st_size), time.monotonic()
  with _lock:
    hit = _secrets_cache[0]
    if hit and hit[:2] == key and now - hit[2] < SECRETS_TTL:
      return _secrets_cache[1]
  with open(SECRETS_PATH, "rb") as f:
    cfg = tomllib.load(f).get("cv", {})
  value = str(cfg.get("password", "") if isinstance(cfg, dict) else "").strip()
  with _lock:
    _secrets_cache[:] = [(*key, now), value]
  return value


def _cookie_key() -> bytes:
  """读取签名密钥，第一次使用时生成（权限 600）"""
  with _lock:
    try:
      return KEY_PATH.read_bytes()
    except FileNotFoundError:
      KEY_PATH.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
      key = pysecrets.token_bytes(32)
      with os.fdopen(os.open(KEY_PATH, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as f:
        f.write(key)
      return key


def _sign(expires: int, pw: str) -> str:
  # 口令参与签名：改了口令，以前发出去的 Cookie 全部失效
  msg = f"cv|{expires}|{hashlib.sha256(pw.encode()).hexdigest()}"
  return hmac.new(_cookie_key(), msg.encode(), hashlib.sha256).hexdigest()


def make_token(pw: str, now=None) -> str:
  expires = int((time.time() if now is None else now) + UNLOCK_DAYS * 86400)
  return f"{expires}.{_sign(expires, pw)}"


def check_token(token, pw: str, now=None) -> bool:
  try:
    expires, sig = token.split(".")
    expires = int(expires)
    ok = hmac.compare_digest(sig.encode(), _sign(expires, pw).encode())
  except (AttributeError, ValueError):
    return False
  return ok and expires > (time.time() if now is None else now)


def covers(path: str) -> bool:
  """是不是作品集的网址：/cv、/cv2、/cv3 和它们下面的文件（/cvx 之类不算）"""
  return any(path == p or path.startswith(p + "/") for p in PATHS)


def set_cookie_header(token: str, path: str = "/cv") -> str:
  # 只发给该路径下的请求（Path=/cv 不包含 /cv2、/cv3，所以要各写一份）；HttpOnly：页面脚本用不到它
  return f"{COOKIE}={token}; Path={path}; Max-Age={UNLOCK_DAYS * 86400}; SameSite=Lax; Secure; HttpOnly"


def parse_cookies(header: str) -> dict:
  """宽松解析 Cookie 请求头（SimpleCookie 遇到一个不规范的 Cookie 会整个丢掉）"""
  out = {}
  for part in (header or "").split(";"):
    name, sep, value = part.strip().partition("=")
    if sep and name and name not in out:
      out[name] = value.strip().strip('"')
  return out


def is_owner_session(token) -> bool:
  if not isinstance(token, str) or not token or len(token) > MAX_COOKIE:
    return False
  user = auth.user_from_token(token)
  return bool(user) and user["username"] == OWNER


def allowed(cookie_header: str) -> bool:
  pw = password()
  if not pw:
    return True
  cookies = parse_cookies(cookie_header)
  token = cookies.get(COOKIE)
  if token and len(token) <= MAX_COOKIE and check_token(token, pw):
    return True
  return is_owner_session(cookies.get(auth.COOKIE))


def try_password(pw: str, ip: str, now=None) -> str:
  """返回空字符串表示口令正确，否则返回提示文字"""
  now = time.time() if now is None else now
  real = password()
  with _lock:
    for k in [k for k, (_, first) in _fails.items() if now - first > LOCK_SECONDS]:
      del _fails[k]
    count, first = _fails.get(ip, (0, now))
    if count >= MAX_FAILS:
      return f"口令错误次数过多，请 {LOCK_SECONDS // 60} 分钟后再试"
    if real and hmac.compare_digest(pw.encode(), real.encode()):
      _fails.pop(ip, None)
      return ""
    _fails[ip] = [count + 1, first]
  return "口令不正确"


def safe_next(value) -> str:
  """跳回的地址只能是 /cv、/cv2、/cv3 下的路径，防止被拿来跳到别的网站"""
  path = urlsplit(value if isinstance(value, str) else "").path
  if NEXT_RE.fullmatch(path) and "//" not in path and ".." not in path and path != "/cv/unlock":
    return path
  return "/cv"


# ---------------------------------------------------------------- 口令页
GATE_CSP = ("default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:; "
            "form-action 'self'; frame-ancestors 'none'; base-uri 'none'")

_GATE = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>龙辉 · 设计作品集</title><meta name="robots" content="noindex"><meta name="theme-color" content="#f1f5fb">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='9' fill='%232c72fd'/%3E%3Cpath d='M9 7h4v14h10v4H9z' fill='%23fff'/%3E%3C/svg%3E">
<script>(function(d){var t;try{t=localStorage.getItem("rako_theme")}catch(e){}if(t==="dark"){d.dataset.theme="dark";document.querySelector("meta[name=theme-color]").content="#0d0f14"}})(document.documentElement)</script>
<style>
:root{--bg:#f1f5fb;--card:#fff;--ink:#14171f;--mut:#5b6272;--line:#d5dbe6;--blue:#2c72fd;--err:#c22a1f;color-scheme:light}
html[data-theme=dark]{--bg:#0d0f14;--card:#191d27;--ink:#f2f3f6;--mut:#a4abba;--line:#343a48;--blue:#5b93ff;--err:#ff8a80;color-scheme:dark}
*{box-sizing:border-box}
body{margin:0;min-height:100vh;min-height:100dvh;display:grid;place-items:center;padding:24px;background:var(--bg);color:var(--ink);
font:16px/1.6 -apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei","Noto Sans SC",sans-serif}
main{width:100%;max-width:400px;background:var(--card);border-radius:24px;padding:40px 32px 32px;box-shadow:0 12px 40px rgba(20,30,60,.08),inset 0 0 0 1px var(--line)}
.ic{width:52px;height:52px;border-radius:16px;display:grid;place-items:center;background:var(--blue);color:#fff;margin-bottom:20px}
.ic svg{width:26px;height:26px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
h1{font-size:24px;line-height:1.3;margin:0 0 6px;font-weight:600}
p{margin:0;color:var(--mut);font-size:15px}
form{margin-top:28px}
label{display:block;font-size:14px;font-weight:500;margin-bottom:8px}
input{width:100%;height:48px;border-radius:12px;border:1px solid var(--line);background:transparent;color:var(--ink);padding:0 14px;font:inherit;font-size:17px;letter-spacing:.12em}
input:focus{outline:2px solid var(--blue);outline-offset:1px;border-color:transparent}
button{margin-top:14px;width:100%;height:48px;border:0;border-radius:999px;background:var(--ink);color:var(--bg);font:inherit;font-weight:600;cursor:pointer}
button:hover{opacity:.88}button:focus-visible,a:focus-visible{outline:2px solid var(--blue);outline-offset:2px}
.err{margin-top:12px;color:var(--err);font-size:14px}
.tip{margin-top:16px;font-size:13px}
.back{display:inline-flex;align-items:center;min-height:44px;margin-top:8px;color:var(--mut);font-size:14px;text-decoration:none}
.back:hover{color:var(--ink)}
</style></head>
<body><main>
<div class="ic" aria-hidden="true"><svg viewBox="0 0 24 24"><rect x="4.5" y="10.5" width="15" height="10" rx="2.5"/><path d="M8 10.5V7.5a4 4 0 0 1 8 0v3"/></svg></div>
<h1>龙辉 · 设计作品集</h1>
<p>作品集需要访问口令才能查看。</p>
<form method="post" action="/cv/unlock">
<input type="hidden" name="next" value="{next}">
<label for="pw">访问口令</label>
<input id="pw" name="password" type="password" autocomplete="current-password" required autofocus maxlength="128" placeholder="输入口令">
{error}<button type="submit">进入</button>
</form>
<p class="tip">输入一次后，这个浏览器 {days} 天内不用再输。</p>
<a class="back" href="/">← 返回主站</a>
</main></body></html>
"""


def gate_html(next_path: str = "/cv", error: str = "") -> str:
  err = f'<p class="err" role="alert">{html.escape(error)}</p>\n' if error else ""
  return (_GATE.replace("{next}", html.escape(safe_next(next_path), quote=True))
          .replace("{error}", err).replace("{days}", str(UNLOCK_DAYS)))

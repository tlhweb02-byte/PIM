"""网站账号：邀请码注册、用户名密码登录、Cookie 保持登录。

- 账号存在 data/users.db（SQLite），密码用 scrypt 加盐哈希，登录令牌只存 SHA-256 摘要；
- 邀请码读 secrets.toml 的 INVITE_CODE，没配置时关闭注册；
- 登录后写入 Cookie（30 天），刷新页面自动恢复；退出登录时令牌在服务端作废。
"""
import hashlib
import hmac
import os
import re
import secrets
import sqlite3
import threading
import time
from contextlib import closing
from pathlib import Path

import streamlit as st

from modules import users_sheet

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "users.db"
COOKIE = "pim_session"
SESSION_DAYS = 30  # 勾选「30 天内免登录」时的有效期
SHORT_SESSION_HOURS = 12  # 不勾选时：关闭浏览器即失效，服务端最多保留 12 小时
USERNAME_RE = re.compile(r"(?=.{2,20}$)[A-Za-z0-9_一-龥]+(?: [A-Za-z0-9_一-龥]+)*")  # 中间可以有单个空格
MIN_PASSWORD, MAX_PASSWORD = 6, 128
MAX_FAILS, LOCK_SECONDS = 5, 600  # 同一用户名连续输错 5 次锁 10 分钟

_fails = {}  # 用户名（小写） -> [失败次数, 第一次失败时间]
_fails_lock = threading.Lock()


# ---------------------------------------------------------------- 存储
def _connect():
  DB_PATH.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
  conn = sqlite3.connect(DB_PATH, timeout=10)
  os.chmod(DB_PATH, 0o600)  # 含密码哈希与登录令牌，只允许运行网站的用户读写
  conn.row_factory = sqlite3.Row
  conn.execute("""CREATE TABLE IF NOT EXISTS users (
      id INTEGER PRIMARY KEY,
      username TEXT NOT NULL UNIQUE COLLATE NOCASE,
      pw_hash TEXT NOT NULL,
      created_at REAL NOT NULL,
      last_login REAL)""")
  conn.execute("""CREATE TABLE IF NOT EXISTS sessions (
      token_hash TEXT PRIMARY KEY,
      user_id INTEGER NOT NULL,
      expires_at REAL NOT NULL)""")
  return conn


def _user(row):
  return {"id": row["id"], "username": row["username"], "created_at": row["created_at"]}


def hash_password(password: str) -> str:
  salt = secrets.token_bytes(16)
  digest = hashlib.scrypt(password.encode(), salt=salt, n=2 ** 14, r=8, p=1)
  return f"scrypt${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
  try:
    _, salt, digest = stored.split("$")
    got = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2 ** 14, r=8, p=1)
    return hmac.compare_digest(got.hex(), digest)
  except Exception:
    return False


_DUMMY_HASH = hash_password(secrets.token_hex(8))  # 用户不存在时也算一次哈希，避免靠耗时猜用户名


def _token_hash(token: str) -> str:
  return hashlib.sha256(token.encode()).hexdigest()


def invite_code() -> str:
  try:
    return str(st.secrets.get("INVITE_CODE", "") or "")
  except Exception:
    return ""


# ---------------------------------------------------------------- 账号操作
def check_new_password(password: str, confirm: str = None) -> str:
  if len(password or "") < MIN_PASSWORD:
    return f"密码至少 {MIN_PASSWORD} 位"
  if len(password) > MAX_PASSWORD:
    return f"密码不能超过 {MAX_PASSWORD} 位"
  if confirm is not None and password != confirm:
    return "两次输入的密码不一致"
  return ""


def normalize_username(username: str) -> str:
  """去掉首尾空格，连续空格（含全角空格）合并成一个；注册和登录都先规范化"""
  return " ".join((username or "").split())


def register(username: str, password: str, confirm: str, code: str) -> dict:
  """注册成功返回用户；失败抛 ValueError（提示文字）"""
  expected = invite_code()
  if not expected:
    raise ValueError("暂未开放注册")
  if not hmac.compare_digest((code or "").strip().encode(), expected.encode()):
    raise ValueError("邀请码不正确")
  username = normalize_username(username)
  if not USERNAME_RE.fullmatch(username):
    raise ValueError("用户名为 2～20 位中文、字母、数字、下划线或空格")
  err = check_new_password(password, confirm)
  if err:
    raise ValueError(err)
  try:
    with closing(_connect()) as conn, conn:
      cur = conn.execute("INSERT INTO users (username, pw_hash, created_at) VALUES (?, ?, ?)",
                         (username, hash_password(password), time.time()))
      row = conn.execute("SELECT * FROM users WHERE id = ?", (cur.lastrowid,)).fetchone()
  except sqlite3.IntegrityError:
    raise ValueError("用户名已被注册") from None
  users_sheet.notify()  # 后台同步到 Google 表格，不影响注册
  return _user(row)


def _locked(key: str) -> bool:
  with _fails_lock:
    count, first = _fails.get(key, (0, 0))
    if count and time.time() - first > LOCK_SECONDS:
      _fails.pop(key, None)
      return False
    return count >= MAX_FAILS


def _record_fail(key: str):
  with _fails_lock:
    count, first = _fails.get(key, (0, time.time()))
    _fails[key] = [count + 1, first]


def login(username: str, password: str) -> dict:
  """校验用户名密码，成功返回用户；失败抛 ValueError"""
  username = normalize_username(username)
  key = username.lower()
  if not username or not password:
    raise ValueError("请输入用户名和密码")
  if _locked(key):
    raise ValueError(f"密码错误次数过多，请 {LOCK_SECONDS // 60} 分钟后再试")
  with closing(_connect()) as conn, conn:
    row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    ok = verify_password(password, row["pw_hash"] if row else _DUMMY_HASH) and row is not None
    if ok:
      conn.execute("UPDATE users SET last_login = ? WHERE id = ?", (time.time(), row["id"]))
  if not ok:
    _record_fail(key)
    raise ValueError("用户名或密码错误")
  with _fails_lock:
    _fails.pop(key, None)
  return _user(row)


def change_password(user_id: int, old: str, new: str, confirm: str, keep_token: str = None):
  """修改密码；成功后除当前登录外，其它设备上的登录全部失效"""
  err = check_new_password(new, confirm)
  if err:
    raise ValueError(err)
  with closing(_connect()) as conn, conn:
    row = conn.execute("SELECT pw_hash FROM users WHERE id = ?", (user_id,)).fetchone()
    if not row or not verify_password(old or "", row["pw_hash"]):
      raise ValueError("原密码不正确")
    conn.execute("UPDATE users SET pw_hash = ? WHERE id = ?", (hash_password(new), user_id))
    conn.execute("DELETE FROM sessions WHERE user_id = ? AND token_hash != ?",
                 (user_id, _token_hash(keep_token) if keep_token else ""))


def create_session(user_id: int, remember: bool = True) -> str:
  """remember=True：30 天免登录；否则只在本次浏览器打开期间有效（服务端最多保留 SHORT_SESSION_HOURS）"""
  token = secrets.token_urlsafe(32)
  now = time.time()
  ttl = SESSION_DAYS * 86400 if remember else SHORT_SESSION_HOURS * 3600
  with closing(_connect()) as conn, conn:
    conn.execute("DELETE FROM sessions WHERE expires_at < ?", (now,))
    conn.execute("INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (?, ?, ?)",
                 (_token_hash(token), user_id, now + ttl))
  return token


def user_from_token(token: str):
  if not token:
    return None
  with closing(_connect()) as conn:
    row = conn.execute("""SELECT u.* FROM sessions s JOIN users u ON u.id = s.user_id
                          WHERE s.token_hash = ? AND s.expires_at > ?""", (_token_hash(token), time.time())).fetchone()
  return _user(row) if row else None


def delete_session(token: str):
  if token:
    with closing(_connect()) as conn, conn:
      conn.execute("DELETE FROM sessions WHERE token_hash = ?", (_token_hash(token),))


# ---------------------------------------------------------------- 页面状态
def cookie_string(value: str, max_age) -> str:
  """max_age=None 为会话 Cookie（关闭浏览器失效），0 为删除"""
  age = "" if max_age is None else f" max-age={int(max_age)};"
  return f"{COOKIE}={value}; path=/;{age} SameSite=Lax"


def _set_cookie(value: str, max_age):
  # 令牌只含 URL 安全字符，可以直接拼进脚本
  st.html(f"<script>document.cookie = '{cookie_string(value, max_age)}';</script>", unsafe_allow_javascript=True)


def sync_cookie():
  """把登录 / 退出产生的 Cookie 变化写到浏览器（每次运行页面时调用）"""
  op = st.session_state.pop("auth_cookie_op", None)
  if op:
    _set_cookie(*op)


def current_user():
  """当前登录用户；页面刷新后用 Cookie 里的令牌恢复"""
  state = st.session_state
  if state.get("auth_user"):
    return state["auth_user"]
  try:
    token = st.context.cookies.get(COOKIE)
  except Exception:
    token = None
  user = user_from_token(token) if isinstance(token, str) and token else None
  if user:
    state["auth_user"], state["auth_token"] = user, token
  return user


def _sign_in(user: dict, remember: bool = True):
  token = create_session(user["id"], remember)
  st.session_state.update(auth_user=user, auth_token=token,
                          auth_cookie_op=(token, SESSION_DAYS * 86400 if remember else None))


def logout():
  state = st.session_state
  delete_session(state.pop("auth_token", None))
  state.pop("auth_user", None)
  state["auth_cookie_op"] = ("", 0)


# ---------------------------------------------------------------- 页面
def login_forms():
  """登录 / 注册表单（登录页和访客体验用完后的弹窗共用）"""
  tab_login, tab_reg = st.tabs(["登录", "注册"])
  with tab_login:
    with st.form("auth-login", border=False):
      username = st.text_input("用户名", max_chars=20)
      password = st.text_input("密码", type="password", max_chars=MAX_PASSWORD)
      remember = st.checkbox(f"{SESSION_DAYS} 天内免登录", value=True, key="login_remember",
                             help="公用电脑上请取消勾选，关闭浏览器后需重新登录")
      if st.form_submit_button("登录", type="primary", width="stretch"):
        try:
          user = login(username, password)
        except ValueError as e:
          st.error(str(e))
        else:
          _sign_in(user, remember)
          st.rerun()
  with tab_reg:
    with st.form("auth-register", border=False):
      username = st.text_input("用户名", max_chars=20, help="2～20 位中文、字母、数字、下划线或空格", key="reg_username")
      password = st.text_input("密码", type="password", max_chars=MAX_PASSWORD, help=f"至少 {MIN_PASSWORD} 位",
                               key="reg_password")
      confirm = st.text_input("确认密码", type="password", max_chars=MAX_PASSWORD, key="reg_confirm")
      code = st.text_input("邀请码", key="reg_invite")
      if st.form_submit_button("注册并登录", type="primary", width="stretch"):
        try:
          user = register(username, password, confirm, code)
        except ValueError as e:
          st.error(str(e))
        else:
          _sign_in(user)
          st.rerun()


def render_login():
  # 固定宽度再居中：不随窗口忽宽忽窄，窄窗口自动占满
  with st.container(horizontal_alignment="center"), st.container(width=420):
    st.title("Rako 工作台", anchor=False)
    st.caption("登录后使用；新用户需要邀请码注册。")
    login_forms()


def render_account():
  user = st.session_state.get("auth_user") or {}
  st.title("我的账号", anchor=False)
  st.write(f"用户名：**{user.get('username', '')}**")
  if user.get("created_at"):
    st.caption("注册时间：" + time.strftime("%Y-%m-%d %H:%M", time.localtime(user["created_at"])))
  if st.button("退出登录", icon=":material/logout:"):
    logout()
    st.rerun()

  st.subheader("修改密码", anchor=False)
  with st.form("auth-change-password", clear_on_submit=True, width=480):
    old = st.text_input("原密码", type="password")
    new = st.text_input("新密码", type="password", help=f"至少 {MIN_PASSWORD} 位")
    confirm = st.text_input("确认新密码", type="password")
    if st.form_submit_button("保存"):
      try:
        change_password(user["id"], old, new, confirm, keep_token=st.session_state.get("auth_token"))
        st.success("密码已修改，其它设备上的登录已退出")
      except ValueError as e:
        st.error(str(e))

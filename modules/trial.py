"""访客免费体验：不登录可浏览网站，每项功能免费用一次，之后需用邀请码注册登录。

- 访客身份是随机 Cookie（pim_trial），用量记在服务器 data/trials.db，刷新页面不会重置；
- 清 Cookie / 无痕模式能换新身份，所以再加两道限制：同一 IP 每项功能 30 天内最多 IP_LIMIT 次，
  花宝尊额度的功能全站 24 小时内最多 DAILY_LIMIT 次；
- 失败的体验会退还给访客，但仍计入 IP 和全站次数，避免反复提交失败任务。
"""
import hashlib
import io
import os
import re
import secrets
import sqlite3
import time
import zipfile
from contextlib import closing
from pathlib import Path

import streamlit as st
from PIL import Image

from modules import auth

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "trials.db"
COOKIE = "pim_trial"
COOKIE_DAYS = 365
VISITOR_RE = re.compile(r"[A-Za-z0-9_-]{20,64}")
FEATURES = {"excel": "表格转化", "compress": "图片压缩", "expand": "智能扩图", "dam": "素材生成"}
IP_LIMIT, IP_DAYS = 5, 30
DAILY_LIMIT = {"expand": 30, "dam": 30}  # 花宝尊额度的功能
# 访客文件限制：服务器只有 1.9G 内存，防止压缩炸弹和超大图
MAX_FILES, MAX_BYTES, MAX_PIXELS = 20, 30 * 1024 * 1024, 50_000_000
IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".webp", ".bmp")


# ---------------------------------------------------------------- 存储
def _connect():
  DB_PATH.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
  conn = sqlite3.connect(DB_PATH, timeout=10, isolation_level=None)
  os.chmod(DB_PATH, 0o600)
  conn.execute("""CREATE TABLE IF NOT EXISTS trials (
      id INTEGER PRIMARY KEY,
      visitor TEXT NOT NULL,
      ip TEXT NOT NULL,
      feature TEXT NOT NULL,
      created_at REAL NOT NULL,
      refunded INTEGER NOT NULL DEFAULT 0)""")
  return conn


def _hash(value: str) -> str:
  return hashlib.sha256(value.encode()).hexdigest()


def _reason(conn, feature, visitor, ip, now) -> str:
  """不能体验的原因；空字符串表示可以体验"""
  name = FEATURES[feature]
  one = lambda sql, *args: conn.execute("SELECT COUNT(*) FROM trials WHERE feature = ? AND " + sql,
                                        (feature, *args)).fetchone()[0]
  if one("visitor = ? AND refunded = 0", visitor):
    return f"{name}的免费体验已用完，使用邀请码注册登录后可继续使用。"
  if one("ip = ? AND created_at > ?", ip, now - IP_DAYS * 86400) >= IP_LIMIT:
    return f"当前网络的{name}免费体验次数已用完，使用邀请码注册登录后可继续使用。"
  limit = DAILY_LIMIT.get(feature)
  if limit and one("created_at > ?", now - 86400) >= limit:
    return f"今天的{name}免费体验名额已用完，可明天再来，或使用邀请码注册登录后继续使用。"
  return ""


def check(feature, visitor, ip, now=None) -> str:
  with closing(_connect()) as conn:
    return _reason(conn, feature, _hash(visitor), _hash(ip), time.time() if now is None else now)


def take(feature, visitor, ip, now=None):
  """占用一次体验，返回记录编号；不能体验时返回 None。检查和写入在同一事务里，并发点击也只成功一次"""
  now = time.time() if now is None else now
  v, i = _hash(visitor), _hash(ip)
  with closing(_connect()) as conn:
    conn.execute("BEGIN IMMEDIATE")
    if _reason(conn, feature, v, i, now):
      conn.execute("ROLLBACK")
      return None
    cur = conn.execute("INSERT INTO trials (visitor, ip, feature, created_at) VALUES (?, ?, ?, ?)", (v, i, feature, now))
    conn.execute("COMMIT")
    return cur.lastrowid


def refund(trial_id):
  """任务失败：把体验次数还给访客（仍计入 IP 与全站次数）"""
  if trial_id:
    with closing(_connect()) as conn:
      conn.execute("UPDATE trials SET refunded = 1 WHERE id = ?", (trial_id,))


# ---------------------------------------------------------------- 访客
def is_guest() -> bool:
  return not auth.current_user()


def client_ip() -> str:
  # X-Real-IP 由 nginx 用真实来源地址覆盖，访问者伪造不了
  try:
    return st.context.headers.get("X-Real-IP") or "unknown"
  except Exception:
    return "unknown"


def visitor() -> str:
  state = st.session_state
  if not state.get("trial_visitor"):
    try:
      saved = st.context.cookies.get(COOKIE)
    except Exception:
      saved = None
    if isinstance(saved, str) and VISITOR_RE.fullmatch(saved):
      state["trial_visitor"] = saved
    else:
      state["trial_visitor"] = secrets.token_urlsafe(24)
      state["trial_new"] = True
  return state["trial_visitor"]


def sync_cookie():
  """新访客：把身份写进浏览器（app.py 每次运行都调用，内容不变，不会反复执行）"""
  v = visitor()
  if st.session_state.get("trial_new"):
    st.html(f"<script>document.cookie = '{COOKIE}={v}; path=/; max-age={COOKIE_DAYS * 86400}; "
            "SameSite=Lax; Secure';</script>", unsafe_allow_javascript=True)


def blocked(feature) -> str:
  """当前访客不能使用的原因；已登录或还能体验时为空"""
  return check(feature, visitor(), client_ip()) if is_guest() else ""


def claim(feature):
  return take(feature, visitor(), client_ip())


# ---------------------------------------------------------------- 文件限制
def check_files(files) -> str:
  """访客上传的文件是否超限，files: [(文件名, 字节)]；返回提示文字，空为通过"""
  too_many = f"免费体验一次最多处理 {MAX_FILES} 个文件、{MAX_BYTES // 1024 // 1024}MB"
  total = count = 0
  try:
    for name, data in files:
      low = name.lower()
      if low.endswith((".zip", ".xlsx")):
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
          infos = [i for i in zf.infolist() if not i.is_dir()]
          total += sum(i.file_size for i in infos)
          if low.endswith(".zip"):
            count += len(infos)
          if total > MAX_BYTES or count > MAX_FILES:
            return too_many
          images = [zf.read(i) for i in infos if low.endswith(".zip") and i.filename.lower().endswith(IMAGE_EXTS)
                    and not i.filename.startswith("__MACOSX")]
      else:
        total, count = total + len(data), count + 1
        if total > MAX_BYTES or count > MAX_FILES:
          return too_many
        images = [data] if low.endswith(IMAGE_EXTS) else []
      for img in images:
        with Image.open(io.BytesIO(img)) as im:  # 只读文件头，不解码
          if im.width * im.height > MAX_PIXELS:
            return f"免费体验的图片不能超过 {MAX_PIXELS // 10000} 万像素"
  except Exception:
    return "文件无法读取，请检查是否损坏"
  return ""


# ---------------------------------------------------------------- 页面
@st.dialog("登录 / 注册")
def login_dialog():
  st.caption("登录后使用全部功能；新用户需要邀请码注册。")
  auth.login_forms()


class Banner:
  """页面顶部的体验状态；占用或退还次数后调用 refresh() 更新（已登录时不显示）"""

  def __init__(self, feature):
    self.feature, self.slot, self.has_button = feature, st.empty(), False
    self.reason = ""
    self.refresh()

  def refresh(self):
    if not is_guest():
      return
    self.reason = blocked(self.feature)
    if not self.reason:
      with self.slot.container():
        st.info(f"未登录，可免费体验 1 次{FEATURES[self.feature]}。", icon=":material/redeem:")
    elif not self.has_button:  # 同一次运行里同 key 的按钮只能画一次
      self.has_button = True
      with self.slot.container():
        st.info(self.reason, icon=":material/lock:")
        if st.button("登录 / 注册", key=f"trial-login-{self.feature}", type="primary", icon=":material/login:"):
          login_dialog()
    else:
      with self.slot.container():
        st.info(self.reason, icon=":material/lock:")

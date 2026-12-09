"""给 AI / 脚本用的接口密钥（目前只有智能扩图接口 modules/expand_api.py 用）。

- 每把密钥属于一个网站账号，存在 data/users.db 的 api_keys 表，只存 SHA-256 摘要，原文只在创建时显示一次；
- 密钥以 rk_ 开头，与网站 / 插件的登录令牌区分开；不会过期，作废要手动 revoke；
- 管理用命令行：.venv/bin/python -m tools.api_keys create|list|revoke（见 tools/api_keys.py）。
"""
import secrets
import time
from contextlib import closing

from modules import auth

PREFIX = "rk_"
MAX_KEY = 128


def _connect():
  conn = auth._connect()
  conn.execute("""CREATE TABLE IF NOT EXISTS api_keys (
      id INTEGER PRIMARY KEY,
      user_id INTEGER NOT NULL,
      note TEXT NOT NULL DEFAULT '',
      key_hash TEXT NOT NULL UNIQUE,
      hint TEXT NOT NULL,
      created_at REAL NOT NULL,
      last_used REAL,
      revoked INTEGER NOT NULL DEFAULT 0)""")
  return conn


def create(username: str, note: str = "") -> tuple[str, int]:
  """给用户新建一把密钥，返回 (密钥原文, 编号)；用户不存在时报 ValueError"""
  with closing(_connect()) as conn, conn:
    row = conn.execute("SELECT id FROM users WHERE username = ?", (auth.normalize_username(username),)).fetchone()
    if not row:
      raise ValueError(f"没有这个用户：{username}")
    key = PREFIX + secrets.token_urlsafe(32)
    cur = conn.execute("INSERT INTO api_keys (user_id, note, key_hash, hint, created_at) VALUES (?, ?, ?, ?, ?)",
                       (row["id"], note.strip()[:50], auth._token_hash(key), key[:7] + "…" + key[-4:], time.time()))
    return key, cur.lastrowid


def user_from_key(key: str):
  """密钥对应的用户（已作废、用户已删除时为 None），顺便记下最后使用时间"""
  if not (isinstance(key, str) and key.startswith(PREFIX) and len(key) <= MAX_KEY):
    return None
  with closing(_connect()) as conn, conn:
    row = conn.execute("""SELECT u.*, k.id AS key_id FROM api_keys k JOIN users u ON u.id = k.user_id
                          WHERE k.key_hash = ? AND k.revoked = 0""", (auth._token_hash(key),)).fetchone()
    if not row:
      return None
    conn.execute("UPDATE api_keys SET last_used = ? WHERE id = ?", (time.time(), row["key_id"]))
  return auth._user(row)


def list_keys() -> list[dict]:
  with closing(_connect()) as conn:
    rows = conn.execute("""SELECT k.id, u.username, k.note, k.hint, k.created_at, k.last_used, k.revoked
                           FROM api_keys k LEFT JOIN users u ON u.id = k.user_id ORDER BY k.id""").fetchall()
  return [dict(r) for r in rows]


def revoke(key_id: int) -> bool:
  with closing(_connect()) as conn, conn:
    return conn.execute("UPDATE api_keys SET revoked = 1 WHERE id = ? AND revoked = 0", (int(key_id),)).rowcount > 0

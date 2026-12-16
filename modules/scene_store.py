"""场景图暂存（2026-12-16 用户要求）：乔丹表格 Z 列的场景图在公司共享盘上，Figma 插件取不到，
所以在表格转化页上传到 rako.im，暂存 7 天后自动删除。

- 文件放在 data/scene/（data/ 不入库），文件名是图片内容 SHA-256 的前 32 位 + 扩展名：
  同一张图重复上传不会多存一份，而是把修改时间刷新为现在，重新计 7 天；
- 网站进程（mod_07_excel_jordan）写入，pim-api 进程（plugin_api.py）对外提供
  GET https://rako.im/api/plugin/scene/<文件名>（已有 CORS *，Figma 插件能直接取图），每小时清理一次过期文件；
- 网址不可猜（内容哈希），但拿到网址的人都能看，不要放敏感图片。
"""
import hashlib
import io
import os
import re
import time
from pathlib import Path

from PIL import Image

DIR = Path(__file__).resolve().parent.parent / "data" / "scene"
KEEP_DAYS = 7
MAX_BYTES = 15 * 1024 * 1024
MAX_PIXELS = 60_000_000
URL_PREFIX = "https://rako.im/api/plugin/scene/"
TYPES = {"JPEG": ("jpg", "image/jpeg"), "PNG": ("png", "image/png"), "WEBP": ("webp", "image/webp")}
CONTENT_TYPES = {ext: ctype for ext, ctype in TYPES.values()}
NAME_RE = re.compile(r"[0-9a-f]{32}\.(jpg|png|webp)")


def _expired(path: Path, now: float) -> bool:
  return now - path.stat().st_mtime > KEEP_DAYS * 86400


def save(data: bytes, now=None) -> str:
  """存一张图，返回公开网址；不是 JPEG / PNG / WebP 图片、太大时抛 ValueError（中文提示）"""
  if len(data) > MAX_BYTES:
    raise ValueError(f"图片不能超过 {MAX_BYTES // 1024 // 1024}MB")
  try:
    with Image.open(io.BytesIO(data)) as im:
      fmt = im.format
      if im.width * im.height > MAX_PIXELS:
        raise ValueError(f"图片不能超过 {MAX_PIXELS // 10000} 万像素")
      im.verify()
  except ValueError:
    raise
  except Exception:
    raise ValueError("不是能识别的图片文件") from None
  if fmt not in TYPES:
    raise ValueError("只支持 JPG、PNG、WebP 图片")
  name = f"{hashlib.sha256(data).hexdigest()[:32]}.{TYPES[fmt][0]}"
  DIR.mkdir(parents=True, exist_ok=True)
  path = DIR / name
  now = time.time() if now is None else now
  if not path.exists():
    tmp = path.with_suffix(".part")
    tmp.write_bytes(data)
    os.chmod(tmp, 0o600)
    tmp.replace(path)
  os.utime(path, (now, now))  # 重新计 7 天
  cleanup(now)
  return URL_PREFIX + name


def load(name: str, now=None):
  """(内容, Content-Type)；名字不对、不存在或已过期（顺手删掉）时返回 None"""
  if not NAME_RE.fullmatch(name or ""):
    return None
  path = DIR / name
  now = time.time() if now is None else now
  try:
    if _expired(path, now):
      path.unlink(missing_ok=True)
      return None
    return path.read_bytes(), CONTENT_TYPES[name.rsplit(".", 1)[1]]
  except FileNotFoundError:
    return None


def cleanup(now=None) -> int:
  """删掉超过 7 天的图（和写到一半留下的 .part），返回删了几个"""
  now = time.time() if now is None else now
  removed = 0
  if not DIR.exists():
    return 0
  for path in DIR.iterdir():
    try:
      if path.is_file() and (path.suffix == ".part" and now - path.stat().st_mtime > 3600 or
                             NAME_RE.fullmatch(path.name) and _expired(path, now)):
        path.unlink()
        removed += 1
    except FileNotFoundError:
      pass
  return removed

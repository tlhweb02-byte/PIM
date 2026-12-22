"""素材生成的图片存档：每张成功出的图存一张预览图和一行信息，供站长的「生图记录」页（mod_gen_log）查看。

- 信息记在 data/stats.db 的 gallery 表，预览图在 data/gallery/年-月/图片编号.webp（权限 600，data/ 不入库，nginx 不对外提供）。
- 只存最长边 1024 的预览图；原图仍在 DAM，按图片编号取（DamAPI.image_url）。
- 任何错误都只打印，不影响出图。日期按北京时间，与 usage 一致。
"""
import io
import os
import time
from contextlib import closing
from pathlib import Path

from PIL import Image

from modules import usage

MAX_EDGE = 1024
COLUMNS = ("image_id", "ts", "day", "user", "model", "prompt", "size", "file")


def folder() -> Path:
  return usage.DB_PATH.parent / "gallery"


def _connect():
  conn = usage._connect()
  conn.execute("""CREATE TABLE IF NOT EXISTS gallery (
      image_id INTEGER PRIMARY KEY,
      ts REAL NOT NULL,
      day TEXT NOT NULL,
      user TEXT NOT NULL,
      model TEXT NOT NULL DEFAULT '',
      prompt TEXT NOT NULL DEFAULT '',
      size TEXT NOT NULL DEFAULT '',
      file TEXT NOT NULL)""")
  conn.execute("CREATE INDEX IF NOT EXISTS gallery_day ON gallery(day)")
  return conn


def preview(data: bytes) -> bytes:
  """缩到最长边 1024 的 WEBP（保留透明），小图不放大"""
  img = Image.open(io.BytesIO(data))
  img.draft("RGB", (MAX_EDGE, MAX_EDGE))  # JPEG 直接按小尺寸解码，省内存
  if img.mode not in ("RGB", "RGBA"):
    img = img.convert("RGBA" if "transparency" in img.info else "RGB")
  img.thumbnail((MAX_EDGE, MAX_EDGE))
  buf = io.BytesIO()
  img.save(buf, format="WEBP", quality=82)
  return buf.getvalue()


def save(images, prompt="", model="", user=None, ts=None) -> int:
  """存一次任务出的图，images: [{"id", "bytes", "size"}]；返回新存的张数，已存过的跳过"""
  saved = 0
  try:
    if usage._skip():
      return 0
    ts = time.time() if ts is None else float(ts)
    day = usage.day_of(ts)
    user = usage._username() if user is None else user
    with closing(_connect()) as conn:
      target = folder() / day[:7]
      for d in (folder(), target):
        d.mkdir(mode=0o700, exist_ok=True)
      for img in images:
        try:
          image_id = int(img["id"])
          if conn.execute("SELECT 1 FROM gallery WHERE image_id = ?", (image_id,)).fetchone():
            continue
          path = target / f"{image_id}.webp"
          path.write_bytes(preview(img["bytes"]))
          os.chmod(path, 0o600)
          conn.execute(f"INSERT INTO gallery ({', '.join(COLUMNS)}) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                       (image_id, ts, day, user, model or "", prompt or "", img.get("size") or "",
                        path.relative_to(folder()).as_posix()))
          saved += 1
        except Exception as e:
          print(f"[生图记录] 存图失败：{e}")
  except Exception as e:
    print(f"[生图记录] 存档失败：{e}")
  return saved


def load(start=None, end=None) -> list[dict]:
  """北京时间 [start, end]（含两端）内的图，新的在前；读失败返回空列表"""
  if not usage.DB_PATH.exists():
    return []
  try:
    with closing(_connect()) as conn:
      rows = conn.execute(f"SELECT {', '.join(COLUMNS)} FROM gallery WHERE day >= ? AND day <= ? "
                          "ORDER BY ts DESC, image_id", (str(start or ""), str(end or "9999")))
      return [dict(zip(COLUMNS, r)) for r in rows]
  except Exception as e:
    print(f"[生图记录] 读取失败：{e}")
    return []


def image_path(row) -> Path:
  return folder() / row["file"]

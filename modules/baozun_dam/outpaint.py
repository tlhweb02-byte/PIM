"""宝尊 DAM「智能扩图」（dam.baozun.com/dam/generation/outpainting），与素材生成共用 DamAPI 的凭据和连接。

建任务、上传、启动、等结果见 material.py。
只用「画面扩展」（FREE_EDGES）模式：四边比例由网站自己算好，其他比例都能换算成它。
"""
import io
import uuid

from PIL import Image, ImageOps

TUKELI, VOLC = "TUKELI", "VOLCENGINE"
MAX_PROMPT = 800
MAX_EDGE, MAX_RATIO, MAX_EDGE_RATIO = 4096, 3.0, 1.0  # 扩展后的画布上限、宽高比上限、单边最多扩 100%
# 上传上限：官方图可丽 15MB、火山云 4.7MB；香港到上海线路慢，图可丽的透明 PNG 再压小一些
UPLOAD_LIMIT = {TUKELI: 8 * 1024 * 1024, VOLC: 4_900_000}
SHRINK = (1, 0.85, 0.7, 0.55, 0.4)  # 超过上限时依次缩小（同 DAM 前端）


def image_size(data: bytes):
  """按 EXIF 转正后的宽高（只读文件头）"""
  with Image.open(io.BytesIO(data)) as img:
    w, h = img.size
    return (h, w) if img.getexif().get(0x0112, 1) in (5, 6, 7, 8) else (w, h)


def edges_of(ow: int, oh: int, canvas: dict) -> dict:
  """画布四边距换算成相对原图的比例"""
  return {"top": canvas["top_d"] / oh, "bottom": canvas["bottom_d"] / oh,
          "left": canvas["left_d"] / ow, "right": canvas["right_d"] / ow}


def check(ow: int, oh: int, canvas: dict) -> str:
  """DAM 不接受的参数：返回原因；可以提交时为空"""
  if max(edges_of(ow, oh, canvas).values()) > MAX_EDGE_RATIO + 1e-9:
    return "DAM 扩图单边最多扩展 100%，请调小扩展幅度或换原图位置"
  w, h = canvas["bg_w"], canvas["bg_h"]
  if max(w, h) / min(w, h) > MAX_RATIO + 1e-9:
    return "DAM 扩图的画布宽高比不能超过 3:1"
  return ""


def fit_scale(canvas: dict) -> float:
  """画布超过 4096 时，原图要先缩小的比例"""
  return min(1.0, MAX_EDGE / max(canvas["bg_w"], canvas["bg_h"]))


def build_source(data: bytes, filename: str, canvas: dict, provider: str):
  """生成要上传的图，返回 (字节, 文件名, 类型)。透明部分先合成白底（同 DAM 前端）。
  - 火山云：原图 JPEG，由四边比例决定扩展范围；
  - 图可丽：带透明边的 PNG，透明区域就是扩展区域。"""
  img = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
  if img.mode in ("RGBA", "LA", "PA") or "transparency" in img.info:
    rgba = img.convert("RGBA")
    img = Image.new("RGB", rgba.size, "white")
    img.paste(rgba, mask=rgba.getchannel("A"))
  else:
    img = img.convert("RGB")
  base, limit, scale = filename.rsplit(".", 1)[0], UPLOAD_LIMIT[provider], fit_scale(canvas)
  for step in SHRINK:
    k = scale * step
    small = img if k == 1 else img.resize((max(1, int(img.width * k)), max(1, int(img.height * k))), Image.LANCZOS)
    for quality in (95, 90, 85) if provider == VOLC else (None,):
      buf = io.BytesIO()
      if provider == VOLC:
        small.save(buf, format="JPEG", quality=quality, optimize=True)
      else:
        size = (max(small.width, min(MAX_EDGE, int(canvas["bg_w"] * k))),
                max(small.height, min(MAX_EDGE, int(canvas["bg_h"] * k))))
        layer = Image.new("RGBA", size, (0, 0, 0, 0))
        layer.paste(small, (min(size[0] - small.width, int(canvas["left_d"] * k)),
                            min(size[1] - small.height, int(canvas["top_d"] * k))))
        layer.save(buf, format="PNG")
      if buf.tell() <= limit:
        if provider == VOLC:
          return buf.getvalue(), base + ".jpg", "image/jpeg"
        return buf.getvalue(), base + "-transparent.png", "image/png"
  raise ValueError("图片太大，缩小后仍超过 DAM 的上传上限，请换小一点的图")


# ------------------------------------------------------------------ 任务
def task_payload(source, edges: dict, provider: str, count: int, prompt: str = ""):
  """建任务的请求体和要上传的文件，交给 material.execute"""
  data, name, ctype = source
  client_id = str(uuid.uuid4())
  return {"taskType": "IMAGE_OUTPAINTING",
          "outpainting": {"provider": provider, "mode": "FREE_EDGES", "ratio": None, "aspectRatio": None,
                          "prompt": prompt.strip() or None, "imageCount": int(count)},
          "sources": [{"clientFileId": client_id, "kind": "UPLOAD", "originalFilename": name,
                       "contentType": ctype, "fileSize": len(data), **edges}]}, {client_id: data}

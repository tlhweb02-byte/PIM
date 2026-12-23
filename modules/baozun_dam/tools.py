"""一键抠图、图层拆分、高清放大（宝尊 DAM 的图像处理工具），登录后可用，每次处理都扣宝尊额度。"""
import io
import re
import time
import uuid
import zipfile

import requests
import streamlit as st
from PIL import Image, ImageOps

from modules import carry, usage
from modules.baozun_expand.app import format_timing, public
from modules.baozun_expand.baozun_api import LoginRequired

from . import layers, material
from .app import _login_box, get_dam_api
from .dam_api import NETWORK_ERRORS, content_type

MAX_FILES = 5  # 一次最多几张：服务器内存小、上传线路慢（DAM 自己允许 50 张）
TYPES = ["jpg", "jpeg", "png", "webp", "bmp"]
MB = 1024 * 1024
MAX_PIXELS = 60_000_000  # 服务器内存小，防止解压后撑爆

# 抠图：模型 → 类型 → (DAM 代码, 最长边, 文件上限)，限制取自 DAM 的能力接口
SEG = {
    "图可丽": ("TUKELI", {"通用": ("COMMON", 4096, 25 * MB), "人像": ("BODY", 4096, 25 * MB),
                        "物体": ("COMMODITY", 4096, 25 * MB), "头像": ("AVATAR", 4096, 25 * MB),
                        "通用高清": ("HD_COMMON", 4096, 25 * MB), "人像高清": ("HD_BODY", 4096, 25 * MB)}),
    "阿里云": ("ALIYUN", {"通用": ("COMMON", 2000, 3 * MB), "人像": ("BODY", 2000, 3 * MB),
                        "商品": ("COMMODITY", 2000, 3 * MB), "通用高清": ("HD_COMMON", 10000, 40 * MB),
                        "人像高清": ("HD_BODY", 6000, 40 * MB)}),
}
SEG_HINTS = {"图可丽": "边缘细节更强，支持头像抠图", "阿里云": "通用稳定，支持高清大图"}
BACKGROUNDS = {"透明": None, "白色": "#ffffff", "黑色": "#111111", "灰色": "#9ca3af", "自定义": "custom"}
UPSCALE_HINTS = {"普通高清": "标准高清增强，适合多数日常图片；宽高比 2:1 以内",
                 "高清": "更强细节增强与放大能力；原图最大 4096，宽高比 3:1 以内"}


# ---------------------------------------------------------------- 图片准备
def normalize(data: bytes, name: str, edge: int, limit: int, types=("image/jpeg", "image/png"), pixels: int = 0):
  """转正、缩小、转格式到 DAM 能收的范围，返回 (字节, 文件名, 类型)；本来就合格的原样返回"""
  img = Image.open(io.BytesIO(data))
  ctype = content_type(data) or ("image/bmp" if data[:2] == b"BM" else "")
  scale = min(1.0, edge / max(img.size), (pixels / (img.width * img.height)) ** 0.5 if pixels else 1.0)
  if scale == 1 and len(data) <= limit and ctype in types and img.getexif().get(0x0112, 1) in (1, None):
    return data, name, ctype
  img = ImageOps.exif_transpose(img)
  alpha = img.mode in ("RGBA", "LA", "PA") or "transparency" in img.info
  img = img.convert("RGBA" if alpha else "RGB")
  base = name.rsplit(".", 1)[0]
  for step in (1, 0.85, 0.7, 0.55, 0.4):
    k = scale * step
    small = img if k == 1 else img.resize((max(1, int(img.width * k)), max(1, int(img.height * k))), Image.LANCZOS)
    for quality in (None,) if alpha else (95, 90, 85):
      buf = io.BytesIO()
      if alpha:
        small.save(buf, format="PNG")
      else:
        small.save(buf, format="JPEG", quality=quality, optimize=True)
      if buf.tell() <= limit:
        return (buf.getvalue(), base + ".png", "image/png") if alpha else (buf.getvalue(), base + ".jpg", "image/jpeg")
  raise ValueError(f"{name} 太大，缩小后仍超过上限，请换小一点的图")


def ratio_error(files, limit: float, min_edge: int = 1) -> str:
  for name, data in files:
    with Image.open(io.BytesIO(data)) as img:
      if max(img.size) / min(img.size) > limit + 1e-9:
        return f"{name} 的宽高比超过 {limit:g}:1"
      if min(img.size) < min_edge:
        return f"{name} 太小，每边至少 {min_edge} 像素"
  return ""


def fill_background(data: bytes, color: str) -> bytes:
  """透明底换成纯色，输出 PNG"""
  img = Image.open(io.BytesIO(data)).convert("RGBA")
  out = Image.new("RGB", img.size, color)
  out.paste(img, mask=img.getchannel("A"))
  buf = io.BytesIO()
  out.save(buf, format="PNG")
  return buf.getvalue()


def task_payload(task_type: str, sources, **options):
  """建任务的请求体和要上传的文件，sources: [(字节, 文件名, 类型)]"""
  files, items, names = {}, [], {}
  for data, name, ctype in sources:
    cid = str(uuid.uuid4())
    files[cid], names[cid] = data, name
    items.append({"clientFileId": cid, "kind": "UPLOAD", "originalFilename": name, "contentType": ctype,
                  "fileSize": len(data)})
  return {"taskType": task_type, **options, "sources": items}, files, names


def fetch(url: str) -> bytes:
  """下载结果图；网络出错重试"""
  for attempt in range(3):
    try:
      r = requests.get(url, timeout=(15, 60))
      r.raise_for_status()
      return r.content
    except requests.RequestException as e:
      if attempt == 2:
        raise ValueError("下载结果图失败，请到 DAM 的历史记录里下载") from e
      time.sleep(2)


# ---------------------------------------------------------------- 页面公共部分
def _columns():
  """工具页统一版式：左栏上传，右栏设置，开始按钮放在右栏末尾（窄窗口两栏上下堆叠，顺序正好是上传 → 设置 → 开始）"""
  return st.columns([3, 2], gap="medium")


def _uploader(key: str, multiple: bool = True):
  """上传框，返回 [(文件名, 字节)]"""
  up = st.file_uploader("图片", type=TYPES, accept_multiple_files=multiple, key=key, label_visibility="collapsed")
  ups = carry.received(key) + ((up or []) if multiple else ([up] if up else []))
  if len(ups) > MAX_FILES:
    st.warning(f"一次最多 {MAX_FILES} 张，只会处理前 {MAX_FILES} 张")
  files = []
  for f in ups[:MAX_FILES]:
    try:
      with Image.open(io.BytesIO(f.getvalue())) as img:
        too_big = img.width * img.height > MAX_PIXELS
    except Exception:  # 不是图片或已损坏
      st.error(f"{f.name} 无法识别，请换一张图片")
      continue
    if too_big:
      st.error(f"{f.name} 超过 {MAX_PIXELS // 1_000_000} 百万像素，请先缩小")
      continue
    files.append((f.name, f.getvalue()))
  if files:
    st.image([d for _, d in files], width=96)
  return files


USAGE_TOOLS = {"cut": "cutout", "up": "upscale", "lay": "layers"}  # 页面 key → 数据统计里的工具名（modules/usage.py）


def _record(key: str, job: dict, ok: bool, results=()):
  outputs = sum(1 for it in results or () if (it.get("url") or it.get("bytes")) and not it.get("error"))
  usage.record(USAGE_TOOLS[key], ok, images=outputs, inputs=len(job.get("files") or []),
               seconds=job.get("timing", {}).get("生成") if ok else None, model=job.get("model", ""))


def _run(key: str, label: str, execute):
  """执行（或继续）state[key_job]，结果放进 state[key_results]；execute(job, write, on_tick) 返回结果"""
  state = st.session_state
  job = state.get(f"{key}_job")
  if not job:
    return
  status = st.status(f"正在{label}...", expanded=True)
  waited = st.empty()
  try:
    state[f"{key}_results"] = execute(
        job, status.write, lambda s: waited.caption(f"已等待 {time.time() - job['submitted_at']:.0f} 秒"))
    state.pop(f"{key}_job", None)
    _record(key, job, True, state[f"{key}_results"])
    timing = format_timing(job.get("timing", {}))
    print(f"[{label}] 完成 {timing}")
    status.update(label=f"{label}完成 · {timing}", state="complete", expanded=False)
  except LoginRequired:
    status.update(label="需要邮箱验证码才能登录平台", state="running")
  except Exception as e:
    state.pop(f"{key}_job", None)
    _record(key, job, False)
    print(f"[{label}] 失败：{e}")
    status.update(label=f"{label}失败：{public(e)}", state="error")
  finally:
    waited.empty()


def _start(key: str, label: str, job: dict, disabled: bool):
  state = st.session_state
  if st.button(label, type="primary", width="stretch", disabled=disabled or bool(state.get(f"{key}_job")),
               key=f"{key}_start"):
    state[f"{key}_job"] = job
    state.pop(f"{key}_results", None)
    state.pop(f"{key}_zip", None)


def _cards(items, key: str):
  """结果缩略图：[{label, url 或 bytes, size, name, error}]"""
  with st.container(horizontal=True, gap="small", key=f"{key}-results"):
    for i, it in enumerate(items):
      with st.container(width=240, gap="small"):
        if it.get("error"):
          st.error(f"{it['label']}：{it['error']}")
          continue
        st.image(it.get("bytes") or it["url"], caption=" · ".join(filter(None, [it["label"], it.get("size")])), width=240)
        if it.get("bytes"):
          st.download_button("下载", it["bytes"], file_name=it["name"], width="stretch", on_click="ignore",
                             key=f"{key}_dl_{i}")
        else:
          st.link_button("下载", it["url"], width="stretch")
  if any(it.get("url") and not it.get("bytes") for it in items):
    st.caption("下载地址会过期，请及时下载；过期后可到 DAM 对应工具的历史记录里找回。")


def _material_results(items, names: dict) -> list:
  """每个源文件的结果或失败原因"""
  out = []
  for it in items:
    label = names.get(it.get("clientFileId"), "图片")
    if it.get("status") == "SUCCEEDED" and it.get("imageUrl"):
      size = f"{it['width']}×{it['height']}" if it.get("width") and it.get("height") else ""
      out.append({"label": label, "url": it["imageUrl"], "size": size})
    else:
      out.append({"label": label, "error": public(it.get("errorMessage") or "处理失败")})
  return out


def _execute_material(job, write, on_tick, sources, task_type, options):
  def prepare():
    payload, files, job["names"] = task_payload(task_type, sources(), **options)
    return payload, files

  items = material.execute(get_dam_api(), job, prepare, write, on_tick)
  return _material_results(items, job.get("names", {}))


# ---------------------------------------------------------------- 一键抠图
def render_cutout():
  st.title("一键抠图", anchor=False)
  state = st.session_state
  left, right = _columns()
  with right:
    with st.container(gap="xsmall"):
      model = st.segmented_control("抠图模型", list(SEG), default="图可丽", key="cut_model") or "图可丽"
      st.caption(SEG_HINTS[model])
    provider, modes = SEG[model]
    with st.container(gap="xsmall"):
      mode = st.selectbox("抠图类型", list(modes), key=f"cut_mode_{model}")
      seg_type, edge, limit = modes[mode]
      st.caption(f"最长边 {edge} 像素，超出会先自动缩小")
    crop = st.toggle("裁剪到主体", key="cut_crop", disabled=model == "阿里云" and mode.endswith("高清"),
                     help="去掉四周的透明边")
    bg = st.segmented_control("背景", list(BACKGROUNDS), default="透明", key="cut_bg") or "透明"
    color = st.color_picker("背景颜色", "#ffffff", key="cut_color") if bg == "自定义" else BACKGROUNDS[bg]
  with left:
    files = _uploader("cut_files")
  with right:
    params = {"provider": provider, "segType": seg_type, "outputFormat": "png",
              "returnForm": "crop" if crop and not (model == "阿里云" and mode.endswith("高清")) else None}
    _start("cut", f"抠图（{len(files)} 张）" if files else "抠图",
           {"files": files, "params": params, "run_params": params, "edge": edge, "limit": limit, "color": color,
            "model": model},
           not files)

  def execute(job, write, on_tick):
    kinds = ("image/jpeg", "image/png", "image/webp", "image/bmp")
    out = _execute_material(job, write, on_tick, lambda: [normalize(d, n, job["edge"], job["limit"], kinds)
                                                          for n, d in job["files"]], "IMAGE_SEG", job["params"])
    if job["color"]:
      write("填充背景...")
      for it in out:
        if it.get("url"):
          it["bytes"] = fill_background(fetch(it["url"]), job["color"])
          it["name"] = it["label"].rsplit(".", 1)[0] + "-抠图.png"
    return out

  _run("cut", "抠图", execute)
  _login_box(state, "cut_job")
  if state.get("cut_results"):
    _cards(state["cut_results"], "cut")


# ---------------------------------------------------------------- 高清放大
def render_upscale():
  st.title("高清放大", anchor=False)
  state = st.session_state
  left, right = _columns()
  with right:
    with st.container(gap="xsmall"):
      kind = st.segmented_control("清晰模式", list(UPSCALE_HINTS), default="普通高清", key="up_kind") or "普通高清"
      st.caption(UPSCALE_HINTS[kind])
    if kind == "普通高清":
      scale = st.segmented_control("放大倍数", [1, 2, 3, 4], default=2, key="up_scale", format_func=lambda n: f"{n} 倍") or 2
      fmt = st.segmented_control("格式", ["jpg", "png"], default="jpg", key="up_fmt", format_func=str.upper) or "jpg"
      options = {"provider": "ALIYUN", "scale": scale, "outputFormat": fmt}
      if fmt == "jpg":
        options["outputQuality"] = 100
      edge, limit, kinds, ratio = 5000, 20 * MB, ("image/jpeg", "image/png", "image/bmp"), 2.0
    else:
      res = st.segmented_control("目标分辨率", ["4k", "8k"], default="4k", key="up_res", format_func=str.upper) or "4k"
      detail = st.slider("细节生成程度", min_value=0, max_value=100, value=50, key="up_detail")
      options = {"provider": "JIMENG", "resolution": res, "scale": detail, "outputFormat": "png"}
      edge, limit, kinds, ratio = 4096, 4_900_000, ("image/jpeg", "image/png"), 3.0
  with left:
    files = _uploader("up_files")
    error = ratio_error(files, ratio, 64) if files else ""
    if error:
      st.error(error)
  with right:
    _start("up", f"放大（{len(files)} 张）" if files else "放大",
           {"files": files, "params": {"upscale": options}, "edge": edge, "limit": limit, "kinds": kinds,
            "model": kind},
           not files or bool(error))

  _run("up", "高清放大", lambda job, write, on_tick: _execute_material(
      job, write, on_tick, lambda: [normalize(d, n, job["edge"], job["limit"], job["kinds"]) for n, d in job["files"]],
      "IMAGE_UPSCALE", job["params"]))
  _login_box(state, "up_job")
  if state.get("up_results"):
    _cards(state["up_results"], "up")


# ---------------------------------------------------------------- 图层拆分
def build_zip(dam, items) -> bytes:
  buf = io.BytesIO()
  with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as zf:  # PNG 已压缩，不再压
    for i, it in enumerate(items):
      label = re.sub(r'[\\/:*?"<>|]', "_", it["label"])
      zf.writestr(f"{i:02d}-{label}.png", fetch(layers.fresh_url(dam, it)))
  return buf.getvalue()


def render_layers():
  st.title("图层拆分", anchor=False)
  st.caption("自动识别主体、文字、背景和装饰元素，拆成底图和透明图层（PNG）")
  state = st.session_state
  left, right = _columns()
  with right:
    size = st.segmented_control("分辨率", list(layers.SIZES), default="自动", key="lay_size") or "自动"
  with left:
    files = _uploader("lay_files", multiple=False)
    error = ""
    if files:
      with Image.open(io.BytesIO(files[0][1])) as img:
        small = img.width * img.height < 512 * 512
      error = ratio_error(files, 16) or ("图片总像素不能小于 512×512" if small else "")
    if error:
      st.error(error)
  with right:
    _start("lay", "拆分", {"files": files, "name": files[0][0] if files else "", "size": layers.SIZES[size],
                          "session": str(uuid.uuid4()), "model": f"分辨率{size}"}, not files or bool(error))

  def execute(job, write, on_tick):
    name, data = job["files"][0]
    task = layers.execute(get_dam_api(), job, lambda: normalize(data, name, 16384, 28 * MB, pixels=6000 * 6000),
                          write, on_tick)
    return layers.results(task)

  _run("lay", "图层拆分", execute)
  _login_box(state, "lay_job")
  items = state.get("lay_results")
  if items:
    _cards([dict(it, error="没有返回图片") if not it["url"] else it for it in items], "lay")
    if st.button("打包全部图层", icon=":material/folder_zip:", key="lay_pack"):
      try:
        with st.spinner("正在打包..."):
          state["lay_zip"] = build_zip(get_dam_api(), items)
      except (ValueError, LoginRequired, *NETWORK_ERRORS) as e:
        st.error(f"打包失败：{public(e)}")
    if state.get("lay_zip"):
      st.download_button("下载 ZIP", state["lay_zip"], file_name="图层.zip", on_click="ignore", key="lay_zip_dl")

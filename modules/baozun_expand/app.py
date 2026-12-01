"""智能扩图页面：选比例和原图位置 → 预览 → 生成。

任务状态存在 session_state 里：提交成功后立刻记下宝尊的任务编号，
页面中途被打断（用户点了别的控件）也只会继续查结果，不会重复提交扣费。
"""
import io
import time

import streamlit as st
from PIL import Image, ImageOps

from modules import trial

from .baozun_api import BaozunExpandAPI, LoginRequired

RATIOS = {"原比例": None, "1:1": (1, 1), "3:4": (3, 4), "4:3": (4, 3), "9:16": (9, 16), "16:9": (16, 9), "四边": "edges", "自定义": "custom"}
ANCHORS = ["居中", "靠上", "靠下", "靠左", "靠右"]
# 扩图线路：None 是原来的 ROSS 接口，其余是 DAM 任务系统里的模型
ROUTES = {"快速": None, "图可丽": "TUKELI", "火山云": "VOLCENGINE"}
ROUTE_HINTS = {"快速": "原来的宝尊扩图，大图会先缩到长边 2560 以内。",
               "图可丽": "DAM 扩图，画布最大 4096，会先转成透明 PNG，大图上传较慢。",
               "火山云": "DAM 扩图，画布最大 4096，上传 JPEG。"}


# ---------------------------------------------------------------------------
# 纯函数（可单独测试）
# ---------------------------------------------------------------------------
# Streamlit Cloud（海外）到宝尊（国内）的线路对大文件很不稳定，上传前压到这个大小以内
UPLOAD_TARGET = int(1.5 * 1024 * 1024)


def prepare_image(data: bytes, filename: str):
  """准备上传的图片，返回 (字节, 文件名, 宽, 高)：
  - 按 EXIF 方向转正（手机竖拍照片）；
  - 超过 1.5MB 时先降低 JPEG 质量（分辨率不变），仍不够再依次缩小到长边 2560 / 2048 / 1600；
    透明图保持 PNG，只缩小尺寸。
  小图且无需转正时原样上传。"""
  img = Image.open(io.BytesIO(data))
  rotated = img.getexif().get(0x0112, 1) not in (1, None)
  if not rotated and len(data) <= UPLOAD_TARGET:
    return data, filename, img.width, img.height
  if rotated:
    img = ImageOps.exif_transpose(img)
  has_alpha = img.mode in ("RGBA", "LA", "PA") or (img.mode == "P" and "transparency" in img.info)
  ext = ".png" if has_alpha else ".jpg"
  base = filename.rsplit(".", 1)[0]

  best = None
  for side in (None, 2560, 2048, 1600):
    if side and max(img.size) <= side:
      continue
    im = img
    if side:
      im = img.copy()
      im.thumbnail((side, side), Image.LANCZOS)
    for quality in ((None,) if has_alpha else (92, 85, 78)):
      buf = io.BytesIO()
      if has_alpha:
        im.save(buf, format="PNG", optimize=True)
      else:
        im.convert("RGB").save(buf, format="JPEG", quality=quality, optimize=True)
      out = buf.getvalue()
      if best is None or len(out) < len(best[0]):
        best = (out, base + ext, im.width, im.height)
      if len(out) <= UPLOAD_TARGET:
        return best
  # 实在压不到目标大小：用最小的结果（转正后的图），否则原样
  if rotated or len(best[0]) < len(data):
    return best
  return data, filename, img.width, img.height


def compute_canvas(ow, oh, ratio=None, pad=0.4, anchor="居中", custom=None, edges=None):
  """根据目标比例 / 扩展幅度 / 原图位置算出画布和四边距。
  返回 dict: bg_w, bg_h, top_d, bottom_d, left_d, right_d"""
  if edges:  # 上下左右各自的比例
    d = {"top_d": round(oh * edges["top"]), "bottom_d": round(oh * edges["bottom"]),
         "left_d": round(ow * edges["left"]), "right_d": round(ow * edges["right"])}
    return {"bg_w": ow + d["left_d"] + d["right_d"], "bg_h": oh + d["top_d"] + d["bottom_d"], **d}
  if custom:
    W, H = max(int(custom[0]), ow), max(int(custom[1]), oh)
  else:
    s = 1 + pad
    if ratio:
      r = ratio[0] / ratio[1]
      W = max(ow * s, oh * s * r)
      H = W / r
    else:
      W, H = ow * s, oh * s
    W, H = max(round(W), ow), max(round(H), oh)
  ew, eh = W - ow, H - oh
  left, top = ew // 2, eh // 2
  if anchor == "靠上":
    top = 0
  elif anchor == "靠下":
    top = eh
  elif anchor == "靠左":
    left = 0
  elif anchor == "靠右":
    left = ew
  return {"bg_w": W, "bg_h": H, "top_d": top, "bottom_d": eh - top, "left_d": left, "right_d": ew - left}


def layout_preview(img: Image.Image, c: dict, size: int = 640) -> Image.Image:
  """画出原图在新画布里的位置（灰色部分由 AI 生成）"""
  k = size / max(c["bg_w"], c["bg_h"])
  canvas = Image.new("RGB", (max(1, round(c["bg_w"] * k)), max(1, round(c["bg_h"] * k))), (228, 228, 231))
  ow, oh = c["bg_w"] - c["left_d"] - c["right_d"], c["bg_h"] - c["top_d"] - c["bottom_d"]  # 预览图可能缩小过
  thumb = img.convert("RGB").resize((max(1, round(ow * k)), max(1, round(oh * k))))
  canvas.paste(thumb, (round(c["left_d"] * k), round(c["top_d"] * k)))
  return canvas


# ---------------------------------------------------------------------------
# 共享登录：所有用户共用一个宝尊会话，同一时间只会有一个登录流程
# ---------------------------------------------------------------------------
@st.cache_resource
def get_api() -> BaozunExpandAPI:
  return BaozunExpandAPI()


def format_timing(timing: dict) -> str:
  """把各段耗时格式化成一行，例如：上传 12 秒 · 生成 61 秒"""
  return " · ".join(f"{k} {v:.0f} 秒" for k, v in timing.items())


def _dam():
  from modules.baozun_dam.app import get_dam_api  # 那个模块会导入本模块，只能用到时再导入
  return get_dam_api()


def _run_dam_job(job, status):
  """走 DAM 任务系统：建任务 → 上传 → 启动 → 等结果。
  启动（扣额度）只发一次：先记下 run_sent 再发，页面被打断后只查状态，不会重复启动。"""
  from modules.baozun_dam import outpaint
  dam, p = _dam(), job["params"]
  timing = job.setdefault("timing", {})
  if not job.get("uploaded"):
    status.write("准备图片...")
    source = outpaint.build_source(job["file"], job["filename"], p, job["provider"])
    status.write(f"上传图片（{len(source[0]) / 1024 / 1024:.1f}MB）...")
    t0 = time.time()
    task = outpaint.create(dam, source, outpaint.edges_of(p["orig_w"], p["orig_h"], p),
                           job["provider"], p["generated_num"], job.get("prompt", ""))
    outpaint.upload(dam, task, source[0])
    timing["上传"] = time.time() - t0
    job["before"] = outpaint.status(dam, task["id"]).get("status")
    job["record"], job["uploaded"] = task["id"], True
  if not job.get("running"):
    sent = job.get("run_sent")
    if not sent:
      status.write("提交扩图任务...")
      job["run_sent"] = True
      try:
        outpaint.run(dam, job["record"])
        job["running"] = True
      except LoginRequired:
        job["run_sent"] = False  # 还没发出去，登录后可以再发
        raise
      except outpaint.NETWORK_ERRORS:
        pass
    if not job.get("running"):
      if not outpaint.started(dam, job["record"], job["before"]):
        raise ValueError("提交时网络中断，没有查到 DAM 开始扩图。为避免重复扣额度没有自动重发，"
                         "请先到 DAM 智能扩图的历史记录确认，再决定是否重新生成")
      job["running"] = True
    job["submitted_at"] = time.time()
  status.write(" · ".join(filter(None, [format_timing(timing), "AI 生成中..."])))
  waited = st.empty()
  urls = outpaint.wait(dam, job["record"],
                       on_tick=lambda s: waited.caption(f"生成已等待 {time.time() - job['submitted_at']:.0f} 秒"))
  timing["生成"] = time.time() - job["submitted_at"]
  waited.empty()
  print(f"[扩图] DAM {job['provider']} {p['bg_w']}x{p['bg_h']} {len(urls)} 张 {format_timing(timing)}")
  return urls


def _run_job(job, status):
  """执行（或继续）任务：上传 → 提交 → 等结果。
  任务编号和各段耗时一拿到就写回 job，页面被打断后继续时不会丢。"""
  if job.get("provider"):
    return _run_dam_job(job, status)
  api = get_api()
  timing = job.setdefault("timing", {})
  if not job.get("record"):
    status.write(f"上传图片（{len(job['file']) / 1024 / 1024:.1f}MB）...")
    t0 = time.time()
    attachment = api.upload_image(job["file"], job["filename"])
    timing["上传"] = time.time() - t0
    status.write("提交扩图任务...")
    p = job["params"]
    t0 = time.time()
    job["record"] = api.submit_image_expand(
        original_attachment_code=attachment,
        top_distance=p["top_d"], bottom_distance=p["bottom_d"],
        left_distance=p["left_d"], right_distance=p["right_d"],
        background_weight=p["bg_w"], background_height=p["bg_h"],
        original_weight=p["orig_w"], original_height=p["orig_h"],
        generated_num=p["generated_num"],
    )
    timing["提交"] = time.time() - t0
    job["submitted_at"] = time.time()
  job.setdefault("submitted_at", time.time())  # 兼容没有记录提交时间的旧任务
  status.write(" · ".join(filter(None, [format_timing(timing), "AI 生成中..."])))
  waited = st.empty()
  urls = api.get_image_expand_result(
      job["record"], expected_count=job["params"]["generated_num"],
      on_tick=lambda s: waited.caption(f"生成已等待 {time.time() - job['submitted_at']:.0f} 秒"),
  )
  timing["生成"] = time.time() - job["submitted_at"]
  waited.empty()
  p = job["params"]
  print(f"[扩图] {p.get('bg_w')}x{p.get('bg_h')} "
        f"{len(job['file']) / 1024 / 1024:.1f}MB {format_timing(timing)}")
  return urls


def render_ui():
  st.title("智能扩图", anchor=False)
  state = st.session_state
  job = state.get("exp_job")
  guest = trial.is_guest()
  banner = trial.Banner("expand")
  locked = banner.reason

  col_left, col_right = st.columns(2)
  with col_right:
    route, provider, prompt = "快速", None, ""
    if not guest:  # 访客仍走原来的线路
      route = st.segmented_control("扩图线路", list(ROUTES), default="快速", key="exp_route") or "快速"
      provider = ROUTES[route]
      st.caption(ROUTE_HINTS[route])
    # 窗口较窄时比例按钮自动换行，不然最后的「自定义」要横向滚动才看得到
    st.html('<style>.st-key-exp_ratio [data-testid="stButtonGroup"] :has(> button){flex-wrap:wrap;row-gap:6px}</style>')
    ratio_name = st.segmented_control("目标比例", list(RATIOS), default="原比例", key="exp_ratio")
    ratio = RATIOS.get(ratio_name or "原比例")
    custom = edges = None
    if ratio == "edges":
      c1, c2 = st.columns(2)
      edges = {k: col.slider(label, min_value=0, max_value=100, value=0, step=5, format="%d%%",
                             key=f"exp_edge_{k}") / 100
               for k, label, col in (("top", "上", c1), ("bottom", "下", c2), ("left", "左", c1), ("right", "右", c2))}
      pad = 0.0
    elif ratio == "custom":
      c1, c2 = st.columns(2)
      custom = (c1.number_input("画布宽度", min_value=1, value=1200, step=50),
                c2.number_input("画布高度", min_value=1, value=1200, step=50))
      pad = 0.0
    else:
      pad = st.slider("扩展幅度", min_value=10, max_value=100, value=40, step=5, format="%d%%") / 100
    anchor = "居中"
    if not edges:
      anchor = st.segmented_control("原图位置", ANCHORS, default="居中", key="exp_anchor") or "居中"
    if guest:
      gen_num = 1
      st.caption("免费体验生成 1 张")
    else:
      gen_num = st.slider("生成数量", min_value=1, max_value=4, value=1)
    if provider:
      prompt = st.text_input("提示词（可选）", max_chars=800, key="exp_prompt",
                             placeholder="例如：保持主体不变，自然延伸背景",
                             help="宝尊提示：填了提示词，有概率出图异常或不生效")

  with col_left:
    uploaded = st.file_uploader(
        "图片", type=["jpg", "jpeg", "png", "webp"], label_visibility="collapsed"
    )
    canvas = image = None
    dam_error = ""
    files_error = trial.check_files([(uploaded.name, uploaded.getvalue())]) if guest and uploaded else ""
    if files_error:
      st.error(files_error)
      uploaded = None
    if uploaded:
      data, filename, ow, oh = prepare_image(uploaded.getvalue(), uploaded.name)
      image = Image.open(io.BytesIO(data))  # 预览用压缩过的图
      note = f"上传 {len(data) / 1024 / 1024:.1f}MB"
      if provider:  # DAM 用原图，点生成后才处理
        from modules.baozun_dam import outpaint
        data, filename = uploaded.getvalue(), uploaded.name
        ow, oh = outpaint.image_size(data)
      canvas = compute_canvas(ow, oh, ratio if isinstance(ratio, tuple) else None, pad, anchor, custom, edges)
      if provider:
        dam_error = outpaint.check(ow, oh, canvas)
        k = outpaint.fit_scale(canvas)
        note = f"画布超过 4096，会先缩到 {k:.0%}" if k < 1 else "使用原图"
      # 竖图预览限制高度约 480px，避免撑出屏幕
      tall = canvas["bg_h"] > canvas["bg_w"]
      st.image(layout_preview(image, canvas),
               width=round(480 * canvas["bg_w"] / canvas["bg_h"]) if tall else "stretch",
               caption=f"{ow} × {oh} → {canvas['bg_w']} × {canvas['bg_h']} · {note}")
      if dam_error:
        st.error(dam_error)

  no_expand = canvas and canvas["bg_w"] == ow and canvas["bg_h"] == oh
  with col_right:
    start = st.button("生成", type="primary", width="stretch",
                      disabled=not uploaded or bool(job) or bool(no_expand) or bool(locked) or bool(dam_error))

  trial_id = None
  if start and guest:
    trial_id = trial.claim("expand")
    banner.refresh()
    start = bool(trial_id)
  if start:
    job = {
        "trial": trial_id,
        "file": data, "filename": filename, "record": None, "provider": provider, "prompt": prompt,
        "params": {**canvas, "orig_w": ow, "orig_h": oh, "generated_num": int(gen_num)},
    }
    state["exp_job"] = job
    state.pop("exp_results", None)
    state.pop("exp_timing", None)

  # ---- 执行 / 继续任务 ----
  if job:
    status = st.status("正在处理扩图任务...", expanded=True)
    try:
      urls = _run_job(job, status)
      state["exp_results"] = urls
      state["exp_timing"] = format_timing(job["timing"])
      state.pop("exp_job", None)
      status.update(label=f"扩图完成 · {state['exp_timing']}", state="complete", expanded=False)
    except LoginRequired:
      if guest:
        _guest_failed(state, job, status, banner)
      else:
        status.update(label="需要邮箱验证码才能登录宝尊", state="running")
    except Exception as e:
      if guest:
        print(f"[扩图] 访客体验失败：{e}")
        _guest_failed(state, job, status, banner)
      state.pop("exp_job", None)
      done = format_timing(job.get("timing", {}))
      if not guest:
        status.update(label=f"扩图失败：{e}" + (f"（{done}）" if done else ""), state="error")

  # ---- 人工验证码（自动读取邮箱超时时）----
  api = get_api()
  if api.pending and not guest:
    code = st.text_input("邮箱验证码", max_chars=6, key="exp_otp")
    if st.button("继续", type="primary", key="exp_otp_submit"):
      code = (code or "").strip()
      if not (len(code) == 6 and code.isdigit()):
        st.error("请输入 6 位数字验证码")
      else:
        try:
          api.complete_login_with_otp(code)
          st.rerun()
        except Exception as e:
          api.pending = None
          state.pop("exp_job", None)
          st.error(f"验证码校验失败：{e}（重新点击生成会发送新的验证码）")

  # ---- 结果：一直保留到下一次生成 ----
  urls = state.get("exp_results")
  if urls:
    if state.get("exp_timing"):
      st.caption(f"耗时：{state['exp_timing']}")
    for col, url in zip(st.columns(len(urls)), urls):
      col.image(url, width="stretch")
      col.link_button("下载", url, width="stretch")


def _guest_failed(state, job, status, banner):
  """访客体验失败：退还次数，不显示内部报错"""
  state.pop("exp_job", None)
  trial.refund(job.get("trial"))
  banner.refresh()
  status.update(label="扩图失败，本次体验未扣除，请稍后重试", state="error")

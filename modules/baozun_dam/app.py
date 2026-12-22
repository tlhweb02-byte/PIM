"""素材生成页面（宝尊 DAM）：输入描述（可选参考图）→ 选模型 / 尺寸 / 格式 / 张数（质量固定「标准」） → 直接出图。

与智能扩图共用同一个宝尊账号。会话 id 和消息 id 一拿到就存进 session_state，
页面中途被打断只会继续查结果，不会重复提交扣费。
"""
import json
import statistics
import time
from pathlib import Path

import streamlit as st

import io

from PIL import Image

from modules import gallery, trial, usage
from modules.baozun_expand.app import get_api, prepare_image, public
from modules.baozun_expand.baozun_api import LoginRequired

from .dam_api import API_VERSION, MAX_N, check_custom_size, content_type, custom_size_rule, MAX_PROMPT, QUALITIES, DamAPI, build_payload, fit_custom_size, resize_to, size_options, slow_hint, validate

FORMAT_LABELS = {"jpeg": "JPG", "png": "PNG"}
REF_TYPES = ["jpg", "jpeg", "png", "webp", "bmp"]
MAX_REFS_UI = 8  # 页面上最多传几张（模型本身上限更高时也只取这么多，避免香港到上海传太久）


CSS_FILE = Path(__file__).resolve().parents[2] / "assets" / "dam.css"
PREVIEW_ONE = (420, 420)  # 只有一张时缩略图的最大宽高（像素）
PREVIEW_MANY = (240, 300)  # 多张并排时每张的最大宽高：桌面一行放得下 4 张
CARD_MIN = 240  # 卡片最小宽度，细长图下面的两个按钮也放得下
TIMINGS_FILE = Path(__file__).resolve().parents[2] / "data" / "dam_timings.json"
DEFAULT_ESTIMATE = 90  # 没有历史数据时的预计秒数
KEEP_TIMINGS = 20  # 每个模型保留最近多少次耗时


def _load_timings() -> dict:
  try:
    return json.loads(TIMINGS_FILE.read_text(encoding="utf-8"))
  except Exception:
    return {}


# 没有该质量档历史数据时的预计秒数（粗估：质量越高越慢；晚高峰「超高」大图曾在宝尊排队 14 分钟后超时）
DEFAULT_ESTIMATES = {"low": 60, "medium": 150, "high": 300}


def timing_key(model: str, quality: str | None = None) -> str:
  """耗时按「模型 + 质量档」分开统计；不支持质量参数的模型（如 Gemini）只按模型"""
  return f"{model}|{quality}" if quality else model


def estimate_seconds(model: str, quality: str | None = None) -> int:
  """按该模型、该质量档最近几次实际耗时的中位数估算。
  没有该质量档记录时：用该档的默认值（不能拿「标准」的耗时去估「超高」，会差好几倍）；
  不分质量的模型依次退回到该模型、全部记录、默认值"""
  timings = _load_timings()
  values = timings.get(timing_key(model, quality))
  if not values and quality:
    return DEFAULT_ESTIMATES.get(quality, DEFAULT_ESTIMATE)
  values = values or timings.get(model) or [v for vs in timings.values() for v in vs]
  return int(statistics.median(values)) if values else DEFAULT_ESTIMATE


def record_timing(model: str, seconds: float, quality: str | None = None):
  """记录一次实际耗时，供下次预计进度使用；写失败不影响出图"""
  try:
    timings = _load_timings()
    key = timing_key(model, quality)
    timings[key] = (timings.get(key) or [])[-(KEEP_TIMINGS - 1):] + [int(seconds)]
    tmp = TIMINGS_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(timings), encoding="utf-8")
    tmp.replace(TIMINGS_FILE)
  except Exception as e:
    print(f"[素材生成] 记录耗时失败：{e}")


def _progress_text(elapsed: float, estimate: int) -> str:
  if elapsed < estimate:
    return f"预计还需约 {estimate - elapsed:.0f} 秒（已等待 {elapsed:.0f} 秒，预计共 {estimate} 秒）"
  return f"比预计慢，仍在生成…（已等待 {elapsed:.0f} 秒，预计 {estimate} 秒）"


def prepare_reference(data: bytes, name: str):
  """参考图压到 1.5MB 内；DAM 只收 jpeg / png / webp，其它格式（如 BMP）转成 JPEG"""
  data, name, _, _ = prepare_image(data, name)
  if not content_type(data):
    buf = io.BytesIO()
    Image.open(io.BytesIO(data)).convert("RGB").save(buf, format="JPEG", quality=92)
    data, name = buf.getvalue(), name.rsplit(".", 1)[0] + ".jpg"
  return data, name


@st.cache_resource
def _dam_api(version: int) -> DamAPI:
  dam = DamAPI(get_api())
  dam.start_keepalive()  # 后台预先换好凭据并保持连接，用户点生成时不用现场登录
  return dam


def get_dam_api() -> DamAPI:
  return _dam_api(API_VERSION)


def _run_job(job, status):
  dam = get_dam_api()
  if not job.get("message"):
    if not job.get("conversation"):
      status.write("创建会话...")
      job["conversation"] = dam.create_conversation(job["prompt"], job["payload"]["model"])
    if job.get("refs") and not job["payload"]["sourceReferences"]:
      status.write(f"上传参考图 {len(job['refs'])} 张...")
      keys = dam.upload_references(job["conversation"], job["refs"])
      job["payload"]["sourceReferences"] = [{"objectKey": k, "index": i} for i, k in enumerate(keys, start=1)]
    status.write("提交生成任务...")
    job["message"] = dam.send(job["conversation"], job["payload"])
    job["submitted_at"] = time.time()
  status.write(f"{job['model_name']} 生成中...")
  model, quality = job["payload"]["model"], job["payload"].get("quality")
  estimate = job.setdefault("estimate", estimate_seconds(model, quality))
  bar = st.progress(0.0, text=_progress_text(0, estimate))
  try:
    return _wait_and_download(dam, job, status, bar, model, quality, estimate)
  except Exception:
    bar.empty()  # 失败后不留着「仍在生成」的进度条，免得以为还在跑
    raise


def _wait_and_download(dam, job, status, bar, model, quality, estimate):
  def tick(_):
    # 生成阶段占 0–90%：按预计时间推进，最多到 88%，真正出图后才进入下载阶段
    elapsed = time.time() - job["submitted_at"]
    bar.progress(min(elapsed / estimate, 1) * 0.88, text=_progress_text(elapsed, estimate))

  tick(0)
  images = dam.wait(job["message"], poll_interval=2, on_tick=tick)
  gen_seconds = time.time() - job["submitted_at"]
  record_timing(model, gen_seconds, quality)
  status.write("下载图片...")
  dl_start = time.time()
  ext = "jpg" if job["payload"]["outputFormat"] == "jpeg" else job["payload"]["outputFormat"]
  target = job.get("target")
  results = []
  for i, img in enumerate(images, start=1):
    def on_dl(done, total, i=i):
      # 下载阶段占 90–100%，按张数和每张已下载的字节推进
      frac = done / total if total else 0
      mb = f"{done / 1024 / 1024:.1f}" + (f" / {total / 1024 / 1024:.1f}" if total else "")
      bar.progress(0.9 + 0.1 * (i - 1 + frac) / len(images),
                   text=f"出图完成（{gen_seconds:.0f} 秒），正在下载第 {i}/{len(images)} 张：{mb} MB"
                        f"（已下载 {time.time() - dl_start:.0f} 秒）")

    on_dl(0, None)
    data, size = dam.image_bytes(img["id"], on_progress=on_dl), f"{img.get('width')}×{img.get('height')}"
    if target:
      # 生成尺寸是为满足模型下限放大过的，缩回用户填的尺寸
      data = resize_to(data, target[0], target[1], job["payload"]["outputFormat"])
      size = f"{target[0]}×{target[1]}（由 {size} 缩放）"
    results.append({"id": img["id"], "bytes": data, "name": f"dam_{job['message']}_{i}.{ext}", "size": size})
  bar.progress(1.0, text=f"全部完成：出图 {gen_seconds:.0f} 秒 · 下载 {time.time() - dl_start:.0f} 秒")
  print(f"[素材生成] {job['payload']['model']} {job['payload']['size']} 质量 {quality or '-'} {len(results)} 张 "
        f"参考图 {len(job.get('refs') or [])} 张 "
        f"出图 {gen_seconds:.0f} 秒 下载 {time.time() - dl_start:.0f} 秒")
  return results


def _record(job, ok, results=()):
  """记进数据统计（modules/usage.py）"""
  sent = job.get("submitted_at")
  usage.record("dam", ok, images=len(results), inputs=len(job.get("refs") or []),
               seconds=time.time() - sent if ok and sent else None, model=job.get("model_name", ""))


def _archive(job, results):
  """存预览图和描述，供站长的「生图记录」页查看（modules/gallery.py）；失败不影响出图"""
  gallery.save(results, job["prompt"], job.get("model_name", ""))


def _login_box(state, job_key="dam_job"):
  """自动读取邮箱验证码超时时，人工输入（与智能扩图共用登录）"""
  api = get_api()
  if not api.pending:
    return
  code = st.text_input("邮箱验证码", max_chars=6, key="dam_otp")
  if st.button("继续", type="primary", key="dam_otp_submit"):
    code = (code or "").strip()
    if not (len(code) == 6 and code.isdigit()):
      st.error("请输入 6 位数字验证码")
      return
    try:
      api.complete_login_with_otp(code)
      st.rerun()
    except Exception as e:
      api.pending = None
      state.pop(job_key, None)
      st.error(f"验证码校验失败：{public(e)}（重新点击生成会发送新的验证码）")


def render_ui():
  st.title("素材生成", anchor=False)
  st.html(CSS_FILE)
  state = st.session_state
  job = state.get("dam_job")
  guest = trial.is_guest()
  banner = trial.Banner("dam")
  locked = banner.reason
  dam = get_dam_api()

  try:
    models, default_model = dam.models()
  except LoginRequired:
    if guest:  # 验证码关系到宝尊账号，不对访客开放
      st.warning("素材生成暂时不可用，请稍后再试")
      return
    st.warning("需要邮箱验证码才能登录平台")
    _login_box(state)
    return
  except Exception as e:
    st.error("素材生成暂时不可用，请稍后再试" if guest else f"连接 DAM 失败：{public(e)}")
    if st.button("重试"):
      st.rerun()
    return
  names = {m["code"]: m["name"] for m in models}
  descs = {m["code"]: public(m.get("description") or "") for m in models}
  codes = list(names)

  # 所有工具页同一套版式：左栏输入，右栏设置，生成按钮放在右栏末尾（窄窗口两栏上下堆叠，顺序正好是输入 → 设置 → 生成）
  col_left, col_right = st.columns([3, 2], gap="medium")
  with col_right:
    with st.container(gap="xsmall"):
      model = st.selectbox("模型", codes, index=codes.index(default_model) if default_model in codes else 0,
                           format_func=names.get, key="dam_model")
      st.caption(descs.get(model, ""))
    try:
      caps = dam.capabilities(model)
    except Exception as e:
      st.error("素材生成暂时不可用，请稍后再试" if guest else f"读取模型参数失败：{public(e)}")
      return
    opts = size_options(caps)
    labels = [o["label"] for o in opts]
    default_size = caps.get("defaultSize")
    default_idx = next((i for i, o in enumerate(opts) if o["size"] == default_size or o["level"] == default_size), 0)
    size_label = st.selectbox("尺寸", labels, index=default_idx, key=f"dam_size_{model}")
    size_opt = dict(opts[labels.index(size_label)])
    size_error = ""
    target = None
    if size_opt["custom"]:
      step = int(caps.get("edgeMultiple") or 1)
      c1, c2 = st.columns(2)
      w = c1.number_input("宽", min_value=step, max_value=20000, value=1024, step=step, key=f"dam_w_{model}")
      h = c2.number_input("高", min_value=step, max_value=20000, value=1024, step=step, key=f"dam_h_{model}")
      size_opt["size"] = f"{int(w)}x{int(h)}"
      size_error = check_custom_size(w, h, caps)
      fit = fit_custom_size(w, h, caps) if size_error else None
      if fit:
        size_opt["size"] = f"{fit[0]}x{fit[1]}"
        target = (int(w), int(h))
        st.info(f"{size_error}：将按 {fit[0]}×{fit[1]} 生成，再自动缩放到 {int(w)}×{int(h)}")
        size_error = ""
      elif size_error:
        st.error(size_error)
      st.caption(custom_size_rule(caps))
    # 用户要求去掉「质量」选择项（2026-12-07），一律按「标准」出图；不支持质量参数的模型 build_payload 不会带上
    quality = QUALITIES["标准"]
    fmts = caps.get("outputFormats") or ["png"]
    fmt = fmts[0]
    if len(fmts) > 1:
      fmt = st.segmented_control("格式", fmts, default=fmts[0], format_func=lambda f: FORMAT_LABELS.get(f, f),
                                 key=f"dam_fmt_{model}") or fmts[0]
    if guest:
      n = 1
      st.caption("免费体验生成 1 张")
    else:
      n = st.slider("生成数量", min_value=1, max_value=MAX_N, value=1, key="dam_n", help="按张数扣 DAM 额度")
    max_refs = min(int(caps.get("maxSourceImages") or 0), MAX_REFS_UI)

  with col_left:
    prompt = st.text_area("描述", key="dam_prompt", height=220, max_chars=MAX_PROMPT,
                          placeholder="描述你想生成的图片，例如：白底商品主图、促销海报…")
    error = validate(prompt) or size_error
    refs = []
    if max_refs:
      files = st.file_uploader(f"参考图（可选，最多 {max_refs} 张）", type=REF_TYPES,
                               accept_multiple_files=True, key="dam_refs",
                               help="例如商品原图：平台的「商品锁定」技能会以它为主体，只生成周围场景")
      files_error = trial.check_files([(f.name, f.getvalue()) for f in files[:max_refs]]) if guest and files else ""
      if files_error:
        st.error(files_error)
        files, error = [], files_error
      for f in (files or [])[:max_refs]:
        refs.append(prepare_reference(f.getvalue(), f.name))
      if files and len(files) > max_refs:
        st.warning(f"当前模型最多 {max_refs} 张参考图，只会使用前 {max_refs} 张")
      if refs:
        st.image([d for d, _ in refs], width=72)
      hint = slow_hint(model, size_opt, bool(refs))
      if hint:
        st.info(hint)
    else:
      st.caption("当前模型不支持参考图")
    with st.container(key="dam-note"):
      st.caption("直接出图，不走 DAM 智能体反问；平台强制技能（如商品锁定）由 DAM 自动附加，"
                 "上传商品原图作参考图效果更好。")

  with col_right:
    start = st.button(f"生成 {n} 张", type="primary", width="stretch",
                      disabled=bool(error) or bool(job) or bool(locked))

  trial_id = None
  if start and guest:
    trial_id = trial.claim("dam")
    banner.refresh()
    start = bool(trial_id)
  if start:
    job = {"trial": trial_id, "prompt": prompt.strip(), "model_name": names.get(model, model),
           "payload": build_payload(prompt, model, caps, size_opt, quality, fmt, n),
           "refs": refs, "target": target, "conversation": None, "message": None}
    state["dam_job"] = job
    state.pop("dam_results", None)

  if job:
    status = st.status("正在生成素材...", expanded=True)
    try:
      results = _run_job(job, status)
      _record(job, True, results)
      _archive(job, results)
      state["dam_results"] = {"images": results, "prompt": job["prompt"], "model": job["model_name"]}
      state.pop("dam_job", None)
      status.update(label=f"生成完成 · {len(results)} 张", state="complete", expanded=False)
    except LoginRequired:
      if guest:
        _record(job, False)
        _guest_failed(state, job, status, banner)
      else:
        status.update(label="需要邮箱验证码才能登录平台", state="running")
    except Exception as e:
      _record(job, False)
      if guest:
        print(f"[素材生成] 访客体验失败：{e}")
        _guest_failed(state, job, status, banner)
      else:
        state.pop("dam_job", None)
        status.update(label=f"生成失败：{public(e)}", state="error")

  if not guest:
    _login_box(state)

  result = state.get("dam_results")
  if result:
    st.caption(f"{result['model']} · {result['prompt'][:80]}")
    _result_gallery(result["images"])

  if not guest:  # 历史里是所有人的图，不对访客开放
    _recent_section(state)


def preview_width(data: bytes, box: tuple[int, int]) -> int:
  """缩略图宽度：按原比例放进 box（宽, 高），小图不放大；读不出尺寸时用框宽"""
  try:
    w, h = Image.open(io.BytesIO(data)).size
  except Exception:
    return box[0]
  return max(1, round(w * min(box[0] / w, box[1] / h, 1)))


def _result_gallery(imgs):
  """生成结果：图片限制在固定的框里，下载按钮不用滚动就能看到；要看细节点「查看大图」"""
  box = PREVIEW_ONE if len(imgs) == 1 else PREVIEW_MANY
  with st.container(horizontal=True, gap="small", key="dam-results"):  # 一行放不下时自动换行
    for img in imgs:
      width = preview_width(img["bytes"], box)
      with st.container(width=max(width, CARD_MIN), gap="small"):
        st.image(img["bytes"], caption=img["size"], width=width)
        with st.container(horizontal=True, gap="small"):
          st.download_button("下载", img["bytes"], file_name=img["name"], width="stretch",
                             icon=":material/download:", on_click="ignore", key=f"dl_{img['name']}")
          if st.button("查看大图", width="stretch", icon=":material/zoom_in:", key=f"zoom_{img['name']}"):
            _zoom(img)


@st.dialog("查看大图", width="large")
def _zoom(img):
  with st.container(key="dam-zoom"):
    st.image(img["bytes"], width="stretch")
  st.caption(img["size"])


def _guest_failed(state, job, status, banner):
  """访客体验失败：退还次数，不显示内部报错"""
  state.pop("dam_job", None)
  trial.refund(job.get("trial"))
  banner.refresh()
  status.update(label="生成失败，本次体验未扣除，请稍后重试", state="error")


def _recent_section(state):
  """DAM 历史里最近生成的图：页面断开重连后找回结果（只读，不扣额度）"""
  with st.container(key="dam-recent").expander("最近生成（DAM 历史）", expanded=bool(state.get("dam_recent"))):
    st.caption("页面断开或刷新后，之前生成好的图可以在这里找回；这里只读取历史，不会扣额度。")
    if st.button("加载最近 5 次", key="dam_recent_load"):
      try:
        dam = get_dam_api()
        items = dam.recent(5)
        for it in items:
          for im in it["images"]:
            im["url"] = dam.image_url(im["id"])
        state["dam_recent"] = items
      except Exception as e:
        st.error(f"读取历史失败：{public(e)}")
    items = state.get("dam_recent")
    if items == []:
      st.caption("还没有生成记录")
    for it in items or []:
      st.markdown(f"**{it['created']}** · {it['title'][:60]}")
      cols = st.columns(4)
      for col, im in zip(cols, it["images"][:4]):
        if im.get("url"):
          col.image(im["url"], caption=f"{im.get('width')}×{im.get('height')}", width="stretch")
          col.link_button("下载原图", im["url"], width="stretch")

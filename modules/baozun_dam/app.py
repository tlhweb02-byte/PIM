"""素材生成页面（宝尊 DAM）：输入描述（可选参考图）→ 选模型 / 尺寸 / 格式 / 张数（质量固定「标准」） → 直接出图。

与智能扩图共用同一个宝尊账号。会话 id 和消息 id 一拿到就存进 session_state，
页面中途被打断只会继续查结果，不会重复提交扣费；登录用户的任务编号还会存盘（jobs.py），刷新后也能继续查询。
"""
import datetime
import json
import statistics
import time
from pathlib import Path

import streamlit as st

import io

from PIL import Image

from modules import auth, carry, gallery, trial, usage
from modules.baozun_expand.app import get_api, prepare_image, public
from modules.baozun_expand.baozun_api import LoginRequired

from . import jobs
from .dam_api import API_VERSION, MAX_N, JobFailed, check_custom_size, content_type, custom_size_rule, MAX_PROMPT, QUALITIES, DamAPI, build_payload, fit_custom_size, resize_to, size_options, skill_error, slow_hint, validate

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
KEEP_RESULTS = 8  # 「再来一张」时页面上最多同时留几张原图（服务器内存小）
MAX_SKILLS = 5  # 平台没有上限；选太多要求会互相冲突
HISTORY_PAGE = 8  # 「我的生成记录」一次显示几张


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
  return max(1, int(statistics.median(values))) if values else DEFAULT_ESTIMATE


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
    jobs.add(job)  # 要紧跟在提交之后：再往下任何一步都可能因为页面断开而停住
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
  if not job.get("resumed"):  # 隔了一段时间才继续查询的，算不出真实耗时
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
  sent = None if job.get("resumed") else job.get("submitted_at")
  usage.record("dam", ok, images=len(results), inputs=job.get("inputs", len(job.get("refs") or [])),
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
  user = None if guest else auth.current_user()["username"]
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
    skills = [] if guest else _skill_picker(dam, state)  # 技能名里有合作品牌，不对访客显示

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
      picked = [] if guest else state.get("dam_picked") or []  # 从生成结果里选来的，已经压缩过
      refs = picked[:max_refs]
      for f in (files or [])[:max_refs - len(refs)]:
        refs.append(prepare_reference(f.getvalue(), f.name))
      if len(files or []) + len(picked) > max_refs:
        st.warning(f"当前模型最多 {max_refs} 张参考图，只会使用前 {max_refs} 张")
      if refs:
        st.image([d for d, _ in refs], width=72)
      if picked:
        st.button(f"移除从结果里选的 {len(picked)} 张", key="dam_unpick", icon=":material/close:",
                  on_click=lambda: state.pop("dam_picked", None))
      hint = slow_hint(model, size_opt, bool(refs))
      if hint:
        st.info(hint)
    else:
      st.caption("当前模型不支持参考图")
    conflict = skill_error(skills, bool(refs))
    if conflict:
      st.error(conflict)
      error = error or conflict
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
    job = {"trial": trial_id, "user": user, "skills": [s["name"] for s in skills], "prompt": prompt.strip(), "model_name": names.get(model, model),
           "payload": build_payload(prompt, model, caps, size_opt, quality, fmt, n),
           "refs": refs, "target": target, "conversation": None, "message": None}
    job["payload"]["skillCodes"] = [s["code"] for s in skills]
    state["dam_job"] = job
    state.pop("dam_results", None)

  notice = state.pop("dam_notice", None)
  if notice and not job:
    (st.success if notice[0] == "complete" else st.warning if notice[0] == "waiting" else st.error)(notice[1])

  if job:
    status = st.status("正在生成素材...", expanded=True)

    def finish(kind, label):
      state.pop("dam_job", None)
      if start:
        status.update(label=label, state="error" if kind == "waiting" else kind, expanded=False)
      else:  # 继续查询、再来一张：画页面时任务还在，生成按钮是灰的，重画一次才能再点
        state["dam_notice"] = (kind, label)
        st.rerun()

    try:
      results = _run_job(job, status)
      if jobs.finish(job, jobs.DONE):  # 另一个标签页已经取回过的，不重复记
        _record(job, True, results)
        _archive(job, results)
      state["dam_results"] = {"images": (results + job.get("keep", []))[:KEEP_RESULTS], "prompt": job["prompt"],
                              "model": job["model_name"], "skills": job.get("skills") or [], "again": _again(job)}
      finish("complete", f"生成完成 · {len(results)} 张")
    except LoginRequired:
      if guest:
        _record(job, False)
        _guest_failed(state, job, status, banner)
      else:
        status.update(label="需要邮箱验证码才能登录平台", state="running")
    except Exception as e:
      if user and job.get("message") and not isinstance(e, JobFailed):
        print(f"[素材生成] 任务 {job['message']} 暂时没拿到结果：{e}")
        finish("waiting", f"暂时没拿到结果：{public(e)}。任务没有丢，点下面的「继续查询」，不会重复扣额度")
      elif jobs.finish(job, jobs.FAILED):
        _record(job, False)
      if guest:
        print(f"[素材生成] 访客体验失败：{e}")
        _guest_failed(state, job, status, banner)
      elif state.get("dam_job"):
        finish("error", f"生成失败：{public(e)}")

  if not guest:
    _login_box(state)
    _pending_section(state, user)

  result = state.get("dam_results")
  if result:
    skill_note = f" · 技能：{'、'.join(result['skills'])}" if result.get("skills") else ""
    st.caption(f"{result['model']}{skill_note} · {result['prompt'][:80]}")
    _result_gallery(result["images"], editable=not guest)
    if result.get("again") and not guest:
      st.button("再来一张", icon=":material/refresh:", key="dam_again", on_click=_start_again,
                help="用同样的描述、参考图和设置再生成 1 张，会扣 1 张的额度")

  if not guest:
    _history_section(state, user)


def _skill_picker(dam, state) -> list:
  """技能多选，返回选中的项"""
  options = {s["code"]: s for s in dam.skills()}
  if not options:
    return []
  if "dam_skills" in state:  # 平台下架的技能要先去掉，不然选择框会报错
    state["dam_skills"] = [c for c in state["dam_skills"] if c in options]
  with st.container(gap="xsmall"):
    codes = st.multiselect("技能（可选）", list(options), format_func=lambda c: options[c]["name"], key="dam_skills",
                           max_selections=MAX_SKILLS, select_all=False, placeholder=f"不选也能生成，最多选 {MAX_SKILLS} 个",
                           help="平台预设的出图要求，例如白底主图、大促海报。一般选 1～2 个，选多了要求可能互相冲突")
    for c in codes:
      if options[c]["desc"]:
        st.caption(f"{options[c]['name']}：{public(options[c]['desc'])}")
  return [options[c] for c in codes]


def _again(job):
  """「再来一张」要用的任务；继续查询找回的任务已经没有参考图原件，不能照原样再来"""
  if job.get("resumed") and job.get("inputs"):
    return None
  return {**{k: job.get(k) for k in ("prompt", "model_name", "refs", "target", "skills", "user")},
          "payload": {**job["payload"], "n": 1, "sourceReferences": []}}


def _start_again():
  state = st.session_state
  result = state.get("dam_results") or {}
  if state.get("dam_job") or not result.get("again"):  # 连点两下只算一次，免得重复扣额度
    return
  again = result["again"]
  state["dam_job"] = {**again, "payload": dict(again["payload"]), "keep": result["images"],
                      "conversation": None, "message": None}


def _pick_reference(img):
  """生成结果加进参考图"""
  state = st.session_state
  try:
    ref = prepare_reference(img["bytes"], img["name"])
  except Exception as e:
    st.toast(f"加入参考图失败：{public(e)}")
    return
  picked = state.get("dam_picked") or []
  if ref not in picked:
    state["dam_picked"] = [*picked, ref][-MAX_REFS_UI:]
  st.toast("已加入参考图，改好描述后点生成", icon=":material/check:")


def _pending_section(state, user):
  """还没拿到结果的任务：刷新、断开或等太久之后接着查"""
  items = jobs.pending(user)
  if not items or state.get("dam_job"):
    return
  with st.container(border=True, key="dam-pending"):
    st.markdown(f"**有 {len(items)} 个任务还没取回结果**")
    st.caption("只查结果，不会重复扣额度。如果另一个标签页正在生成，等那边完成就行。")
    for item in items:
      with st.container(horizontal=True, vertical_alignment="center", gap="small"):
        when = datetime.datetime.fromtimestamp(item["submitted_at"], usage.BEIJING).strftime("%m-%d %H:%M")
        st.text(f"{when} · {item['model_name']} · {item['prompt'][:40]}", width="stretch")
        st.button("继续查询", key=f"dam_resume_{item['message']}", icon=":material/sync:",
                  on_click=_resume, args=(item,))
        st.button("不要了", key=f"dam_drop_{item['message']}", on_click=_drop, args=(item,))


def _resume(item):
  st.session_state.setdefault("dam_job", item)


def _drop(item):
  if jobs.finish(item, jobs.FAILED):
    _record(item, False)


def preview_width(data: bytes, box: tuple[int, int]) -> int:
  """缩略图宽度：按原比例放进 box（宽, 高），小图不放大；读不出尺寸时用框宽"""
  try:
    w, h = Image.open(io.BytesIO(data)).size
  except Exception:
    return box[0]
  return max(1, round(w * min(box[0] / w, box[1] / h, 1)))


def _result_gallery(imgs, editable=False):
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
        if editable:
          _edit_menu(img)


def _edit_menu(img):
  """不用下载再上传，直接接着改"""
  with st.popover("接着改", icon=":material/edit:", width="stretch", key=f"edit_{img['name']}"):
    st.button("当参考图", key=f"ref_{img['name']}", icon=":material/add_photo_alternate:", width="stretch",
              on_click=_pick_reference, args=(img,))
    for target, label, icon in carry.targets():
      if st.button(label, key=f"{target}_{img['name']}", icon=icon, width="stretch"):
        carry.send(target, img["name"], img["bytes"])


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


def my_images(user) -> list:
  """这个用户自己生成的图，新的在前（modules/gallery.py 的存档）"""
  if not user or user in (usage.GUEST, usage.HISTORY):  # 这两个名字下是访客和早期不知道是谁的图
    return []
  return [r for r in gallery.load() if r["user"] == user]


def _history_section(state, user):
  """只列本人的图：平台账号是所有人共用的，不能直接列平台历史"""
  with st.container(key="dam-recent").expander("我的生成记录"):
    rows = my_images(user)
    if not rows:
      st.caption("还没有生成记录。生成成功的图会自动出现在这里。")
      return
    st.caption(f"共 {len(rows)} 张。其他用户看不到你的图，站长可以查看。")
    limit = state.get("dam_history_limit", HISTORY_PAGE)
    with st.container(horizontal=True, gap="small", key="dam-history"):
      for row in rows[:limit]:
        _history_card(state, row)
    if len(rows) > limit and st.button("再看一些", key="dam_history_more"):
      state["dam_history_limit"] = limit + HISTORY_PAGE
      st.rerun()


def _history_card(state, row):
  key = row["image_id"]
  with st.container(width=CARD_MIN, gap="small"):
    path = gallery.image_path(row)
    when = datetime.datetime.fromtimestamp(row["ts"], usage.BEIJING).strftime("%m-%d %H:%M")
    if path.exists():
      data = path.read_bytes()
      st.image(data, width=preview_width(data, PREVIEW_MANY))
    st.caption(f"{when} · {row['model']}")
    st.text(row["prompt"][:40])
    urls = state.setdefault("dam_history_urls", {})  # 图片编号 → (临时地址, 取到的时间)
    url, got = urls.get(key, ("", 0))
    if url and time.time() - got < 900:  # 地址约 20 分钟失效，15 分钟后重新取
      st.link_button("打开原图", url, width="stretch")
    elif st.button("获取原图", key=f"dam_orig_{key}", icon=":material/download:", width="stretch"):
      try:
        with st.spinner("正在获取..."):
          url = get_dam_api().image_url(key)
        if not url:
          raise ValueError("平台没有返回地址，原图可能已被删除")
        urls[key] = (url, time.time())
      except Exception as e:
        st.error(f"获取失败：{public(e) or '平台需要重新登录'}")
      else:
        st.rerun()

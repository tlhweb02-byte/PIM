"""图片生成页面：输入提示词 → 选模型 / 比例（可选参考图）→ 生成 1–4 张（按张数扣额度）。

与智能扩图共用同一个宝尊账号会话（get_api）。批次编号一拿到就存进 session_state，
页面中途被打断只会继续查结果，不会重复提交扣费。
"""
import time

import streamlit as st

from .app import get_api, prepare_image
from .baozun_api import LoginRequired
from .generate_api import (
    GENERATE_NUMBER, KELING_RATIOS, MAX_NUMBER, MAX_PROMPT, MODELS, RATIOS,
    BaozunGenerateAPI, validate,
)

REF_TYPES = ["jpg", "jpeg", "png", "bmp"]


@st.cache_resource
def get_gen_api() -> BaozunGenerateAPI:
  return BaozunGenerateAPI(get_api())


def _run_job(job, status):
  gen = get_gen_api()
  if not job.get("batch"):
    codes = []
    for i, (data, name) in enumerate(job["refs"], start=1):
      status.write(f"上传参考图 {i}/{len(job['refs'])}...")
      codes.append(gen.upload_reference(data, name)["code"])
    status.write("提交生成任务...")
    job["batch"] = gen.create(job["prompt"], job["model"], job["ratio"], codes, job.get("number", GENERATE_NUMBER))
    job["submitted_at"] = time.time()
  status.write(f"{job['model']} 生成中...")
  waited = st.empty()
  urls = gen.wait(job["batch"], on_tick=lambda s: waited.caption(
      f"已等待 {time.time() - job['submitted_at']:.0f} 秒"))
  waited.empty()
  print(f"[图片生成] {job['model']} {job['ratio']} {job.get("number", GENERATE_NUMBER)} 张 参考图 {len(job['refs'])} 张 "
        f"{time.time() - job['submitted_at']:.0f} 秒")
  return urls


def render_ui():
  st.title("图片生成", anchor=False)
  state = st.session_state
  job = state.get("gen_job")

  col_left, col_right = st.columns([3, 2])
  with col_right:
    model = st.selectbox("模型", list(MODELS), key="gen_model")
    ratios = KELING_RATIOS if model.startswith("可灵") else RATIOS
    ratio = st.segmented_control("比例", ratios, default="1:1", key="gen_ratio") or "1:1"
    number = st.slider("生成数量", min_value=1, max_value=MAX_NUMBER, value=GENERATE_NUMBER, key="gen_number",
                       help="按张数扣宝尊额度")
    max_refs = MODELS[model]["refs"]
    refs = []
    if max_refs:
      files = st.file_uploader(
          f"参考图（可选，最多 {max_refs} 张）", type=REF_TYPES,
          accept_multiple_files=True, key="gen_refs",
      )
      for f in (files or [])[:max_refs]:
        data, name, _, _ = prepare_image(f.getvalue(), f.name)
        refs.append((data, name))
      if files and len(files) > max_refs:
        st.warning(f"只会使用前 {max_refs} 张参考图")
      if refs:
        st.image([d for d, _ in refs], width=72)
    else:
      st.caption(f"{model} 只支持文生图")

  with col_left:
    if "gen_prompt_translated" in state:  # 翻译结果要在输入框渲染前写入
      state["gen_prompt"] = state.pop("gen_prompt_translated")
    prompt = st.text_area(
        "提示词", key="gen_prompt", height=200, max_chars=MAX_PROMPT,
        placeholder='描述你想要的画面，支持中英文；需要渲染的文字用双引号括起来，例如 "Merry Christmas"',
    )
    c1, c2 = st.columns(2)
    if c1.button("翻译成英文", width="stretch", disabled=not (prompt or "").strip() or bool(job)):
      try:
        state["gen_prompt_translated"] = get_gen_api().translate(prompt)
        st.rerun()
      except LoginRequired:
        st.warning("需要邮箱验证码才能登录宝尊，请在下方输入")
      except Exception as e:
        st.error(str(e))
    error = validate(prompt, model, len(refs))
    start = c2.button(f"生成 {number} 张", type="primary", width="stretch",
                      disabled=bool(error) or bool(job))
    if error and (prompt or "").strip():
      st.caption(error)

  if start:
    job = {"prompt": prompt.strip(), "model": model, "ratio": ratio, "refs": refs, "batch": None, "number": int(number)}
    state["gen_job"] = job
    state.pop("gen_results", None)

  # ---- 执行 / 继续任务 ----
  if job:
    status = st.status("正在生成图片...", expanded=True)
    try:
      urls = _run_job(job, status)
      state["gen_results"] = {"urls": urls, "prompt": job["prompt"], "model": job["model"], "ratio": job["ratio"]}
      state.pop("gen_job", None)
      status.update(label=f"生成完成 · {len(urls)} 张", state="complete", expanded=False)
    except LoginRequired:
      status.update(label="需要邮箱验证码才能登录宝尊", state="running")
    except Exception as e:
      state.pop("gen_job", None)
      status.update(label=f"生成失败：{e}", state="error")

  # ---- 人工验证码（自动读取邮箱超时时，与智能扩图共用）----
  api = get_api()
  if api.pending:
    code = st.text_input("邮箱验证码", max_chars=6, key="gen_otp")
    if st.button("继续", type="primary", key="gen_otp_submit"):
      code = (code or "").strip()
      if not (len(code) == 6 and code.isdigit()):
        st.error("请输入 6 位数字验证码")
      else:
        try:
          api.complete_login_with_otp(code)
          st.rerun()
        except Exception as e:
          api.pending = None
          state.pop("gen_job", None)
          st.error(f"验证码校验失败：{e}（重新点击生成会发送新的验证码）")

  # ---- 结果：保留到下一次生成 ----
  result = state.get("gen_results")
  if result:
    st.caption(f"{result['model']} · {result['ratio']} · {result['prompt'][:80]}")
    cols = st.columns(len(result["urls"]))
    for col, url in zip(cols, result["urls"]):
      col.image(url, width="stretch")
      col.link_button("下载", url, width="stretch")

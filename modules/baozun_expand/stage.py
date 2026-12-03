"""智能扩图的拖拽预览：在图上直接拖动虚线框的边 / 角来设定扩展范围，拖原图挪位置。

前端是 st.components.v2 的内联组件（assets/expand_stage.js / .css），
松手后把四边比例（整数百分比）作为一次性事件发回，由 on_change 回调写进
session_state 的 exp_edge_*，并把「目标比例」切到「四边」。
"""
import base64
import io
import pathlib

import streamlit as st
from PIL import Image

KEY = "exp_stage"
SIDES = ("top", "bottom", "left", "right")
MAX_PCT = 300  # 回传值的上限（防止异常数据），界面上单边最多 100% 或当前值
_ASSETS = pathlib.Path(__file__).resolve().parents[2] / "assets"
_component = (None, None)  # (组件管理器, 挂载函数)：换了运行时（例如测试）要重新注册


def _get_component():
  global _component
  from streamlit.components.v2.get_bidi_component_manager import get_bidi_component_manager
  manager = get_bidi_component_manager()
  if _component[0] is not manager:
    _component = (manager, st.components.v2.component(
        "rako_expand_stage",
        css=(_ASSETS / "expand_stage.css").read_text(encoding="utf-8"),
        js=(_ASSETS / "expand_stage.js").read_text(encoding="utf-8"),
    ))
  return _component[1]


def thumb_uri(image: Image.Image, side: int = 720) -> str:
  """预览用的小图（JPEG data URI），透明图垫白底"""
  im = image.copy()
  im.thumbnail((side, side))
  if im.mode in ("RGBA", "LA", "PA") or (im.mode == "P" and "transparency" in im.info):
    im = im.convert("RGBA")
    bg = Image.new("RGB", im.size, (255, 255, 255))
    bg.paste(im, mask=im.getchannel("A"))
    im = bg
  buf = io.BytesIO()
  im.convert("RGB").save(buf, format="JPEG", quality=82)
  return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def edges_of_canvas(c: dict, ow: int, oh: int) -> dict:
  """画布四边距 → 相对原图的比例（预设比例、自定义尺寸也能在图上接着拖）"""
  return {"top": c["top_d"] / oh, "bottom": c["bottom_d"] / oh,
          "left": c["left_d"] / ow, "right": c["right_d"] / ow}


def parse_edges(value) -> dict | None:
  """校验前端发回的四边百分比，返回 {side: int}；格式不对返回 None"""
  if not isinstance(value, dict):
    return None
  out = {}
  for s in SIDES:
    v = value.get(s)
    if isinstance(v, bool) or not isinstance(v, (int, float)):
      return None
    out[s] = max(0, min(MAX_PCT, int(round(v))))
  return out


def _on_edges():
  state = st.session_state
  value = (state.get(KEY) or {}).get("edges")
  edges = parse_edges(value)
  if edges is None:
    return
  for s, v in edges.items():
    state[f"exp_edge_{s}"] = v
  state["exp_ratio"] = "四边"
  state["exp_stage_ack"] = str(value.get("id", ""))[:32]


def render(image: Image.Image, ow: int, oh: int, canvas: dict):
  e = edges_of_canvas(canvas, ow, oh)
  data = {
      "src": thumb_uri(image), "ow": ow, "oh": oh, "edges": e,
      "max": {s: max(1.0, e[s]) for s in SIDES},
      "ack": st.session_state.get("exp_stage_ack", ""),
  }
  _get_component()(key=KEY, data=data, on_edges_change=_on_edges)

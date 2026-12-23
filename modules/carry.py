"""把一张图从一个页面带到另一个页面：素材生成的结果直接送去抠图、放大、扩图，不用先下载再上传。

上传框的内容不能由代码填，所以带过来的图存在 session_state，由目标页面和上传框里的图合在一起用。
"""
import streamlit as st

# 目标 → (按钮文字, 图标, 目标页面上传框的 key)；页面对象由 app.py 每次运行时登记
TARGETS = {"cutout": ("去抠图", ":material/content_cut:", "cut_files"),
           "upscale": ("去高清放大", ":material/zoom_in:", "up_files"),
           "expand": ("去智能扩图", ":material/expand_content:", "exp_file")}


class Carried:
  """和 Streamlit 的上传文件一样用：.name、.getvalue()"""

  def __init__(self, name: str, data: bytes):
    self.name, self._data = name, data

  def getvalue(self) -> bytes:
    return self._data


def register(pages: dict):
  st.session_state["carry_pages"] = pages


def targets() -> list:
  """当前能去的页面：[(目标, 按钮文字, 图标)]"""
  pages = st.session_state.get("carry_pages") or {}
  return [(k, label, icon) for k, (label, icon, _) in TARGETS.items() if k in pages]


def send(target: str, name: str, data: bytes):
  """带着图跳到目标页面（之前带过去的会被换掉）"""
  st.session_state[f"carry_{TARGETS[target][2]}"] = Carried(name, data)
  st.switch_page(st.session_state["carry_pages"][target])


def received(key: str) -> list:
  """目标页面取带过来的图：没有时返回空列表；显示一行说明和「移除」"""
  item = st.session_state.get(f"carry_{key}")
  if not item:
    return []
  with st.container(horizontal=True, vertical_alignment="center", gap="small"):
    st.caption(f"已带入素材生成的图：{item.name}")
    st.button("移除", key=f"carry_drop_{key}", icon=":material/close:",
              on_click=lambda: st.session_state.pop(f"carry_{key}", None))
  return [item]

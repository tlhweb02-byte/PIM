"""生图记录（/gen-log）：素材生成有多少人在用、每天出多少图、图片本身。只有站长（mod_pc.OWNER）能看。

次数和张数来自 usage 的 events 表，图片来自 gallery（2026-12-23 起自动存，之前的由 tools/backfill_gallery.py 补录）。
"""
import datetime
import html
from contextlib import closing
from itertools import groupby
from pathlib import Path

import pandas as pd
import streamlit as st

from modules import auth, gallery, mod_pc, mod_stats, usage

ASSETS = Path(__file__).resolve().parent.parent / "assets"
RANGES = ["今天", "近 7 天", "近 30 天", "全部", "自定义"]
PAGE = 24  # 一次显示多少张
UNNAMED = (usage.GUEST, usage.HISTORY)  # 不算「使用用户」：访客不知道是几个人，历史日志不知道是谁
WEEKDAYS = "一二三四五六日"


def is_owner() -> bool:
  user = auth.current_user()
  return bool(user) and user["username"] == mod_pc.OWNER


def registered() -> int:
  try:
    with closing(auth._connect()) as conn:
      return conn.execute("SELECT count(*) FROM users").fetchone()[0]
  except Exception:
    return 0


def named_users(events) -> set:
  return {e["user"] for e in events} - {*UNNAMED, ""}


def by_user(events) -> list[dict]:
  """每个使用者：任务、成功、出图、最近使用；出图多的在前"""
  last = {}
  for e in events:
    name = e["user"] or usage.GUEST
    last[name] = max(last.get(name, 0), e["ts"])
  rows = mod_stats.group_events(events, lambda e: e["user"] or usage.GUEST, "使用者")
  return [{**r, "最近使用": clock(last[r["使用者"]], "%Y-%m-%d %H:%M")} for r in rows]


def by_bucket(events, start, end, grain) -> pd.DataFrame:
  """每日 / 周 / 月的出图张数和使用人数（同一人在一个周期内只算一次）"""
  buckets, d = {}, start
  while d <= end:
    buckets.setdefault(mod_stats.bucket_key(d.isoformat(), grain), [])
    d += mod_stats.DAY
  for e in events:
    buckets.setdefault(mod_stats.bucket_key(e["day"], grain), []).append(e)
  return pd.DataFrame([{"日期": k, "出图张数": sum(e["images"] for e in evs if e["ok"]),
                        "使用人数": len(named_users(evs))} for k, evs in sorted(buckets.items())])


def clock(ts, fmt="%H:%M") -> str:
  return datetime.datetime.fromtimestamp(ts, usage.BEIJING).strftime(fmt)


def day_title(day, count) -> str:
  d = datetime.date.fromisoformat(day)
  return f"{day} 周{WEEKDAYS[d.weekday()]} · 出图 {count} 张"


def render_ui():
  # app.py 已经只给站长注册这个页面，这里再核对一次：里面是所有人的图和描述
  if not is_owner():
    st.error("没有权限查看")
    return
  st.html(ASSETS / "stats.css")
  st.html(ASSETS / "gen_log.css")
  with st.container(key="stats-hero"):
    st.title("生图记录", anchor=False)
    st.html('<p class="stats-lead">素材生成有谁在用、每天出了多少图。只有你能看到这个页面，按北京时间统计。</p>')

  today = usage.today()
  all_events = [e for e in usage.load() if e["tool"] == "dam"]
  first = mod_stats.parse_day(all_events[0]["day"]) if all_events else None
  with st.container(key="stats-filter", horizontal=True, vertical_alignment="bottom", gap="medium"):
    choice = st.segmented_control("时间范围", RANGES, default="近 30 天", key="genlog_range") or "近 30 天"
    custom = None
    if choice == "自定义":
      custom = st.date_input("起止日期", value=(today - 29 * mod_stats.DAY, today), max_value=today, key="genlog_dates", width=280)
      custom = custom if isinstance(custom, (tuple, list)) else (custom,)
  start, end = mod_stats.period(choice, today, first, custom)
  events = [e for e in all_events if start.isoformat() <= e["day"] <= end.isoformat()]

  _summary(events, all_events, today)
  if not events:
    st.info("这段时间没有人用过素材生成，可以换个时间范围。")
    return
  _charts(events, start, end)
  _users(events)
  _gallery(events, start, end)


def _summary(events, all_events, today):
  ok = [e for e in events if e["ok"]]
  now = [e for e in all_events if e["day"] == today.isoformat()]
  guests = sum(e["user"] == usage.GUEST for e in events)
  num, kpi = mod_stats.num, mod_stats.kpi_html
  st.html('<div class="stats-kpis">' + "".join([
      kpi("使用用户", num(len(named_users(events))), "人", f"累计 {len(named_users(all_events))} 人用过 / 共注册 {registered()} 人"),
      kpi("出图", num(sum(e["images"] for e in ok)), "张", f"今天 {sum(e['images'] for e in now if e['ok'])} 张"),
      kpi("生成任务", num(len(events)), "次", f"成功 {len(ok)} 次，失败 {len(events) - len(ok)} 次"),
      kpi("访客体验", num(guests), "次", "没登录的人，无法区分是谁"),
  ]) + "</div>")


def _charts(events, start, end):
  grain = mod_stats.default_grain((end - start).days + 1)
  df = by_bucket(events, start, end, grain)
  name = {"按日": "每天", "按周": "每周", "按月": "每月"}[grain]
  for col, field, unit, color in zip(st.columns(2), ("出图张数", "使用人数"), ("张", "人"), mod_stats.PALETTE):
    with col:
      st.html(f'<h2 class="stats-h3">{name}{field}</h2>')
      st.altair_chart(mod_stats.single_chart(df, field, unit, color, grain), width="stretch")


def _users(events):
  st.html('<h2 class="stats-h2">谁在用</h2>')
  st.dataframe(pd.DataFrame(by_user(events)), hide_index=True, width="stretch")
  if any(e["user"] == usage.HISTORY for e in events):
    st.caption(f"「{usage.HISTORY}」是 12 月 4 日统计上线前的任务，当时没记录使用者，不计入使用用户。")


def _gallery(events, start, end):
  st.html('<h2 class="stats-h2">生成的图片</h2>')
  rows = gallery.load(start, end)
  c_user, _ = st.columns([2, 5])
  who = c_user.selectbox("使用者", ["全部", *(r["使用者"] for r in by_user(events))], key="genlog_user")
  if who != "全部":
    rows = [r for r in rows if r["user"] == who]
    events = [e for e in events if (e["user"] or usage.GUEST) == who]
  made = sum(e["images"] for e in events if e["ok"])
  if made > len(rows):
    st.caption(f"共出图 {made} 张，其中 {made - len(rows)} 张没有存档，看不到图片。")
  if not rows:
    st.info("这段时间没有存档的图片。")
    return
  counts = {}
  for e in events:
    counts[e["day"]] = counts.get(e["day"], 0) + (e["images"] if e["ok"] else 0)
  scope = f"{start}_{end}_{who}"  # 换了筛选条件就从第一页看起
  if st.session_state.get("genlog_scope") != scope:
    st.session_state.update(genlog_scope=scope, genlog_limit=PAGE)
  limit = st.session_state["genlog_limit"]
  with st.container(key="genlog-gallery"):
    for day, items in groupby(rows[:limit], key=lambda r: r["day"]):
      items = list(items)
      st.html(f'<h3 class="stats-h3">{day_title(day, max(counts.get(day, 0), len(items)))}</h3>')
      with st.container(horizontal=True, gap="small", key=f"genlog-day-{day}"):
        for row in items:
          _card(row)
  if len(rows) > limit and st.button(f"再看 {min(PAGE, len(rows) - limit)} 张（共 {len(rows)} 张）", key="genlog_more"):
    st.session_state["genlog_limit"] = limit + PAGE
    st.rerun()


def _card(row):
  with st.container(gap="small", border=True):  # 宽度由 gen_log.css 的网格决定
    path = gallery.image_path(row)
    if path.exists():
      st.image(str(path), width="stretch")
    else:
      st.caption("预览图文件不见了")
    st.html(f'<div class="genlog-meta"><b>{html.escape(row["user"])}</b><span>{clock(row["ts"])}</span></div>'
            f'<p class="genlog-prompt">{html.escape(row["prompt"])}</p>')
    if st.button("查看详情", key=f"genlog_{row['image_id']}", width="stretch"):
      _detail(row)


@st.dialog("图片详情", width="large")
def _detail(row):
  path = gallery.image_path(row)
  if path.exists():
    with st.container(key="genlog-zoom"):
      st.image(str(path))
  st.caption(" · ".join(filter(None, [row["user"], clock(row["ts"], "%Y-%m-%d %H:%M"), row["model"], row["size"]])))
  st.text(row["prompt"])
  if st.button("获取原图", icon=":material/download:", key="genlog_original"):
    from modules.baozun_dam.app import get_dam_api
    from modules.baozun_expand.app import public
    try:
      with st.spinner("正在获取原图地址…"):
        url = get_dam_api().image_url(row["image_id"])
      if url:
        st.link_button("打开原图（约 20 分钟内有效）", url)
      else:
        st.error("平台没有返回原图地址，可能已被删除")
    except Exception as e:
      st.error(f"获取原图失败：{public(e) or '平台需要重新登录'}")

import os
import json
import base64
import datetime
import html
import statistics
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from modules import usage

try:
    import gspread
    from google.oauth2.service_account import Credentials
    GSPREAD_AVAILABLE = True
except ImportError:
    GSPREAD_AVAILABLE = False

STATS_FILE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stats_data.json")
SPREADSHEET_NAME = "提效中台数据统计"
SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
]

def _safe_int(val):
    try:
        return int(val)
    except (ValueError, TypeError):
        return 0

@st.cache_resource
def get_gspread_client():
    if not GSPREAD_AVAILABLE:
        return None, "缺失 gspread 或 google-auth 依赖库，请检查 requirements.txt"
    try:
        b64_val = None
        if "gcp_service_account_base64" in st.secrets:
            b64_val = str(st.secrets["gcp_service_account_base64"]).strip()
        elif "gcp_service_account" in st.secrets and isinstance(st.secrets["gcp_service_account"], dict) and "gcp_service_account_base64" in st.secrets["gcp_service_account"]:
            b64_val = str(st.secrets["gcp_service_account"]["gcp_service_account_base64"]).strip()
        elif "gcp_service_account" in st.secrets and isinstance(st.secrets["gcp_service_account"], str):
            b64_val = str(st.secrets["gcp_service_account"]).strip()

        if b64_val and len(b64_val) > 100 and not b64_val.startswith("{"):
            decoded_json = base64.b64decode(b64_val).decode("utf-8")
            sec_dict = json.loads(decoded_json)
            creds = Credentials.from_service_account_info(sec_dict, scopes=SCOPES)
            return gspread.authorize(creds), None

        if "gcp_service_account" in st.secrets:
            raw_sec = st.secrets["gcp_service_account"]
            if isinstance(raw_sec, str):
                sec_dict = json.loads(raw_sec)
            else:
                sec_dict = dict(raw_sec)

            if "private_key" in sec_dict and isinstance(sec_dict["private_key"], str):
                pk = sec_dict["private_key"]
                pk = pk.replace("\\n", "\n").strip('"').strip("'")
                if "-----BEGIN PRIVATE KEY-----" in pk and "-----END PRIVATE KEY-----" in pk:
                    lines = [line.strip() for line in pk.split("\n") if line.strip()]
                    pk = "\n".join(lines) + "\n"
                sec_dict["private_key"] = pk

            creds = Credentials.from_service_account_info(sec_dict, scopes=SCOPES)
            return gspread.authorize(creds), None

        return None, "未在 Streamlit Secrets 中找到凭据配置"
    except Exception as e:
        return None, f"Secrets 解析失败: {e}"

def _get_worksheet():
    client, err = get_gspread_client()
    if client:
        try:
            try:
                sh = client.open(SPREADSHEET_NAME)
            except gspread.exceptions.SpreadsheetNotFound:
                return None, f"未找到名为 {SPREADSHEET_NAME} 的 Google 表格，或未共享权限"
            ws = sh.sheet1
            return ws, None
        except Exception as e:
            return None, f"访问表格发生错误: {e}"
    return None, err

@st.cache_data(ttl=30)
def _load_all_records():
    ws, err = _get_worksheet()
    if ws:
        try:
            records = ws.get_all_records()
            stats_dict = {}
            for r in records:
                d = str(r.get("date", "")).strip()
                if d and d.lower() != "date":
                    stats_dict[d] = {
                        "compressed_images": _safe_int(r.get("compressed_images", 0)),
                        "saved_bytes": _safe_int(r.get("saved_bytes", 0)),
                        "excel_cleaned": _safe_int(r.get("excel_cleaned", 0)),
                        "last_updated": str(r.get("last_updated", ""))
                    }
            return stats_dict, None
        except Exception as e:
            return {}, f"读取 Sheet 数据解析失败: {e}"

    if os.path.exists(STATS_FILE_PATH):
        try:
            with open(STATS_FILE_PATH, "r", encoding="utf-8") as f:
                return json.load(f), f"（本地暂存模式: {err}）"
        except Exception:
            return {}, f"（本地暂存模式: {err}）"
    return {}, f"（未连通云端数据库: {err}）"

def _save_stats(data):
    today = get_today_key()
    today_data = data.get(today, {})
    ws, err = _get_worksheet()

    if ws:
        try:
            row_data = [
                today,
                int(today_data.get("compressed_images", 0)),
                int(today_data.get("saved_bytes", 0)),
                int(today_data.get("excel_cleaned", 0)),
                str(today_data.get("last_updated", ""))
            ]
            
            try:
                headers = ws.row_values(1)
                if not headers:
                    ws.append_row(["date", "compressed_images", "saved_bytes", "excel_cleaned", "last_updated"])
            except Exception:
                pass

            try:
                cell = ws.find(today, in_column=1)
            except Exception:
                cell = None

            if cell:
                range_label = f"A{cell.row}:E{cell.row}"
                ws.update(range_name=range_label, values=[row_data])
            else:
                ws.append_row(row_data)
            
            try:
                _load_all_records.clear()
            except Exception:
                pass
            return
        except Exception as e:
            print(f"Save to Sheet Error: {e}")

    try:
        with open(STATS_FILE_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Save local stats error: {e}")

def get_today_key():
    # 按北京时间分日（服务器是 UTC），与浣客生图的记录（modules/usage.py）一致
    return usage.today().isoformat()

def aggregate_stats_by_prefix(prefix=""):
    all_data, err = _load_all_records()
    compressed_images = 0
    saved_bytes = 0
    excel_cleaned = 0

    for d, row in all_data.items():
        if d.startswith(prefix):
            compressed_images += row.get("compressed_images", 0)
            saved_bytes += row.get("saved_bytes", 0)
            excel_cleaned += row.get("excel_cleaned", 0)

    return {
        "compressed_images": compressed_images,
        "saved_bytes": saved_bytes,
        "excel_cleaned": excel_cleaned
    }, err

def record_image_compression(count=1, saved_bytes=0):
    if count <= 0:
        return
    all_data, _ = _load_all_records()
    today = get_today_key()
    if today not in all_data:
        all_data[today] = {
            "compressed_images": 0,
            "saved_bytes": 0,
            "excel_cleaned": 0,
            "last_updated": ""
        }
    all_data[today]["compressed_images"] += count
    all_data[today]["saved_bytes"] += max(0, int(saved_bytes))
    all_data[today]["last_updated"] = datetime.datetime.now().strftime("%H:%M:%S")
    _save_stats(all_data)

def record_excel_cleaning(count=1):
    if count <= 0:
        return
    all_data, _ = _load_all_records()
    today = get_today_key()
    if today not in all_data:
        all_data[today] = {
            "compressed_images": 0,
            "saved_bytes": 0,
            "excel_cleaned": 0,
            "last_updated": ""
        }
    all_data[today]["excel_cleaned"] += count
    all_data[today]["last_updated"] = datetime.datetime.now().strftime("%H:%M:%S")
    _save_stats(all_data)

def calculate_hours_saved(excel_cleaned, compressed_images):
    hours = (excel_cleaned * 0.5) + (compressed_images * 0.05)
    return round(hours, 2)

def format_bytes_to_gb(saved_bytes):
    gb = saved_bytes / (1024 ** 3)
    if gb >= 0.01:
        return f"{gb:.2f} GB"
    else:
        mb = saved_bytes / (1024 ** 2)
        if mb >= 0.1:
            return f"{mb:.1f} MB ({gb:.3f} GB)"
        else:
            return f"{gb:.3f} GB"

# ---------------------------------------------------------------- 页面
RANGES = ["今天", "近 7 天", "近 30 天", "本月", "今年", "全部", "自定义"]
DAY = datetime.timedelta(days=1)
GEN_TOOLS = list(usage.TOOLS.values())  # 浣客生图各工具，顺序与导航菜单一致
GRAINS = ["按日", "按周", "按月"]
# 图表配色：五个工具各一色，避开红绿成对；亮度都在 0.11～0.30 之间，
# 白底和深色底（#0B0B0C）上对比度都不低于 3:1（ui-ux-pro-max 图表规则）。图表画在画布里，读不到 CSS 变量，只能写在这里
PALETTE = ["#2563EB", "#D97706", "#0D9488", "#9333EA", "#DB2777"]


def parse_day(value):
    try:
        return datetime.date.fromisoformat(str(value).strip()[:10])
    except ValueError:
        return None


def period(choice, today, first=None, custom=None):
    """所选时间范围 → (开始, 结束)，都是 date，含两端"""
    if choice == "今天":
        return today, today
    if choice == "近 7 天":
        return today - 6 * DAY, today
    if choice == "近 30 天":
        return today - 29 * DAY, today
    if choice == "本月":
        return today.replace(day=1), today
    if choice == "今年":
        return today.replace(month=1, day=1), today
    if choice == "全部":
        return min(first or today, today), today
    days = [d for d in (custom or ()) if d] or [today]  # 日期框只选了一端时，先按一天算
    return min(days), max(days)


def previous(start, end):
    """上一个同样长度的时间段，用来算环比"""
    n = (end - start).days + 1
    return start - n * DAY, start - DAY


def sheet_rows(sheet, start, end):
    """Google 表格里 [start, end] 内的行：{日期: 行}"""
    out = {}
    for key, row in sheet.items():
        d = parse_day(key)
        if d and start <= d <= end:
            out[d.isoformat()] = row
    return out


def sheet_totals(rows):
    return {k: sum(r.get(k, 0) for r in rows.values()) for k in ("compressed_images", "saved_bytes", "excel_cleaned")}


def summarize_tools(events):
    """浣客生图按工具汇总：任务、成功、失败、成功率、出图张数、平均耗时（只算成功的）"""
    rows = []
    for code, name in usage.TOOLS.items():
        evs = [e for e in events if e["tool"] == code]
        ok = [e for e in evs if e["ok"]]
        secs = [e["seconds"] for e in ok if e["seconds"] is not None]
        rows.append({"工具": name, "任务": len(evs), "成功": len(ok), "失败": len(evs) - len(ok),
                     "成功率": len(ok) / len(evs) if evs else None,
                     "出图张数": sum(e["images"] for e in ok),
                     "平均耗时（秒）": round(statistics.mean(secs)) if secs else None})
    return rows


def group_events(events, name_of, label):
    """按模型 / 使用者等汇总任务数和出图张数，出图多的在前"""
    groups = {}
    for e in events:
        g = groups.setdefault(name_of(e), {label: name_of(e), "任务": 0, "成功": 0, "出图张数": 0})
        g["任务"] += 1
        if e["ok"]:
            g["成功"] += 1
            g["出图张数"] += e["images"]
    return sorted(groups.values(), key=lambda g: (-g["出图张数"], -g["任务"], g[label]))


def daily_rows(events, sheet, start, end):
    """每天一行：浣客生图各工具出图张数、压缩图片、节省空间、转化表格"""
    rows, d = {}, start
    while d <= end:
        rows[d.isoformat()] = {"日期": d.isoformat(), **{n: 0 for n in GEN_TOOLS},
                               "压缩图片": 0, "节省字节": 0, "转化表格": 0}
        d += DAY
    for e in events:
        if e["ok"] and e["day"] in rows:
            rows[e["day"]][usage.TOOLS[e["tool"]]] += e["images"]
    for key, r in sheet_rows(sheet, start, end).items():
        rows[key]["压缩图片"] += r.get("compressed_images", 0)
        rows[key]["节省字节"] += r.get("saved_bytes", 0)
        rows[key]["转化表格"] += r.get("excel_cleaned", 0)
    return list(rows.values())


def default_grain(days):
    """柱子太多看不清：一个月内按日，半年内按周，再长按月"""
    return "按日" if days <= 31 else "按周" if days <= 183 else "按月"


def bucket_key(day: str, grain: str) -> str:
    """日期 YYYY-MM-DD → 所在的日 / 周（周一的日期）/ 月"""
    if grain == "按月":
        return day[:7]
    if grain == "按周":
        d = datetime.date.fromisoformat(day)
        return (d - datetime.timedelta(days=d.weekday())).isoformat()
    return day


def bucketed(df, grain):
    df = df.assign(日期=df["日期"].map(lambda d: bucket_key(d, grain)))
    return df.groupby("日期", as_index=False, sort=True).sum(numeric_only=True)


def num(n) -> str:
    return f"{int(n):,}"


def delta_html(now, before, show) -> str:
    """环比小标签：箭头 + 带正负号的数字 + 文字，不只靠颜色（ui-ux-pro-max：颜色不能是唯一提示）"""
    if not show:
        return ""
    d = now - before
    if d > 0:
        return f'<span class="stats-delta up">▲ +{num(d)}<em>较上期</em></span>'
    if d < 0:
        return f'<span class="stats-delta down">▼ −{num(-d)}<em>较上期</em></span>'
    return '<span class="stats-delta flat">持平<em>较上期</em></span>'


def kpi_html(label, value, unit, sub="", delta="") -> str:
    return (f'<div class="stats-kpi"><div class="stats-kpi-label">{html.escape(label)}</div>'
            f'<div class="stats-kpi-value">{html.escape(value)}<span>{html.escape(unit)}</span></div>'
            f'<div class="stats-kpi-foot">{delta}<span class="stats-kpi-sub">{html.escape(sub)}</span></div></div>')


def insight(label, images, prev_images, tools, tasks, ok, totals, compare) -> str:
    """一句话结论，放在指标上方（ui-ux-pro-max：给出关键结论的文字摘要）"""
    parts = []
    if tasks:
        top = max(tools, key=lambda r: r["出图张数"])
        share = f"，{top['工具']}最多（{num(top['出图张数'])} 张，占 {top['出图张数'] / images:.0%}）" if images else ""
        diff = images - prev_images
        trend = f"，比上期{'多' if diff > 0 else '少'} {num(abs(diff))} 张" if compare and diff else ""
        parts.append(f"{label}浣客生图出图 {num(images)} 张{trend}{share}；任务成功率 {ok / tasks:.0%}。")
    else:
        parts.append(f"{label}没有浣客生图任务。")
    parts.append(f"表格转化 {num(totals['excel_cleaned'])} 个，图片压缩 {num(totals['compressed_images'])} 张。")
    return "".join(parts)


def _chart_theme(chart):
    # 右边留 30px：横轴最后一个日期以柱子为中心，不留会被画布切掉一半
    return (chart.properties(padding={"left": 5, "top": 5, "right": 30, "bottom": 5}).configure_axis(grid=True, gridOpacity=0.35, labelFontSize=12, titleFontSize=12, tickCount=5)
            .configure_legend(orient="top", title=None, labelFontSize=12, symbolType="square")
            .configure_view(strokeWidth=0))


def gen_chart(df, grain):
    """浣客生图出图：按工具堆叠的柱状图，悬停显示精确数值"""
    long = df.melt(id_vars="日期", var_name="工具", value_name="出图张数")
    x_title = {"按日": "日期", "按周": "周（周一）", "按月": "月份"}[grain]
    chart = alt.Chart(long).mark_bar(cornerRadiusTopLeft=2, cornerRadiusTopRight=2).encode(
        x=alt.X("日期:O", title=x_title, axis=alt.Axis(labelAngle=0, labelOverlap="greedy")),
        y=alt.Y("sum(出图张数):Q", title="出图（张）", axis=alt.Axis(format="d", tickMinStep=1)),
        color=alt.Color("工具:N", scale=alt.Scale(domain=GEN_TOOLS, range=PALETTE), sort=GEN_TOOLS, legend=None),
        order=alt.Order("工具序:Q"),
        tooltip=[alt.Tooltip("日期:O", title=x_title), alt.Tooltip("工具:N"), alt.Tooltip("出图张数:Q", title="出图（张）")],
    ).transform_calculate(工具序=f"indexof({GEN_TOOLS!r}, datum['工具'])").properties(height=280)
    return _chart_theme(chart)


def legend_html() -> str:
    """图例用网页元素画在图表上方：窄屏能换行，不会像画布里的图例那样被截掉"""
    return '<ul class="stats-legend" aria-label="图例">' + "".join(
        f'<li><i style="background:{c}"></i>{html.escape(n)}</li>' for n, c in zip(GEN_TOOLS, PALETTE)) + "</ul>"


def single_chart(df, field, unit, color, grain):
    x_title = {"按日": "日期", "按周": "周（周一）", "按月": "月份"}[grain]
    chart = alt.Chart(df).mark_bar(color=color, cornerRadiusTopLeft=2, cornerRadiusTopRight=2).encode(
        x=alt.X("日期:O", title=x_title, axis=alt.Axis(labelAngle=0, labelOverlap="greedy")),
        y=alt.Y(f"{field}:Q", title=f"{field}（{unit}）", axis=alt.Axis(format="d", tickMinStep=1)),
        tooltip=[alt.Tooltip("日期:O", title=x_title), alt.Tooltip(f"{field}:Q", title=f"{field}（{unit}）")],
    ).properties(height=200)
    return _chart_theme(chart)


def _empty(text, link=None, label=None):
    """空状态：说明 + 下一步入口（ui-ux-pro-max：不留空白图表）"""
    cta = f'<a class="stats-btn" href="{link}" target="_self">{html.escape(label)}</a>' if link else ""
    st.html(f'<div class="stats-empty"><p>{html.escape(text)}</p>{cta}</div>')


def _section(title, desc):
    st.html(f'<h2 class="stats-h2">{html.escape(title)}</h2><p class="stats-desc">{html.escape(desc)}</p>')


CSS_FILE = Path(__file__).resolve().parent.parent / "assets" / "stats.css"


def render_ui():
    st.html(CSS_FILE)
    with st.container(key="stats-hero"):
        st.html('<div class="stats-eyebrow">Analytics</div>')
        st.title("数据统计", anchor=False)
        st.html('<p class="stats-lead">浣客生图、图片压缩、表格转化的使用情况，按北京时间统计。</p>')

    sheet, err = _load_all_records()
    today = usage.today()
    firsts = [d for d in (parse_day(k) for k in sheet) if d] + [d for d in [parse_day(usage.first_day() or "")] if d]
    first = min(firsts) if firsts else None

    # ---- 筛选：时间范围、自定义日期、图表粒度
    # 横排、放不下自动换行：两个筛选挨在一起，日期框只在选「自定义」时占位置
    with st.container(key="stats-filter", horizontal=True, vertical_alignment="bottom", gap="medium"):
        choice = st.segmented_control("时间范围", RANGES, default="近 30 天", key="stats_range") or "近 30 天"
        custom = None
        if choice == "自定义":
            custom = st.date_input("起止日期", value=(today - 29 * DAY, today), max_value=today, key="stats_dates", width=280)
            custom = custom if isinstance(custom, (tuple, list)) else (custom,)
        start, end = period(choice, today, first, custom)
        days = (end - start).days + 1
        grain = st.selectbox("图表粒度", GRAINS, index=GRAINS.index(default_grain(days)), key=f"stats_grain_{choice}", width=160)
    prev_start, prev_end = previous(start, end)
    compare = choice != "全部"
    st.caption(f"{start} 至 {end} · 共 {days} 天" + (f" · 对比上期 {prev_start} 至 {prev_end}" if compare else ""))

    events = usage.load(start.isoformat(), end.isoformat())
    prev_events = usage.load(prev_start.isoformat(), prev_end.isoformat()) if compare else []
    ok_events = [e for e in events if e["ok"]]
    images = sum(e["images"] for e in ok_events)
    prev_images = sum(e["images"] for e in prev_events if e["ok"])
    totals = sheet_totals(sheet_rows(sheet, start, end))
    prev_totals = sheet_totals(sheet_rows(sheet, prev_start, prev_end))
    tools = summarize_tools(events)
    label = {"今天": "今天", "全部": "至今", "自定义": "这段时间"}.get(choice, choice)

    # ---- 结论 + 指标卡
    st.html(f'<p class="stats-insight">{html.escape(insight(label, images, prev_images, tools, len(events), len(ok_events), totals, compare))}</p>')
    rate = f"成功率 {len(ok_events) / len(events):.0%}" if events else "暂无任务"
    hours = calculate_hours_saved(totals["excel_cleaned"], totals["compressed_images"])
    st.html('<div class="stats-kpis">' + "".join([
        kpi_html("浣客生图出图", num(images), "张", f"成功 {num(len(ok_events))} 次", delta_html(images, prev_images, compare)),
        kpi_html("生图任务", num(len(events)), "次", rate, delta_html(len(events), len(prev_events), compare)),
        kpi_html("图片压缩", num(totals["compressed_images"]), "张",
                 f"节省 {format_bytes_to_gb(totals['saved_bytes'])}" if totals["saved_bytes"] else "",
                 delta_html(totals["compressed_images"], prev_totals["compressed_images"], compare)),
        kpi_html("表格转化", num(totals["excel_cleaned"]), "个", "",
                 delta_html(totals["excel_cleaned"], prev_totals["excel_cleaned"], compare)),
        kpi_html("节约工时", f"{hours:.1f}", "小时", "估算：表格 0.5 小时 / 个，压缩 0.05 小时 / 张，不含生图"),
    ]) + "</div>")

    daily = pd.DataFrame(daily_rows(events, sheet, start, end))

    # ---- 浣客生图
    with st.container(key="stats-gen"):
        _section("浣客生图", "素材生成、智能扩图、一键抠图、图层拆分（按图层数）、高清放大，只统计在本站发起的任务。")
        if not events:
            _empty("这段时间没有浣客生图任务。可以换个时间范围，或者去出一张图。", "/dam", "去素材生成")
        else:
            st.html(legend_html())
            st.altair_chart(gen_chart(bucketed(daily[["日期", *GEN_TOOLS]], grain), grain), width="stretch")
            top_images = max([r["出图张数"] for r in tools] + [1])
            table = pd.DataFrame(tools)
            table["成功率"] = table["成功率"].map(lambda r: None if pd.isna(r) else round(r * 100))
            table["平均耗时（秒）"] = table["平均耗时（秒）"].map(lambda s: "—" if pd.isna(s) else f"{int(s):,}")
            st.dataframe(table, hide_index=True, width="stretch", column_config={
                "任务": st.column_config.NumberColumn("任务（次）", format="%d"),
                "成功": st.column_config.NumberColumn("成功（次）", format="%d"),
                "失败": st.column_config.NumberColumn("失败（次）", format="%d"),
                "成功率": st.column_config.ProgressColumn("成功率", format="%d%%", min_value=0, max_value=100),
                "出图张数": st.column_config.ProgressColumn("出图（张）", format="%d", min_value=0, max_value=top_images),
                "平均耗时（秒）": st.column_config.TextColumn("平均耗时（秒）", help="只算成功的任务，从提交到出图；没有任务时为「—」"),
            })
            left, right = st.columns(2)
            for col, title, rows in (
                    (left, "按模型 / 线路", group_events(events, lambda e: " · ".join(filter(None, [usage.TOOLS[e["tool"]], e["model"]])), "模型")),
                    (right, "按使用者", group_events(events, lambda e: e["user"] or usage.GUEST, "使用者"))):
                with col:
                    st.html(f'<h3 class="stats-h3">{title}</h3>')
                    top = max([r["出图张数"] for r in rows] + [1])
                    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch", height=min(35 * (len(rows) + 1) + 3, 400),
                                 column_config={"出图张数": st.column_config.ProgressColumn("出图（张）", format="%d", min_value=0, max_value=top),
                                                "任务": st.column_config.NumberColumn("任务（次）", format="%d"),
                                                "成功": st.column_config.NumberColumn("成功（次）", format="%d")})
        st.caption(f"「{usage.HISTORY}」是上线统计前从服务器日志补录的：只有成功的任务和访客失败，张数缺失的按 1 张计。")

    # ---- 图片压缩与表格转化
    with st.container(key="stats-files"):
        _section("图片压缩与表格转化", "数据存在 Google 表格「提效中台数据统计」，约 30 秒刷新一次。")
        if err:
            c_msg, c_btn = st.columns([4, 1], vertical_alignment="center")
            c_msg.warning(f"云端数据库未连接：{err}")
            if c_btn.button("重试", icon=":material/refresh:", key="stats_retry", width="stretch"):
                _load_all_records.clear()
                get_gspread_client.clear()
                st.rerun()
        if totals["compressed_images"] or totals["excel_cleaned"]:
            files = bucketed(daily[["日期", "压缩图片", "转化表格"]], grain)
            left, right = st.columns(2)
            for col, field, unit, color in ((left, "压缩图片", "张", PALETTE[0]), (right, "转化表格", "个", PALETTE[1])):
                with col:
                    st.html(f'<h3 class="stats-h3">{field}</h3>')
                    if files[field].sum():
                        st.altair_chart(single_chart(files, field, unit, color, grain), width="stretch")
                    else:
                        st.html(f'<div class="stats-empty small"><p>这段时间没有{field}的记录。</p></div>')
        elif not err:
            _empty("这段时间没有图片压缩、表格转化的记录。", "/compress", "去压缩图片")

    # ---- 每日明细（只列有数据的日子），可导出
    active = daily[daily.drop(columns="日期").sum(axis=1) > 0].sort_values("日期", ascending=False)
    with st.expander(f"每日明细 · {len(active)} 天有数据", icon=":material/table_rows:"):
        if active.empty:
            st.caption("这段时间没有数据。")
        else:
            active = active.assign(节省空间=active["节省字节"].map(format_bytes_to_gb)).drop(columns="节省字节")
            st.dataframe(active, hide_index=True, width="stretch")
            st.download_button("导出 CSV", active.to_csv(index=False).encode("utf-8-sig"), icon=":material/download:",
                               file_name=f"数据统计_{start}_{end}.csv", mime="text/csv", on_click="ignore", key="stats_csv")

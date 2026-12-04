import os
import json
import base64
import datetime
import statistics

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
MONTHLY_AFTER = 92  # 超过这么多天，图表按月汇总，免得柱子太细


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


def _bucketed(df, monthly):
    """按月汇总时把日期截到月份"""
    if not monthly:
        return df
    df = df.assign(日期=df["日期"].str[:7])
    return df.groupby("日期", as_index=False).sum(numeric_only=True)


def _delta(now, before, show):
    return (now - before) if show else None


def render_ui():
    st.title("数据统计", anchor=False)
    sheet, err = _load_all_records()
    today = usage.today()
    firsts = [d for d in (parse_day(k) for k in sheet) if d] + [d for d in [parse_day(usage.first_day() or "")] if d]
    first = min(firsts) if firsts else None

    c_range, c_custom = st.columns([3, 2], vertical_alignment="bottom")
    with c_range:
        choice = st.segmented_control("时间范围", RANGES, default="近 30 天", key="stats_range") or "近 30 天"
    custom = None
    if choice == "自定义":
        with c_custom:
            custom = st.date_input("日期", value=(today - 29 * DAY, today), max_value=today, key="stats_dates",
                                   label_visibility="collapsed")
            custom = custom if isinstance(custom, (tuple, list)) else (custom,)
    start, end = period(choice, today, first, custom)
    prev_start, prev_end = previous(start, end)
    compare = choice != "全部"
    days = (end - start).days + 1
    st.caption(f"{start} 至 {end} · 共 {days} 天 · 按北京时间统计" + ("；与上一个同样长度的时段比较" if compare else ""))

    events = usage.load(start.isoformat(), end.isoformat())
    prev_events = usage.load(prev_start.isoformat(), prev_end.isoformat()) if compare else []
    ok_events = [e for e in events if e["ok"]]
    images = sum(e["images"] for e in ok_events)
    prev_images = sum(e["images"] for e in prev_events if e["ok"])
    totals = sheet_totals(sheet_rows(sheet, start, end))
    prev_totals = sheet_totals(sheet_rows(sheet, prev_start, prev_end))

    # ---- 概览
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("浣客生图出图", f"{images} 张", delta=_delta(images, prev_images, compare), border=True,
              help="素材生成、智能扩图、一键抠图、图层拆分（按图层数）、高清放大成功出图的张数")
    rate = f"{len(ok_events) / len(events):.0%}" if events else "—"
    c2.metric("生图任务", f"{len(events)} 次", delta=_delta(len(events), len(prev_events), compare), border=True,
              help=f"成功 {len(ok_events)} 次，成功率 {rate}")
    c3.metric("压缩图片", f"{totals['compressed_images']} 张", border=True,
              delta=_delta(totals["compressed_images"], prev_totals["compressed_images"], compare),
              help=f"节省空间 {format_bytes_to_gb(totals['saved_bytes'])}")
    c4.metric("转化表格", f"{totals['excel_cleaned']} 个", border=True,
              delta=_delta(totals["excel_cleaned"], prev_totals["excel_cleaned"], compare))
    c5.metric("节约工时", f"{calculate_hours_saved(totals['excel_cleaned'], totals['compressed_images']):.1f} 小时",
              border=True, help="按每个表格 0.5 小时、每张压缩图 0.05 小时估算，不含生图")

    monthly = days > MONTHLY_AFTER
    daily = pd.DataFrame(daily_rows(events, sheet, start, end))

    # ---- 浣客生图
    st.subheader("浣客生图", anchor=False)
    if not events:
        st.info("这段时间没有浣客生图的记录。")
    else:
        chart = _bucketed(daily[["日期", *GEN_TOOLS]], monthly).melt(
            id_vars="日期", var_name="工具", value_name="出图张数")
        st.caption("每月出图张数" if monthly else "每日出图张数")
        st.bar_chart(chart, x="日期", y="出图张数", color="工具", stack=True, x_label="", y_label="张",
                     height=280)
        st.dataframe(pd.DataFrame(summarize_tools(events)), hide_index=True, width="stretch", column_config={
            "成功率": st.column_config.ProgressColumn("成功率", format="percent", min_value=0, max_value=1),
            "平均耗时（秒）": st.column_config.NumberColumn("平均耗时（秒）", help="只算成功的任务，从提交到出图"),
        })
        left, right = st.columns(2)
        with left:
            st.caption("按模型 / 线路")
            st.dataframe(pd.DataFrame(group_events(
                events, lambda e: " · ".join(filter(None, [usage.TOOLS[e["tool"]], e["model"]])), "模型")),
                hide_index=True, width="stretch")
        with right:
            st.caption("按使用者")
            st.dataframe(pd.DataFrame(group_events(events, lambda e: e["user"] or usage.GUEST, "使用者")),
                         hide_index=True, width="stretch")
    st.caption(f"浣客生图从本站自己的记录统计（不含直接在平台上做的任务）；「{usage.HISTORY}」是上线统计前从服务器日志补录的，"
               "只有成功的任务和访客失败，张数缺失的按 1 张计。")

    # ---- 图片压缩与表格转化
    st.subheader("图片压缩与表格转化", anchor=False)
    if err:
        st.warning(f"云端数据库未连接：{err}")
    if totals["compressed_images"] or totals["excel_cleaned"]:
        chart = _bucketed(daily[["日期", "压缩图片", "转化表格"]], monthly)
        st.bar_chart(chart, x="日期", y=["压缩图片", "转化表格"], stack=False, x_label="", y_label="数量", height=240)
    else:
        st.info("这段时间没有图片压缩、表格转化的记录。")

    # ---- 每日明细（只列有数据的日子）
    active = daily[daily.drop(columns="日期").sum(axis=1) > 0].sort_values("日期", ascending=False)
    with st.expander(f"每日明细（{len(active)} 天有数据）"):
        if active.empty:
            st.caption("没有数据")
        else:
            active = active.assign(节省空间=active["节省字节"].map(format_bytes_to_gb)).drop(columns="节省字节")
            st.dataframe(active, hide_index=True, width="stretch")

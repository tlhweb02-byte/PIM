import base64
import sys
from pathlib import Path

import streamlit as st
import pandas as pd
import numpy as np
import io
import re
from datetime import datetime, timedelta, timezone
import unicodedata
from openpyxl.styles import PatternFill

MODULE_VERSION = "261029.6"
CHINA_TIMEZONE = timezone(timedelta(hours=8))

# 二次识别按具体品类优先排列；只凭明确品类词判断，不以材质/功能猜品类。
SECONDARY_CATEGORIES = (
    ("连裤裙", ("连裤裙", "裙裤"), "bottom"),
    ("连衣裙", ("连衣裙", "吊带裙"), "bottom"),
    ("半身裙", ("半身裙", "短裙", "长裙", "网球裙", "百褶裙", "运动裙"), "bottom"),
    ("连体裤", ("连体裤", "背带裤"), "bottom"),
    ("紧身裤", ("紧身裤", "打底裤", "瑜伽裤"), "bottom"),
    ("短裤", ("短裤", "五分裤", "七分裤"), "bottom"),
    ("长裤", ("长裤", "卫裤", "休闲裤", "梭织裤", "针织裤", "牛仔裤", "工装裤", "九分裤"), "bottom"),
    ("马甲", ("马甲", "背心式外套", "坎肩"), "top"),
    ("运动衫", ("运动衫", "汗衫"), "top"),
    ("卫衣", ("卫衣", "连帽衫", "帽衫"), "top"),
    ("针织衫", ("针织衫", "毛衣", "羊毛衫"), "top"),
    ("冲锋衣", ("冲锋衣",), "top"),
    ("防晒衣", ("防晒衣",), "top"),
    ("夹克", ("夹克", "棉衣", "棉袄"), "top"),
    ("外套", ("外套", "大衣", "风衣"), "top"),
    ("开衫", ("开衫",), "top"),
    ("衬衫", ("衬衫",), "top"),
    ("T恤", ("t恤", "t-shirt", "tshirt", "t shirt", "t恤衫", "体恤", "体恤衫"), "top"),
    ("背心", ("背心",), "top"),
    ("套装", ("套装",), "still"),
    ("运动靴", ("运动靴", "靴子", "短靴", "长靴", "雪地靴"), "shoe"),
)


def identify_secondary_category(name):
    """从原名称复核品类，兼容全角字符、大小写及品类词中的空白。"""
    normalized = re.sub(r"\s+", "", unicodedata.normalize("NFKC", name)).casefold()
    for category, aliases, _ in SECONDARY_CATEGORIES:
        if any(re.sub(r"\s+", "", alias).casefold() in normalized for alias in aliases):
            return category
    return "服装"


def get_download_filename(converted_at=None):
    """以北京时间的转化日期命名，避免云端 UTC 日期相差一天。"""
    converted_at = converted_at or datetime.now(CHINA_TIMEZONE)
    converted_at = converted_at.astimezone(CHINA_TIMEZONE)
    return f"{converted_at.month}月{converted_at.day}日线框提取.xlsx"

try:
    from modules import mod_stats, trial, mod_07_excel_jordan
except ImportError:
    import mod_stats
    import mod_07_excel_jordan

ASSETS = Path(__file__).resolve().parent.parent / "assets"
# 页面顶部两个入口（2026-12-15 用户要求）：本文件的规则给 Nike 奥莱（原来唯一的一套），
# Nike Jordan（乔丹）是复制出来的独立规则 mod_07_excel_jordan.py。键 → (按钮文字, logo 文件)；选中项写进网址 ?brand=
BRANDS = {
    "outlet": ("Nike 奥莱", "nike.svg"),
    "jordan": ("Nike Jordan", "jordan.svg"),
}


def _rules(brand):
    """所选入口用的整理规则模块（都提供 MODULE_VERSION / process_excel / get_download_filename）"""
    return mod_07_excel_jordan if brand == "jordan" else sys.modules[__name__]


def _current_brand():
    brand = st.query_params.get("brand") or st.session_state.get("excel_brand") or "outlet"
    return brand if brand in BRANDS else "outlet"


def _select_brand(key):
    st.session_state.excel_brand = key
    st.query_params["brand"] = key


@st.cache_data(show_spinner=False)
def _brand_css():
    """按钮里的 logo：SVG 做遮罩、底色用文字色，深浅主题、选中与否都自动跟着变（assets/excel.css）"""
    rules = []
    for key, (_, logo) in BRANDS.items():
        data = base64.b64encode((ASSETS / "brands" / logo).read_bytes()).decode()
        rules.append(f'.st-key-excel-brand-{key} button {{ --logo: url("data:image/svg+xml;base64,{data}"); }}')
    return "<style>" + "\n".join(rules) + "</style>"

def get_component_example(name_str):
    """根据中文名称提取对应的组件示例"""
    # 处理NaN值 - 使用更安全的方法
    if name_str is None:
        return "类型=静物, 模式=跑图"
    
    # 转换为字符串并检查
    try:
        name_str = str(name_str).strip()
    except:
        return "类型=静物, 模式=跑图"
    
    if name_str.lower() == 'nan' or name_str == '' or name_str == 'None':
        return "类型=静物, 模式=跑图"
    
    # 鞋子类关键词
    shoe_keywords = ["训练鞋", "运动鞋", "运动靴", "跑步鞋", "篮球鞋", "足球鞋", "网球鞋", "羽毛球鞋", "帆布鞋", "休闲鞋", "板鞋", "老爹鞋", "气垫鞋", "凉鞋", "童鞋", "鞋"]
    
    # 检查是否是鞋子类
    is_shoe = any(keyword in name_str for keyword in shoe_keywords) or any(
        category in name_str for category, _, group in SECONDARY_CATEGORIES if group == "shoe")
    
    if is_shoe:
        # 鞋子类细分
        if "男子" in name_str or "男" in name_str:
            return "类型=鞋子静物A（男子）, 模式=跑图"
        elif "女子" in name_str or "女" in name_str:
            return "类型=鞋子静物A（女子）, 模式=跑图"
        elif "大童" in name_str or "男女童" in name_str or "男童" in name_str or "女童" in name_str:
            return "类型=鞋子静物A（大童）, 模式=跑图"
        elif "幼童" in name_str:
            return "类型=鞋子静物A（幼童）, 模式=跑图"
        elif "婴童" in name_str or "宝宝" in name_str:
            return "类型=鞋子静物A（婴童）, 模式=跑图"
        else:
            return "类型=鞋子静物A（男子）, 模式=跑图"  # 默认男子
    
    # 上装类关键词
    top_keywords = ["卫衣", "运动衫", "马甲", "夹克", "羽绒", "棉服", "T恤", "短袖", "衬衫", "上衣", "内衣", "连帽衫", "球衣", "篮球衣", "连体衣"]
    
    # 检查是否是上装类
    is_top = any(keyword in name_str for keyword in top_keywords) or any(
        category in name_str for category, _, group in SECONDARY_CATEGORIES if group == "top")
    
    if is_top:
        return "类型=上装模特, 模式=跑图"
    
    # 下装类关键词
    bottom_keywords = ["长裤", "短裤", "紧身裤", "运动裤", "半身裙", "连裤裙", "裙子"]
    
    # 检查是否是下装类
    is_bottom = any(keyword in name_str for keyword in bottom_keywords) or any(
        category in name_str for category, _, group in SECONDARY_CATEGORIES if group == "bottom")
    
    if is_bottom:
        return "类型=下装模特, 模式=跑图"
    
    # 默认返回静物
    return "类型=静物, 模式=跑图"

def simplify_title(row):
    name_str = str(row.get('名称', '')).strip() if pd.notna(row.get('名称')) else ""
    feat_str = str(row.get('卖点', '')).strip() if pd.notna(row.get('卖点')) and str(row.get('卖点')).strip().lower() != 'nan' else ""

    if not name_str or name_str.lower() == 'nan':
        return ""

    if "耐高系列男女童大童速干双面穿篮球球衣" in name_str:
        return "大童速干篮球衣"

    # 1. 提取性别/年龄前缀 (prefix)
    prefix = ""
    if "大童" in name_str:
        prefix = "大童"
    elif "幼童" in name_str:
        prefix = "幼童"
    elif "婴童" in name_str or "宝宝" in name_str:
        prefix = "婴童"
    elif "男女童" in name_str or "男童" in name_str or "女童" in name_str or "儿童" in name_str:
        prefix = "大童"
    elif "男女" in name_str or "情侣" in name_str:
        prefix = "男女"
    elif "女子" in name_str or "女" in name_str:
        prefix = "女子"
    elif "男子" in name_str or "男" in name_str:
        prefix = "男子"
    else:
        prefix = "男子"

    # 2. 提取品类后缀 (suffix)
    suffix = ""
    if "篮球球衣" in name_str or "篮球衣" in name_str:
        suffix = "篮球衣"
    elif "球衣" in name_str:
        suffix = "球衣"
    elif "连体衣" in name_str:
        suffix = "连体衣"
    elif "连裤裙" in name_str:
        suffix = "连裤裙"
    elif "半身裙" in name_str:
        suffix = "半身裙"
    elif "凉鞋" in name_str:
        suffix = "凉鞋"
    elif "紧身裤" in name_str:
        suffix = "紧身裤"
    elif "短裤" in name_str:
        suffix = "短裤"
    elif "长裤" in name_str or "运动裤" in name_str:
        suffix = "长裤"
    elif "卫衣" in name_str or "连帽衫" in name_str:
        suffix = "卫衣"
    elif "运动衫" in name_str:
        suffix = "运动衫"
    elif "马甲" in name_str:
        suffix = "马甲"
    elif "夹克" in name_str or "羽绒" in name_str or "棉服" in name_str:
        suffix = "夹克"
    elif "衬衫" in name_str:
        suffix = "衬衫"
    elif "POLO" in name_str.upper() or "翻领" in name_str:
        suffix = "T恤"
    elif "T恤" in name_str or "短袖" in name_str or "半袖" in name_str:
        suffix = "T恤"
    elif "上衣" in name_str:
        suffix = "上衣"
    elif "内衣" in name_str:
        suffix = "内衣"
    # 具体鞋类类型（从具体到通用排序，优先匹配更具体的类型）
    elif "训练鞋" in name_str:
        suffix = "训练鞋"
    elif "运动靴" in name_str:
        suffix = "运动靴"
    elif "跑步鞋" in name_str or "跑鞋" in name_str.replace("跑鞋风", "") or "竞速" in name_str:
        suffix = "跑步鞋"
    elif "篮球鞋" in name_str:
        suffix = "篮球鞋"
    elif "足球鞋" in name_str:
        suffix = "足球鞋"
    elif "网球鞋" in name_str:
        suffix = "网球鞋"
    elif "羽毛球鞋" in name_str:
        suffix = "羽毛球鞋"
    elif "帆布鞋" in name_str:
        suffix = "帆布鞋"
    elif "休闲鞋" in name_str:
        suffix = "休闲鞋"
    elif "童鞋" in name_str:
        suffix = "童鞋"
    elif "老爹鞋" in name_str:
        suffix = "老爹鞋"
    elif "气垫鞋" in name_str:
        suffix = "气垫鞋"
    elif "板鞋" in name_str:
        suffix = "板鞋"
    elif "运动鞋" in name_str or "鞋" in name_str:
        suffix = "运动鞋"
    else:
        suffix = "服装"

    # 只复核首轮未识别的名称，已明确识别的品类保持原有规则。
    if suffix == "服装":
        suffix = identify_secondary_category(name_str)

    # 扩展修饰词库（包含材质、款式、功能等词汇）
    keywords = [
        "摇粒绒", "灯芯绒", "工装", "长袖", "短袖", "羽绒", "加绒", "拒水", "防风",
        "复古", "修身", "宽松", "速干", "纯棉", "休闲", "柔软", "舒适", "轻便", 
        "百搭", "干爽", "轻盈", "弹性", "耐穿", "随性", "短款", "梭织", "轻松", 
        "导湿", "中腰", "高腰", "顺滑", "贴合", "双面", "印花", "空军", "透气", 
        "机能", "赛博", "缓震", "防水", "稳程", "实战", "包头", "防晒", "时尚",
        "经典", "日常", "运动", "简约", "保暖"
    ]

    # 判断是否与卖点词重合的核心判断函数
    def is_overlapping_with_feat(kw, feat):
        if not feat or feat.lower() == 'nan':
            return False
        return (kw in feat) or (feat in kw)

    # 功能性卖点 > 跑步场景 > 材质/款式等修饰词 > 通用备用词。
    # 每一层都严格排除与卖点列重合的修饰词。
    functional_keywords = [
        "透气", "气柱", "缓震", "气垫", "保暖", "速干", "防水", "拒水", "防泼水",
        "防风", "防晒", "抗扭", "支撑", "抓地", "回弹", "导湿", "干爽", "轻便",
        "轻盈", "耐穿", "弹性",
    ]
    functional_matches = [kw for kw in functional_keywords
                          if kw in name_str and kw not in prefix and kw not in suffix]
    mid = next((kw for kw in functional_matches if not is_overlapping_with_feat(kw, feat_str)),
               "")
    if not mid and suffix == "跑步鞋":
        mid = next((terrain for terrain in ["公路", "越野"]
                    if terrain in name_str and not is_overlapping_with_feat(terrain, feat_str)), "")
    if not mid:
        # 材质、工艺与版型保留具体描述，同时避开卖点列。
        detail_keywords = [
            "摇粒绒", "灯芯绒", "羊羔绒", "毛圈", "薄绒", "加绒", "羽绒", "针织",
            "纯棉", "梭织", "翻毛皮", "皮面", "刺绣", "直筒", "撞色", "低帮",
            "高帮", "中帮", "厚底", "薄底", "法式",
        ]
        detail_matches = [kw for kw in detail_keywords
                          if kw in name_str and kw not in suffix
                          and len(prefix + kw + suffix) <= 7]
        mid = next((kw for kw in detail_matches if not is_overlapping_with_feat(kw, feat_str)),
                   "")

    # 3. 优先从原名称中寻找修饰词，并跳过与卖点重合的词
    if not mid:
        for kw in keywords:
            if kw in name_str and kw not in prefix and kw not in suffix:
                if not is_overlapping_with_feat(kw, feat_str):
                    mid = kw
                    break

    # 4. 校正卖点重合机制（保底校验）
    # 若 mid 为空或与卖点发生重合，自动选用不重合的备用词
    if not mid or is_overlapping_with_feat(mid, feat_str):
        mid = ""
        backup_candidates = ["经典", "日常", "时尚", "运动", "休闲", "简约", "百搭", "舒适"]
        for candidate in backup_candidates:
            if not is_overlapping_with_feat(candidate, feat_str) and candidate not in prefix and candidate not in suffix:
                mid = candidate
                break

    res = prefix + mid + suffix

    # 5. 补齐字数限制（6~7字），补全词同样校验不与卖点重合
    if len(res) < 6:
        for kw in keywords:
            if kw not in res and not is_overlapping_with_feat(kw, feat_str):
                candidate = prefix + mid + kw + suffix
                if len(candidate) >= 6:
                    res = candidate
                    break

    if len(res) < 6:
        for fill in ["时尚", "运动", "经典", "休闲", "百搭", "日常", "简约"]:
            if fill not in res and not is_overlapping_with_feat(fill, feat_str):
                candidate = prefix + fill + mid + suffix
                if len(candidate) >= 6:
                    res = candidate
                    break

    if len(res) > 7:
        res = res[:7]

    return res

def process_excel(uploaded_file):
    df_raw = pd.read_excel(uploaded_file, header=None)
    
    start_row, start_col = None, None
    for r in range(len(df_raw)):
        for c in range(len(df_raw.columns)):
            val = str(df_raw.iloc[r, c]).replace('\n', '').replace('\r', '').strip()
            if '模块' in val:
                start_row, start_col = r, c
                break
        if start_row is not None:
            break
            
    if start_row is None:
        raise ValueError("未在表格中找到包含 '模块' 关键词的单元格！")

    end_col = None
    for c in range(start_col, len(df_raw.columns)):
        val = str(df_raw.iloc[start_row, c]).replace('\n', '').replace('\r', '').strip()
        if '商品卖点' in val or '卖点' in val:
            end_col = c
            break
            
    if end_col is None:
        end_col = len(df_raw.columns) - 1

    end_row = len(df_raw)
    for r in range(start_row + 1, len(df_raw)):
        row_str = ' '.join([str(x) for x in df_raw.iloc[r].values if pd.notna(x)])
        if '热门分类导航' in row_str:
            end_row = r
            break

    headers = [str(df_raw.iloc[start_row, c]).replace('\n', '').replace('\r', '').strip() for c in range(start_col, end_col + 1)]
    df = df_raw.iloc[start_row + 1:end_row, start_col:end_col + 1].copy()
    df.columns = headers

    valid_cols = [c for c in df.columns if '热门分类导航' not in str(c)]
    df = df[valid_cols]

    rename_map = {}
    for col in df.columns:
        if col in ['图片链接', '产品图']:
            rename_map[col] = '商品图'
        elif col in ['商品卖点']:
            rename_map[col] = '卖点'
    df = df.rename(columns=rename_map)

    if '名称' in df.columns:
        df['中文名称'] = df.apply(simplify_title, axis=1)
        # 添加组件示例列
        df['组件示例'] = df['中文名称'].apply(get_component_example)
        cols = list(df.columns)
        if '组件示例' in cols:
            cols.remove('组件示例')
        if '中文名称' in cols:
            cols.remove('中文名称')
            idx_name = cols.index('名称')
            cols.insert(idx_name + 1, '中文名称')
            cols.insert(idx_name + 2, '组件示例')
            df = df[cols]

    output_buffer = io.BytesIO()
    with pd.ExcelWriter(output_buffer, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='首页线框', index=False)
        workbook = writer.book
        if '中文名称' in df.columns:
            title_column = df.columns.get_loc('中文名称') + 1
            unresolved_fill = PatternFill(fill_type='solid', fgColor='FFFFC7CE')
            worksheet = writer.sheets['首页线框']
            for row_number, title in enumerate(df['中文名称'], start=2):
                if isinstance(title, str) and title.endswith('服装'):
                    worksheet.cell(row=row_number, column=title_column).fill = unresolved_fill
        workbook.create_sheet('最终视觉稿')
        writer.sheets['首页线框'].views.sheetView[0].tabSelected = True
        if '最终视觉稿' in writer.sheets:
            writer.sheets['最终视觉稿'].views.sheetView[0].tabSelected = False

    output_buffer.seek(0)
    return df, output_buffer

def render_ui():
    brand = _current_brand()
    rules = _rules(brand)
    st.html(ASSETS / "excel.css")
    st.html(_brand_css())
    st.title("表格转化", anchor=False)
    # 版本号和插件入口宽窗口排一行、放不下自动换行，少占一行高度，让上传框靠上
    with st.container(horizontal=True, gap="small", key="excel-notes"):
        st.caption(f"v{rules.MODULE_VERSION}", width="content")
        # 2026-12-07：同样的整理规则做成了可自定义的 Figma 插件（/figma-table）
        st.caption("想在 Figma 里直接用、或自己定整理规则：[浣客·表格转稿 Figma 插件](/figma-table)", width="content")
    banner = trial.Banner("excel")
    with st.container(key="excel-brands", horizontal=True, gap="small"):
        for key, (label, _) in BRANDS.items():
            st.button(label, key=f"excel-brand-{key}", width="stretch",
                      type="primary" if key == brand else "secondary",
                      on_click=_select_brand, args=(key,))
    if hasattr(rules, "render_tools"):  # 乔丹：共享盘场景图的本机小工具
        rules.render_tools()

    # 两个入口各用一个上传框：切换入口时不会拿上一个入口的文件按另一套规则转换
    uploaded_file = st.file_uploader(
        f"{BRANDS[brand][0]} 运营 Excel", type=["xlsx", "xls"], label_visibility="collapsed",
        key=f"excel-upload-{brand}",
    )
    if uploaded_file is None:
        return

    # 访客：上传即转换，按文件占用一次体验；同一个文件之后的页面重跑不重复计次
    state = st.session_state
    trial_id = None
    if trial.is_guest() and state.get("trial_excel") != uploaded_file.file_id:
        error = trial.check_files([(uploaded_file.name, uploaded_file.getvalue())])
        if error:
            st.error(error)
            return
        trial_id = trial.claim("excel")
        banner.refresh()
        if not trial_id:
            return
        state["trial_excel"] = uploaded_file.file_id

    try:
        with st.spinner("转换中..."):
            df_result, output_buffer = rules.process_excel(uploaded_file)
        try:
            mod_stats.record_excel_cleaning(1)
        except Exception as e:
            print(f"Record excel cleaning error: {e}")
    except Exception as e:
        if trial_id:
            trial.refund(trial_id)
            state.pop("trial_excel", None)
            banner.refresh()
        st.error(f"转换失败：{e}")
        return

    # 乔丹：Z 列场景图在共享盘上时，先在这里补传，下载的表格里换成 rako.im 的图片网址
    if hasattr(rules, "render_scene_upload"):
        df_result, output_buffer = rules.render_scene_upload(df_result, output_buffer)

    st.download_button(
        label="下载标准清单",
        data=output_buffer,
        file_name=rules.get_download_filename(),
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        type="primary",
        on_click="ignore",
    )
    st.dataframe(df_result.head(10), width="stretch")

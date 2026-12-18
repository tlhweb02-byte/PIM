"""表格转化 · Nike 乔丹：整理规则（2026-12-15 从 Nike 奥莱的 mod_07_excel.py 复制，2026-12-16 按乔丹店表格改写）。

乔丹店的运营表与奥莱完全不同：没有「模块」列，表头行里有 SKU、CN、CN Reason-To-Buy、科技卖点标签、到手价、产品图link 等，
三级分组（羽绒/棉服、夹克外套…）是合并单元格。只读第一个工作表（男子页），二级分组换成别的（女子/儿童）就停。

输出列名与 Figma 跑图模板的图层名一致（#产品图link、#CN、#到手价、#科技卖点标签），浣客·表格转稿插件按列名直接填：
- CN：原中文名称按奥莱同一套规则简化成 6～8 个字（乔丹加了冲锋衣、三合一、运动项目等），修饰词避开科技卖点；
- 科技卖点标签：把原文归到 Figma 组件集「科技卖点标签」的 11 个变体之一；
- 素材图：按商品名称对应 Figma 组件集「素材图」（属性「商品类型」）的变体，大卡有场景图时用「场景图」（2026-12-16 用户要求）；
- 组件示例：卡片里要切的变体，「商品类型=模特_上装图」，大卡再加「, Property 1=全长拉链」；
- 卡片：local 列打 ✅ 的是大卡（商品卡_大，带科技卖点标签），其余商品卡_服饰；
  大卡的图用 Z 列「link」的场景图（2026-12-16 用户要求），没填场景图时退回产品图并标红；
  Z 列是公司共享盘 / 本机路径时，转换后在页面上补传这几张图（render_scene_upload），存到 rako.im 7 天，
  「产品图link」换成图片网址（modules/scene_store.py），Figma 插件就能取图；
- 顺序：每个分组按设计稿位置排 1～6，大卡固定第 3 个（左列上下是 1、2，大卡 3，底下一排 4、5、6），
  其余按表格原来的序号依次填。
简化不了、卖点认不出的格子标浅红，提醒人工核对。下载文件名是「M月D日乔丹线框提取.xlsx」。
"""
import pandas as pd
import numpy as np
import io
import re
from datetime import datetime, timedelta, timezone
import ntpath
import unicodedata
import zipfile
from pathlib import Path
from urllib.parse import quote, unquote
from openpyxl.styles import PatternFill

MODULE_VERSION = "261218.1"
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
    return f"{converted_at.month}月{converted_at.day}日乔丹线框提取.xlsx"

# Figma 组件集「科技卖点标签」（属性 Property 1）的变体 → 表格原文里的关键词；从上往下先匹配先用
TECH_TAG_PROPERTY = "Property 1"
TECH_TAGS = (
    ("可拆拉链", ("可拆",)),
    ("双向拉链", ("双向拉链",)),
    ("全长拉链", ("全长拉链", "全拉链")),
    ("松紧抽绳", ("抽绳",)),
    ("导湿速干", ("速干", "导湿", "dri-fit")),
    ("摇粒绒面", ("摇粒绒",)),
    ("加绒针织", ("加绒", "抓绒")),
    ("弹性腰部", ("弹性腰", "松紧腰")),
    ("宽松版型", ("宽松", "oversize", "落肩")),
    ("经典版型", ("经典版型",)),
    ("保暖性能", ("保暖", "锁热", "therma-fit")),
)


def _clean(value):
    """单元格转文字；空值、#N/A 这类公式错误都当空"""
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return ""
    text = str(value).strip()
    return "" if text.lower() in ("nan", "none") or text.startswith("#") else text


def identify_tech_tag(tag_text, name=""):
    """科技卖点标签：先按表格「科技卖点标签」原文认，认不出再看商品名称（THERMA-FIT、DRI-FIT 等）"""
    for text in (tag_text, name):
        normalized = unicodedata.normalize("NFKC", _clean(text)).casefold()
        if not normalized:
            continue
        for tag, keywords in TECH_TAGS:
            if any(k in normalized for k in keywords):
                return tag
    return ""


# Figma 组件集「素材图」（属性「商品类型」）。细节图、静物_鞋类_E图 从名称判断不出来，留给人工选
MATERIAL_PROPERTY = "商品类型"
SCENE_MATERIAL = "场景图"
SHOE_MATERIAL = {"男子": "静物_男鞋_A图", "女子": "静物_女鞋_A图", "大童": "静物_大童鞋_A图",
                 "幼童": "静物_幼童鞋_A图", "婴童": "静物_婴童鞋_A图"}
SHOE_WORDS = ("鞋", "靴")
ACCESSORY_WORDS = ("帽", "包", "袜", "手套", "围巾", "头带", "发带", "护腕", "腕带", "臂套", "护膝",
                   "水壶", "毛巾", "钥匙扣", "挂件")
FULL_BODY_WORDS = ("套装", "连体", "连衣裙")
BOTTOM_WORDS = ("裤", "裙")
# 先认衣服再认配件：「连帽衫」有帽字、「面包服」有包字，不能当配件
TOP_WORDS = ("衣", "衫", "夹克", "马甲", "外套", "背心", "T恤", "POLO", "服", "坎肩")


def get_material_type(name, title="", scene=False):
    """素材图变体：大卡有场景图 → 场景图；否则按名称：鞋 → 全身 → 下装 → 上装 → 配件，都不像按上装"""
    if scene:
        return SCENE_MATERIAL
    text = unicodedata.normalize("NFKC", _clean(name))
    if not text:
        return ""
    if any(w in text for w in SHOE_WORDS):
        crowd = next((c for c in SHOE_MATERIAL if (title or "").startswith(c)), "男子")
        return SHOE_MATERIAL[crowd]
    if any(w in text for w in FULL_BODY_WORDS):
        return "模特_全身图"
    if any(w in text for w in BOTTOM_WORDS):
        return "模特_下装图"
    if any(w in text.upper() for w in TOP_WORDS):
        return "模特_上装图"
    if any(w in text for w in ACCESSORY_WORDS):
        return "静物_配件"
    return "模特_上装图"


def get_component_example(material, tag="", big=False):
    """组件示例：卡片里要切的变体，「商品类型=模特_上装图」；大卡带科技卖点标签，再加「, Property 1=全长拉链」"""
    parts = [f"{MATERIAL_PROPERTY}={material}"] if material else []
    if big and tag:
        parts.append(f"{TECH_TAG_PROPERTY}={tag}")
    return ", ".join(parts)


# 乔丹：「男子三合一冲锋衣」要 8 个字，上限放宽到 8（奥莱是 7）
MAX_TITLE_LEN = 8
LEAD_KEYWORDS = ("三合一", "两件套", "足球", "篮球", "高尔夫", "网球", "训练")


def simplify_title(row):
    name_str = str(row.get('名称', '')).strip() if pd.notna(row.get('名称')) else ""
    feat_str = str(row.get('卖点', '')).strip() if pd.notna(row.get('卖点')) and str(row.get('卖点')).strip().lower() != 'nan' else ""

    if not name_str or name_str.lower() == 'nan':
        return ""

    if "耐高系列男女童大童速干双面穿篮球球衣" in name_str:
        return "大童速干篮球衣"
    # 乔丹：OVERSIZE 风按「宽松」算修饰词
    name_str = re.sub(r"\s*oversize\s*风?", "宽松", name_str, flags=re.I)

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
    elif "冲锋衣" in name_str:  # 乔丹：冲锋衣常带「羽绒内胆」「夹克」字样，要先于夹克识别
        suffix = "冲锋衣"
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
    # 乔丹：款式结构（三合一）、运动项目（足球夹克…）比功能词更能区分商品，排在最前
    lead_matches = [kw for kw in LEAD_KEYWORDS if kw in name_str and kw not in suffix]
    mid = next((kw for kw in lead_matches + functional_matches
                if not is_overlapping_with_feat(kw, feat_str)), "")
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
                          and len(prefix + kw + suffix) <= MAX_TITLE_LEN]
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

    if len(res) > MAX_TITLE_LEN:
        res = res[:MAX_TITLE_LEN]

    return res

HEADER_KEYS = ("SKU", "CN")
OUTPUT_COLUMNS = ["分组", "序号", "卡片", "SKU", "产品图link", "图片来源", "CN", "原中文名", "到手价",
                  "素材图", "科技卖点标签", "组件示例", "卖点原文"]
CHECK_COLUMNS = ("CN", "素材图", "科技卖点标签")  # 空着的格子标浅红，提醒人工核对
BIG_CARD, SMALL_CARD = "商品卡_大", "商品卡_服饰"
BIG_POSITION = 3  # 大卡在每组里的位置（设计稿：1、2 在左列，3 是大卡，4、5、6 在底下一排）
SCENE, PRODUCT, SCENE_MISSING = "Z列场景图", "产品图", "产品图（缺场景图）"
SCENE_LOCAL = "Z列场景图（共享盘，待上传）"  # 网站和 Figma 都读不到，要在页面上补传
SCENE_HOSTED = "Z列场景图（rako.im 暂存 7 天）"
RED_SOURCES = (SCENE_MISSING, SCENE_LOCAL)


def _link(text):
    """图片链接：去掉「复制文件地址」带的引号；带中文、空格的网址编码成 %XX，Figma 才能读（已编码的不重复编）；
    file:/// 路径还原成真实的中文路径。和小工具 tools/scene_uploader.py 的 encode_url / local_file 一致"""
    link = _clean(text).strip().strip('"\'“”').strip()
    if re.match(r"^https?://", link, re.I):
        return quote(link, safe="%/:?#[]@!$&'()*+,;=~|")
    if link.lower().startswith("file:"):
        path = unquote(re.sub(r"^file:/*", "", link, flags=re.I)).replace("/", "\\")
        return path if re.match(r"^[A-Za-z]:", path) else "\\\\" + path
    return link


def is_local_path(link):
    """共享盘（两个反斜杠开头）、本机盘符（C: 开头）、file:// 路径：只有你自己的电脑能打开"""
    link = (link or "").strip()
    return link.startswith(("\\\\", "//", "file:")) or bool(re.match(r"^[A-Za-z]:[\\/]", link))


def scene_file_name(link):
    return ntpath.basename(link.replace("file:///", "").replace("/", "\\"))


def _order_group(items):
    """一组商品按原序号排好，大卡挪到第 3 个，再重新编 1～N"""
    items = sorted(items, key=lambda it: (not isinstance(it["序号"], (int, float)), it["序号"]
                                          if isinstance(it["序号"], (int, float)) else 0))
    bigs = [it for it in items if it["卡片"] == BIG_CARD]
    if bigs:
        items.remove(bigs[0])
        items.insert(min(BIG_POSITION - 1, len(items)), bigs[0])
    for i, it in enumerate(items, start=1):
        it["序号"] = i
    return items
UNRESOLVED_FILL = "FFFFC7CE"


def _find_header(df_raw):
    """表头行：同一行里有「SKU」和「CN」两个格子；返回 (行号, {表头: 第一次出现的列号})"""
    for r in range(len(df_raw)):
        cols = {}
        for c in range(len(df_raw.columns)):
            text = _clean(df_raw.iloc[r, c]).replace("\n", "")
            if text and text not in cols:
                cols[text] = c
        if all(k in cols for k in HEADER_KEYS):
            return r, cols
    raise ValueError("没找到乔丹运营表的表头：同一行里要有「SKU」和「CN」两列。奥莱的表请切换到「Nike 奥莱」。")


def _col(cols, *names, prefix=None):
    for name in names:
        if name in cols:
            return cols[name]
    if prefix:
        return next((c for text, c in cols.items() if text.startswith(prefix)), None)
    return None


def _price(value):
    text = _clean(value)
    try:
        number = float(text)
    except ValueError:
        return text
    return int(number) if number.is_integer() else number


def process_excel(uploaded_file):
    df_raw = pd.read_excel(uploaded_file, header=None)  # 只读第一个工作表（男子页）
    header_row, cols = _find_header(df_raw)
    c_sku, c_cn = cols["SKU"], cols["CN"]
    c_img = _col(cols, "产品图link", "图片url")
    c_scene = _col(cols, "link")  # Z 列：大卡用的场景图（素材路径）
    c_reason = _col(cols, "CN Reason-To-Buy")
    c_tag = _col(cols, "科技卖点标签")
    c_price = _col(cols, "到手价")
    c_local = _col(cols, "local")
    c_no = _col(cols, "序号")
    c_level2 = _col(cols, prefix="二级")
    c_level3 = _col(cols, prefix="三级")
    get = lambda r, c: _clean(df_raw.iloc[r, c]) if c is not None else ""

    rows, group, level2 = [], "", None
    for r in range(header_row + 1, len(df_raw)):
        current2 = get(r, c_level2)
        if current2:
            if level2 is not None and current2 != level2:
                break  # 二级分组换了（男子 → 女子/儿童），这一页到此为止
            level2 = current2
        group = get(r, c_level3) or group  # 三级分组是合并单元格，只有第一行有值
        sku = get(r, c_sku)
        if not sku:
            continue
        name, reason, tag_text = get(r, c_cn), get(r, c_reason), get(r, c_tag)
        feature = tag_text or reason
        tag = identify_tech_tag(tag_text or reason, name)
        big = "✅" in get(r, c_local)
        scene = _link(get(r, c_scene)) if big else ""
        source = (SCENE_LOCAL if is_local_path(scene) else SCENE) if scene else (SCENE_MISSING if big else PRODUCT)
        title = simplify_title({"名称": name, "卖点": feature}) if name else ""
        material = get_material_type(name, title, scene=bool(scene))
        rows.append({
            "分组": group,
            "序号": _price(get(r, c_no)),
            "卡片": BIG_CARD if big else SMALL_CARD,
            "SKU": sku,
            "产品图link": scene or _link(get(r, c_img)),
            "图片来源": source,
            "CN": title,
            "原中文名": name,
            "到手价": _price(df_raw.iloc[r, c_price]) if c_price is not None else "",
            "素材图": material,
            "科技卖点标签": tag,
            "组件示例": get_component_example(material, tag, big),
            "卖点原文": feature,
        })
    if not rows:
        raise ValueError("表头下面没有带 SKU 的商品行。")
    groups = {}
    for it in rows:
        groups.setdefault(it["分组"], []).append(it)
    rows = [it for items in groups.values() for it in _order_group(items)]
    df = pd.DataFrame(rows, columns=OUTPUT_COLUMNS)
    return df, build_workbook(df)


def build_workbook(df):
    """把整理好的表写成 Excel（首页线框 + 空白的最终视觉稿），要人工核对的格子标浅红"""
    output_buffer = io.BytesIO()
    with pd.ExcelWriter(output_buffer, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='首页线框', index=False)
        workbook = writer.book
        worksheet = writer.sheets['首页线框']
        fill = PatternFill(fill_type='solid', fgColor=UNRESOLVED_FILL)
        for column in CHECK_COLUMNS:
            col_number = df.columns.get_loc(column) + 1
            for row_number, value in enumerate(df[column], start=2):
                if not value or (column == "CN" and str(value).endswith("服装")):
                    worksheet.cell(row=row_number, column=col_number).fill = fill
        source_col = df.columns.get_loc("图片来源") + 1
        for row_number, value in enumerate(df["图片来源"], start=2):
            if value in RED_SOURCES:
                worksheet.cell(row=row_number, column=source_col).fill = fill
        workbook.create_sheet('最终视觉稿')
        worksheet.views.sheetView[0].tabSelected = True
        writer.sheets['最终视觉稿'].views.sheetView[0].tabSelected = False

    output_buffer.seek(0)
    return output_buffer


# ---------------------------------------------------------------- 本机小工具（全自动上传共享盘场景图）
TOOLS = Path(__file__).resolve().parent.parent / "tools"
TOOL_NAME = "乔丹场景图上传工具"
TOOL_FILES = (("scene_uploader.py", TOOLS / "scene_uploader.py"),
              ("上传乔丹场景图.bat", TOOLS / "scene_uploader_win" / "上传乔丹场景图.bat"),
              ("安装运行环境.bat", TOOLS / "scene_uploader_win" / "安装运行环境.bat"),
              ("install_env.ps1", TOOLS / "scene_uploader_win" / "install_env.ps1"),
              ("说明.txt", TOOLS / "scene_uploader_win" / "说明.txt"))
_tool_cache = {}


def tool_zip():
    """小工具压缩包（文件夹 + 脚本 + 启动器 + 说明），按文件修改时间缓存"""
    key = tuple(path.stat().st_mtime_ns for _, path in TOOL_FILES)
    if _tool_cache.get("key") != key:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for name, path in TOOL_FILES:
                z.writestr(f"{TOOL_NAME}/{name}", path.read_bytes())
        _tool_cache.update(key=key, data=buf.getvalue())
    return _tool_cache["data"]


def render_tools():
    """乔丹入口：Z 列在共享盘上时，推荐先用本机小工具全自动上传"""
    import streamlit as st
    with st.expander("Z 列场景图在公司共享盘上？用小工具全自动上传", icon=":material/upload_file:"):
        st.markdown(
            "网站读不到共享盘，小工具在你自己的电脑上运行：\n"
            "1. 下载解压，把运营表拖到「上传乔丹场景图.bat」上（第一次输入 rako.im 账号密码，30 天免登录）；\n"
            "2. 它从共享盘取出 Z 列的图上传到 rako.im（7 天后自动删除），另存「原名-场景图已上传.xlsx」："
            "Z 列换成网址、只留第一个工作表、图片压缩到 10MB 以内；\n"
            "3. 把新表格传到这里转换，大卡就直接是场景图网址。\n\n"
            "不用自己装 Python：第一次运行会自动从国内镜像装好 Python 3 和 Pillow（只装给当前用户，不需要管理员），"
            "也可以先双击「安装运行环境.bat」。不想装工具的话，转换后在下面手动补传也行。")
        st.download_button("下载小工具（Windows）", data=tool_zip(), file_name=f"{TOOL_NAME}.zip",
                           mime="application/zip", on_click="ignore", icon=":material/download:")


# ---------------------------------------------------------------- 共享盘场景图补传
def pending_scenes(df):
    """还在共享盘上的场景图：[(文件名, 原路径)]，同名只列一次"""
    seen = {}
    for link, source in zip(df["产品图link"], df["图片来源"]):
        if source == SCENE_LOCAL:
            seen.setdefault(scene_file_name(link), link)
    return list(seen.items())


def apply_scene_urls(df, urls):
    """urls：{文件名小写: rako.im 网址}；对上的行换成网址，其余不动"""
    df = df.copy()
    for i in df.index:
        if df.at[i, "图片来源"] == SCENE_LOCAL:
            url = urls.get(scene_file_name(df.at[i, "产品图link"]).lower())
            if url:
                df.at[i, "产品图link"] = url
                df.at[i, "图片来源"] = SCENE_HOSTED
    return df


def render_scene_upload(df, output_buffer):
    """转换后：列出共享盘上的场景图，让用户选中上传；返回换好网址的 (df, Excel)"""
    import streamlit as st
    try:
        from modules import scene_store, trial
    except ImportError:
        import scene_store
        import trial
    pending = pending_scenes(df)
    if not pending:
        return df, output_buffer
    state = st.session_state
    cache = state.setdefault("jordan_scene_urls", {})  # 上传框的 file_id → 网址，页面重跑不重复存
    with st.container(border=True, key="jordan-scenes"):
        st.markdown(f"**大卡场景图：{len(pending)} 张在共享盘上，需要补传**")
        st.caption("网站和 Figma 都读不到公司共享盘、你电脑上的文件。把下面这几张图选中上传，网站按文件名自动对上，"
                   "图片存到 rako.im、7 天后自动删除，下载的表格里「产品图link」会换成图片网址。")
        folders = list(dict.fromkeys(ntpath.dirname(link.replace("file:///", "")) for _, link in pending))
        st.caption("在选择文件的窗口地址栏粘贴文件夹路径，可直接打开共享盘：")
        st.code("\n".join(folders), language=None)
        if trial.is_guest():
            st.info("登录后可上传场景图。", icon=":material/lock:")
            for name, _ in pending:
                st.markdown(f"- `{name}`")
            return df, output_buffer
        files = st.file_uploader("场景图", type=["jpg", "jpeg", "png", "webp"], accept_multiple_files=True,
                                 key="jordan-scene-files", label_visibility="collapsed")
        wanted = {name.lower(): name for name, _ in pending}
        urls = {}
        for f in files or []:
            key = f.name.lower()
            if key not in wanted:
                st.warning(f"「{f.name}」不在表格 Z 列里，没有用上。", icon=":material/help:")
                continue
            if f.file_id not in cache:
                try:
                    cache[f.file_id] = scene_store.save(f.getvalue())
                except ValueError as e:
                    st.error(f"「{f.name}」上传失败：{e}")
                    continue
            urls[key] = cache[f.file_id]
        for name, _ in pending:
            done = name.lower() in urls
            st.markdown(f"{'✅' if done else '⬜'} `{name}`" + ("　已上传" if done else "　待上传"))
        if not urls:
            return df, output_buffer
        df = apply_scene_urls(df, urls)
        left = len(pending) - len(urls)
        if left:
            st.caption(f"还有 {left} 张没上传，表格里这几行仍是共享盘路径（标红）。")
        else:
            st.success("场景图都已上传，下载的表格里是 rako.im 的图片网址。", icon=":material/check_circle:")
    return df, build_workbook(df)

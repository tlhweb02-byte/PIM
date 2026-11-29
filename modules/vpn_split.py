"""合租分摊（/vpn 第 03 部分）：按天平摊年费，中途有人加入时只付剩余天数的钱，平均退给已在群里的人。

算法移植自用户提供的「合租分摊计算器.html」（2026-11-29），结果与原网页一致：
- 每天费用 = 总价 ÷ 总天数，当天在群里的人平分这一天的费用；
- 第 X 天有人加入、剩余 R 天、加入前 n 人：新人付 总价 × R ÷ 总天数 ÷ (n+1)（四舍五入到分），
  这笔钱平均分给原来的 n 个人；
- 金额以「分」为整数计算，除不尽的几分钱依次分给排在前面的人。

原网页把数据存在浏览器 localStorage，换设备就没了；这里改存服务器 data/vpn_split.json
（data/ 已在 .gitignore 中，不入库），所有能打开 /vpn 的人看到同一份。
"""
import datetime as dt
import json
import math
import os
import tempfile
import threading
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from fractions import Fraction
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "vpn_split.json"
MAX_MEMBERS = 30
DEFAULT = {
    "total": "458.64", "start": "2026-11-24", "end": "2027-11-24",
    "members": ["我", "成员2", "成员3", "成员4", "成员5", "成员6"],
    "joiners": [],  # [{"name": "...", "date": "YYYY-MM-DD"}]
    "rev": 0, "updated": "", "by": "",
}
_lock = threading.Lock()


# ---------------------------------------------------------------------------
# 读写
# ---------------------------------------------------------------------------
def _default():
    return json.loads(json.dumps(DEFAULT))


def normalize(state):
    """把任意来源的数据整理成标准结构（缺字段补默认值，名字去空格、去掉空行）。"""
    out = _default()
    if not isinstance(state, dict):
        return out
    for k in ("total", "start", "end", "updated", "by"):
        if state.get(k) not in (None, ""):
            out[k] = str(state[k]).strip()
    members = [str(m).strip() for m in state.get("members") or [] if m is not None and str(m).strip()]
    out["members"] = members[:MAX_MEMBERS] or ["我"]
    joiners = []
    for j in state.get("joiners") or []:
        if not isinstance(j, dict) or not j.get("date"):
            continue
        joiners.append({"name": str(j.get("name") or "").strip() or "新人", "date": str(j["date"])[:10]})
    out["joiners"] = joiners
    try:
        out["rev"] = int(state.get("rev") or 0)
    except (TypeError, ValueError):
        out["rev"] = 0
    return out


def load(path=None):
    path = path or DATA
    try:
        with open(path, encoding="utf-8") as f:
            return normalize(json.load(f))
    except (OSError, ValueError):
        return _default()


def save(state, path=None, by=""):
    """原子写入（先写临时文件再替换），权限 600。返回保存后的数据（rev 加 1）。"""
    path = Path(path or DATA)
    with _lock:
        state = normalize(state)
        state["rev"] = load(path)["rev"] + 1
        state["updated"] = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).strftime("%Y-%m-%d %H:%M")
        state["by"] = by
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".vpn_split.", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(state, f, ensure_ascii=False, indent=2)
            os.chmod(tmp, 0o600)
            os.replace(tmp, path)
        except BaseException:
            if os.path.exists(tmp):
                os.unlink(tmp)
            raise
    return state


# ---------------------------------------------------------------------------
# 计算（金额单位：分）
# ---------------------------------------------------------------------------
def split(amount, n):
    """整数 amount 均分成 n 份，余数依次给前几位。"""
    base, r = divmod(amount, n)
    return [base + (1 if i < r else 0) for i in range(n)]


def yuan(cents):
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}{cents // 100}.{cents % 100:02d}"


def _round_half_up(fr):
    return math.floor(fr + Fraction(1, 2))


def _date(s):
    return dt.date.fromisoformat(str(s)[:10])


def compute(state):
    """返回 dict：出错时只有 err；否则含 C（总价分）、D（天数）、n0、init、people、events。"""
    state = normalize(state)
    try:
        C = int((Decimal(state["total"]) * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))
    except (InvalidOperation, ValueError):
        C = 0
    if C <= 0:
        return {"err": "请填写一年总价。"}
    try:
        s, e = _date(state["start"]), _date(state["end"])
    except ValueError:
        return {"err": "请填写开始和到期日期。"}
    D = (e - s).days
    if D <= 0:
        return {"err": "到期日期要晚于开始日期。"}

    n0 = len(state["members"])
    init = split(C, n0)
    people = [{"name": name, "join_day": 0, "join_pay": 0, "refund": 0, "initial": init[i],
               "is_new": False, "date": state["start"]} for i, name in enumerate(state["members"])]

    js = []
    for idx, j in enumerate(state["joiners"]):
        try:
            d = (_date(j["date"]) - s).days
        except ValueError:
            return {"err": f"“{j['name']}”的加入日期格式不对。"}
        if d < 0:
            return {"err": f"“{j['name']}”的加入日期早于开始日期。"}
        if d >= D:
            return {"err": f"“{j['name']}”的加入日期不早于到期日，无需付费。"}
        js.append((d, idx, j))
    js.sort(key=lambda x: (x[0], x[1]))
    if n0 + len(js) > MAX_MEMBERS:
        return {"err": f"总人数不能超过 {MAX_MEMBERS} 人。"}

    events = []
    for d, _, j in js:
        n, R = len(people), D - d
        pay = _round_half_up(Fraction(C * R, D * (n + 1)))
        parts = split(pay, n)
        transfers = []
        for p, amt in zip(people, parts):
            p["refund"] += amt
            transfers.append({"name": p["name"], "amt": amt})
        people.append({"name": j["name"], "join_day": d, "join_pay": pay, "refund": 0, "initial": 0,
                       "is_new": True, "date": j["date"]})
        events.append({"who": j["name"], "date": j["date"], "R": R, "n": n, "pay": pay, "transfers": transfers})

    # 按天精确平摊值（核对用，单位：分，Fraction）
    bounds = sorted({0, D, *(p["join_day"] for p in people)})
    for p in people:
        p["exact"] = Fraction(0)
    for a0, a1 in zip(bounds, bounds[1:]):
        active = [p for p in people if p["join_day"] <= a0]
        for p in active:
            p["exact"] += Fraction(C * (a1 - a0), D * len(active))
    for p in people:
        p["net"] = p["initial"] + p["join_pay"] - p["refund"]
    return {"C": C, "D": D, "n0": n0, "init": init, "people": people, "events": events}


def notice_text(event):
    """「复制群通知」的文字，与原网页一致。"""
    lines = [f"{event['who']} 于 {event['date']} 加入，剩余 {event['R']} 天，应付 {yuan(event['pay'])} 元。",
             f"平分给原来 {event['n']} 人："]
    lines += [f"  {t['name']} 收 {yuan(t['amt'])} 元" for t in event["transfers"]]
    return "\n".join(lines)

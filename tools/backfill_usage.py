"""从 pim 服务日志补录浣客生图的历史记录到 data/stats.db（数据统计上线前的任务）。

tlhweb 读不了 journal，由 root 导出日志、通过标准输入传进来：
  journalctl -u pim -o short-unix --no-pager | sudo -u tlhweb .venv/bin/python tools/backfill_usage.py
可重复运行：同一工具同一时刻已有记录的跳过。加 --dry-run 只打印不写入。

旧日志只打印了成功的任务和访客失败，使用者记为「历史日志」；没有张数的（旧版快速扩图、抠图、图层拆分）按 1 张计。
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from modules import usage  # noqa: E402

LINE = re.compile(r"^(?P<ts>\d+\.\d+) \S+ \S+: \[(?P<tag>素材生成|扩图|抠图|高清放大|图层拆分)\] (?P<msg>.*)$")
DAM = re.compile(r"^(?P<model>\S+) \S+ (?:质量 \S+ )?(?P<n>\d+) 张 (?:参考图 (?P<refs>\d+) 张 )?(?:出图 )?(?P<sec>\d+) 秒")
EXPAND_DAM = re.compile(r"^DAM (?P<provider>[A-Z]+) \d+x\d+ (?P<n>\d+) 张 .*生成 (?P<sec>\d+) 秒")
EXPAND_FAST = re.compile(r"^\d+x\d+ [\d.]+MB .*生成 (?P<sec>\d+) 秒")
TOOL_DONE = re.compile(r"^完成 .*生成 (?P<sec>\d+) 秒")
TOOL_TAGS = {"抠图": "cutout", "高清放大": "upscale", "图层拆分": "layers"}
PROVIDERS = {"TUKELI": "图可丽", "VOLCENGINE": "火山云"}


def model_names() -> dict:
  """素材生成的模型代码 → 名称（取自模型列表缓存）"""
  try:
    data = json.loads((Path(usage.DEFAULT_DB).parent / "dam_options.json").read_text(encoding="utf-8"))
    return {m["code"]: m["name"] for m in data["options"]["models"]}
  except Exception:
    return {}


def parse(lines, names=None):
  """日志行 → record() 的参数字典列表"""
  names = names or {}
  out = []
  for raw in lines:
    m = LINE.match(raw.strip())
    if not m:
      continue
    ts, tag, msg = float(m["ts"]), m["tag"], m["msg"]
    base = {"ts": ts, "user": usage.HISTORY}
    if tag == "素材生成":
      if msg.startswith("访客体验失败"):
        out.append({**base, "tool": "dam", "ok": False, "user": usage.GUEST})
      elif d := DAM.match(msg):
        out.append({**base, "tool": "dam", "ok": True, "images": int(d["n"]), "inputs": int(d["refs"] or 0),
                    "seconds": int(d["sec"]), "model": names.get(d["model"], d["model"])})
    elif tag == "扩图":
      if msg.startswith("访客体验失败"):
        out.append({**base, "tool": "expand", "ok": False, "inputs": 1, "user": usage.GUEST, "model": "快速"})
      elif d := EXPAND_DAM.match(msg):
        out.append({**base, "tool": "expand", "ok": True, "images": int(d["n"]), "inputs": 1,
                    "seconds": int(d["sec"]), "model": PROVIDERS.get(d["provider"], d["provider"])})
      elif d := EXPAND_FAST.match(msg):
        out.append({**base, "tool": "expand", "ok": True, "images": 1, "inputs": 1, "seconds": int(d["sec"]),
                    "model": "快速"})
    else:
      tool = TOOL_TAGS[tag]
      if msg.startswith("失败"):
        out.append({**base, "tool": tool, "ok": False})
      elif d := TOOL_DONE.match(msg):
        out.append({**base, "tool": tool, "ok": True, "images": 1, "inputs": 1, "seconds": int(d["sec"])})
  return out


def main():
  dry = "--dry-run" in sys.argv
  added = skipped = 0
  for rec in parse(sys.stdin, model_names()):
    if usage.exists(rec["tool"], rec["ts"]):
      skipped += 1
      continue
    print(("[预览] " if dry else "") + f"{usage.day_of(rec['ts'])} {usage.TOOLS[rec['tool']]} "
          f"{'成功' if rec['ok'] else '失败'} {rec.get('images', 0)} 张 {rec.get('model', '')}")
    if not dry:
      usage.record(**rec)
    added += 1
  print(f"{'可补录' if dry else '已补录'} {added} 条，已存在跳过 {skipped} 条")


if __name__ == "__main__":
  main()

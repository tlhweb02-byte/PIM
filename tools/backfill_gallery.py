"""把「生图记录」上线前出的图从 DAM 历史补录到 gallery（只读 DAM，不扣额度）。

  cd /opt/pim && sudo -u tlhweb .venv/bin/python -m tools.backfill_gallery [--dry-run]

按「模型 + 提交时间 + 张数」把使用记录和 DAM 会话一一对应，对不上的不录（那个账号也会直接在 DAM 上出图）。
复用磁盘上缓存的登录，绝不重新登录（不触发验证码邮件）。可重复运行，已存的跳过。
"""
import datetime
import sys

from modules import gallery, usage
from tools.backfill_usage import model_names

EARLY, LATE = 5, 120  # 会话更新时间最多比推算的提交时间晚 5 秒、早 120 秒（旧日志的时刻含下载时间）


def conv_ts(text) -> float:
  return datetime.datetime.fromisoformat(text[:19]).replace(tzinfo=usage.BEIJING).timestamp()


def match(events, convs, names, images_of) -> list:
  """→ [(使用记录, 会话, 图片列表)]。images_of(会话) 返回已完成的图片，只对时间合适的会话调用"""
  pairs = []
  for i, e in enumerate(events):
    if e["tool"] != "dam" or not e["ok"] or e["seconds"] is None:
      continue
    for c in convs:
      gap = e["ts"] - e["seconds"] - conv_ts(c["updatedAt"])
      if -EARLY <= gap <= LATE and names.get(c["modelCode"], c["modelCode"]) == e["model"]:
        pairs.append((abs(gap), i, c["id"], c))
  out, used_e, used_c, cache = [], set(), set(), {}
  for _, i, cid, c in sorted(pairs, key=lambda p: p[:3]):
    if i in used_e or cid in used_c:
      continue
    if cid not in cache:
      cache[cid] = images_of(c)
    if len(cache[cid]) != events[i]["images"]:
      continue
    used_e.add(i)
    used_c.add(cid)
    out.append((events[i], c, cache[cid]))
  return sorted(out, key=lambda x: x[0]["ts"])


def _dam():
  from modules.baozun_dam.dam_api import DamAPI
  from modules.baozun_expand.baozun_api import BaozunExpandAPI, LoginRequired

  def refuse(*_):
    raise LoginRequired("缓存的登录已失效，先在网站上打开一次素材生成再运行")

  api = BaozunExpandAPI()
  api._login = refuse
  api._exchange_login = lambda: True  # 只有智能扩图的网关要兑换会话，DAM 用不到
  return DamAPI(api)


def main():
  dry = "--dry-run" in sys.argv
  from modules.baozun_dam.dam_api import DONE, EXPERT
  dam = _dam()
  convs, page = [], 1
  while True:
    data = dam._request("get", "/api/ai/conversations", retries=3, params={
        "page": page, "pageSize": 50, "expertCode": EXPERT, "sceneCode": "FREE_PLAY", "scope": "MINE"}) or {}
    convs += data.get("list") or []
    if not data.get("list") or len(convs) >= (data.get("total") or 0):
      break
    page += 1

  def images_of(c):
    msgs = dam._request("get", f"/api/ai/conversations/{c['id']}/messages", retries=3) or []
    return [im for m in msgs if m.get("role") == "assistant" and m.get("status") == DONE for im in m.get("images") or []]

  events = [e for e in usage.load() if e["tool"] == "dam" and e["ok"]]
  have = {r["image_id"] for r in gallery.load()}
  found = match(events, convs, model_names(), images_of)
  saved = 0
  for e, c, images in found:
    print(f"{e['day']} {e['user']} {len(images)} 张 会话 {c['id']} {c['title'][:20]}", flush=True)
    todo = [im for im in images if int(im["id"]) not in have]
    if dry or not todo:
      continue
    try:
      saved += gallery.save([{"id": im["id"], "bytes": dam.image_bytes(im["id"]), "size": f"{im.get('width')}×{im.get('height')}"}
                             for im in todo], c["title"], e["model"], e["user"], e["ts"])
    except Exception as ex:
      print(f"  下载失败，可重跑：{ex}", flush=True)
  print(f"使用记录 {len(events)} 次，对上 {len(found)} 次、{sum(len(x[2]) for x in found)} 张；新存 {saved} 张")


if __name__ == "__main__":
  main()

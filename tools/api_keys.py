"""管理接口密钥（modules/api_keys.py）。在 /opt/pim 下以 tlhweb 用户运行：

  sudo -u tlhweb .venv/bin/python -m tools.api_keys create <用户名> [备注]   新建，密钥原文只显示这一次
  sudo -u tlhweb .venv/bin/python -m tools.api_keys list                    列出（只显示开头结尾几位）
  sudo -u tlhweb .venv/bin/python -m tools.api_keys revoke <编号>           作废
"""
import datetime
import sys

from modules import api_keys


def _time(ts):
  return datetime.datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M") if ts else "-"


def main(argv):
  if len(argv) >= 2 and argv[0] == "create":
    key, key_id = api_keys.create(argv[1], " ".join(argv[2:]))
    print(f"已新建 #{key_id}（{argv[1]}），密钥只显示这一次，请妥善保存：\n{key}")
  elif argv == ["list"]:
    for k in api_keys.list_keys():
      state = "已作废" if k["revoked"] else "有效"
      print(f"#{k['id']}  {k['username'] or '(用户已删除)'}  {k['hint']}  {state}  "
            f"创建 {_time(k['created_at'])}  最后使用 {_time(k['last_used'])}  {k['note']}")
  elif len(argv) == 2 and argv[0] == "revoke" and argv[1].isdigit():
    print("已作废" if api_keys.revoke(int(argv[1])) else "没有这个编号，或已经作废")
  else:
    print(__doc__)
    return 1
  return 0


if __name__ == "__main__":
  sys.exit(main(sys.argv[1:]))

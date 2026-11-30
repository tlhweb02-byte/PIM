"""分流测试页（/split），说明见 modules/netcheck.py；网站清单在 assets/split.js 的 GROUPS。"""
from modules import netcheck


def render_ui():
    netcheck.render("分流测试", "逐个看看常用网站眼里你的出口 IP，核对代理规则有没有按预期生效。", "split.js", {"root": "cl-root-split"},
                    "检测时，你的浏览器会直接访问上面列出的网站，并向 ipquery.io、ipwho.is 查询 IP 归属，"
                    + netcheck.PRIVACY + "「连不上」可能是线路不通，也可能是对方拒绝了请求。本站与这些网站没有隶属或合作关系。")

"""pim.service 的启动入口：先在本进程里起智能扩图对外接口（modules/expand_api.py），再照常 `streamlit run app.py`。

Streamlit 只在有人打开网页时才运行 app.py。接口如果只在 app.py 里启动，每次重启后要等第一个访客进来才能用，
AI 调用会一直 502。这里提前导入的页面模块和 app.py 里导入的是同一个（sys.modules），
所以 get_api() / get_dam_api() 拿到的仍是网站共用的那个平台会话。app.py 里的 start() 留作兜底，重复调用只起一次。

systemd 用法见 deploy/pim-expand-api.conf（覆盖 ExecStart）：
  .venv/bin/python serve.py --server.port=8501 --server.address=127.0.0.1 --server.headless=true
"""
import sys


def main():
  from streamlit.web import cli

  from modules import expand_api
  from modules.baozun_dam import app as dam_page
  from modules.baozun_expand import app as expand_page

  expand_api.start(expand_page.get_api, dam_page.get_dam_api)
  sys.argv = ["streamlit", "run", "app.py", *sys.argv[1:]]
  return cli.main()


if __name__ == "__main__":
  sys.exit(main())

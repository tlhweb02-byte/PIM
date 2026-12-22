# python serve.py <www目录> <端口>：能承受并发的预览服务
import sys,functools,http.server
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a):pass
class S(http.server.ThreadingHTTPServer):
    request_queue_size=256;daemon_threads=True
S(('127.0.0.1',int(sys.argv[2])),functools.partial(H,directory=sys.argv[1])).serve_forever()

import functools,threading,http.server
from pathlib import Path
R=Path('.').resolve()
class H(http.server.SimpleHTTPRequestHandler):
    protocol_version='HTTP/1.1'  # 复用连接，免得同时开几个浏览器时端口用光
    def log_message(s,*a):pass
    def translate_path(s,p):
        p=p.split('?')[0].split('#')[0];return str(R/'cv3/index.html') if p=='/cv3' else str(R/p.lstrip('/'))
H.extensions_map={**H.extensions_map,'.webp':'image/webp','.woff2':'font/woff2','.js':'application/javascript'}
def serve():
    http.server.ThreadingHTTPServer.request_queue_size=128;s=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=s.serve_forever,daemon=True).start();return f'http://127.0.0.1:{s.server_port}/cv3'

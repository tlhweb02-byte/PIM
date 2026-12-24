# 慢网速（每张图晚 600 毫秒到）、正常速度往下看：裁掉的图开始展开时到没到，没到的还差多少毫秒。python -X utf8 t_slow.py <d|m> [ctl]，ctl 是不提前取的对照
import sys,time,threading
from playwright.sync_api import sync_playwright
import lib,http.server
T='m' in sys.argv;C='ctl' in sys.argv;W,H=(390,844) if T else (1440,900)
K=b'$$("img[loading=lazy]", e.target).forEach((i) => { i.loading = "eager"; }); } }), { rootMargin: "150% 0px" }'
class S(lib.H):
    def do_GET(s):
        if '.webp' in s.path or 'sig_thanks' in s.path: time.sleep(.6)
        if C and '/cv.js' in s.path:
            t=open('cv3/cv.js','rb').read();assert t.count(K)==1;t=t.replace(K,b'} }), { rootMargin: "150% 0px" }')
            s.send_response(200);s.send_header('Content-Type','application/javascript');s.send_header('Content-Length',str(len(t)));s.end_headers();s.wfile.write(t);return
        try: super().do_GET()
        except OSError: pass
http.server.ThreadingHTTPServer.request_queue_size=128;v=http.server.ThreadingHTTPServer(('127.0.0.1',0),S);v.handle_error=lambda *a:None;threading.Thread(target=v.serve_forever,daemon=True).start();U=f'http://127.0.0.1:{v.server_port}/cv3'
JS="""()=>{const shut=c=>{const m=/inset\\(([^)]*)\\)/.exec(c);if(!m)return false;const [t,r=t,b=t,l=r]=m[1].split(' round ')[0].trim().split(/\\s+/).map(parseFloat);return /%/.test(m[1])&&(t+b>=99||l+r>=94)};
 window.L=[];window.T0=performance.now();document.querySelectorAll('img[loading]').forEach(i=>{let e=i;while(e&&e!==document.body&&!shut(getComputedStyle(e).clipPath))e=e.parentElement;if(e&&e!==document.body&&!(i.complete&&i.naturalWidth))L.push({i,e,o:0,g:0})});
 const t=()=>{const n=performance.now();L.forEach(x=>{if(!x.o&&!shut(getComputedStyle(x.e).clipPath)){x.o=n;const q=x.e.getBoundingClientRect();x.v=q.bottom>0&&q.top<innerHeight&&q.right>0&&q.left<innerWidth}if(!x.g&&x.i.complete&&x.i.naturalWidth)x.g=n});requestAnimationFrame(t)};t()}"""
with sync_playwright() as p:
    b=p.chromium.launch(channel='msedge');A=[]
    for sel in ('.g-sec','.nk-guide','.nk-nodes','.nk-floors','.data','.ai-plug','.bye'):
        c=b.new_context(viewport=dict(width=W,height=H),is_mobile=T,has_touch=T);pg=c.new_page();pg.goto(U);pg.wait_for_load_state('load');pg.wait_for_timeout(2500)  # 首屏取完后会先取各章封面，等它取完再往下看，和真人差不多
        y=pg.evaluate("s=>document.querySelector(s).getBoundingClientRect().top+scrollY",sel)-H*2.7;pg.evaluate("y=>scrollTo({top:y,behavior:'instant'})",y);pg.evaluate(JS)
        t0=time.time();y0=y;n=3.2 if sel in('.nk-floors','.ai-plug') else 2.5
        while y<y0+H*n: y=y0+H*.9*(time.time()-t0);pg.evaluate("y=>scrollTo({top:y,behavior:'instant'})",y);pg.wait_for_timeout(25)
        pg.wait_for_timeout(750);r=pg.evaluate("()=>L.filter(x=>x.o&&x.v&&x.o-T0>900).map(x=>[x.i.getAttribute('src').split('/').pop().split('?')[0],x.g?Math.round(Math.max(0,x.g-x.o)):-1])");A+=r;c.close()
    z=[k for _,k in A];print('手机' if T else '桌面','对照' if C else '提前取',f'展开了 {len(z)} 张；展开时图已到 {sum(0<=k<40 for k in z)} 张；最久还要等 {max(z)} 毫秒；没到的',[a for a in A if not 0<=a[1]<40][:14]);b.close()

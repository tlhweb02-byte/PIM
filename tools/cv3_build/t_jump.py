# 慢网速（每个图片文件晚 600 毫秒到）下打开页面停几秒，再从底栏逐个跳过去：停稳时屏幕里还有哪些图没到。python -X utf8 t_jump.py <d|m> [ctl]，ctl 是不提前取封面的对照
import sys,time,threading,http.server
from playwright.sync_api import sync_playwright
import lib
LOG=[]
T='m' in sys.argv;C='ctl' in sys.argv;K=b'addEventListener("load", covers)'
class S(lib.H):
    def do_GET(s):
        if '.webp' in s.path or '/svg/' in s.path: LOG.append(s.path.split('/')[-1].split('?')[0])
        if '.webp' in s.path or '/svg/' in s.path: time.sleep(.6)
        if C and '/cv.js' in s.path:
            t=open('cv3/cv.js','rb').read();assert t.count(K)==1;t=t.replace(K,b'0')
            s.send_response(200);s.send_header('Content-Type','application/javascript');s.send_header('Content-Length',str(len(t)));s.end_headers();s.wfile.write(t);return
        try: super().do_GET()
        except OSError: pass
http.server.ThreadingHTTPServer.request_queue_size=128;v=http.server.ThreadingHTTPServer(('127.0.0.1',0),S);v.handle_error=lambda *a:None;threading.Thread(target=v.serve_forever,daemon=True).start();U=f'http://127.0.0.1:{v.server_port}/cv3'
JS="""()=>[...document.images].filter(i=>{const r=i.getBoundingClientRect(),c=getComputedStyle(i);return r.bottom>40&&r.top<innerHeight-40&&r.right>0&&r.left<innerWidth&&r.width>2&&c.visibility!='hidden'&&c.display!='none'&&!(i.complete&&i.naturalWidth)}).map(i=>(i.getAttribute('src')||'').split('/').pop().split('?')[0])"""
with sync_playwright() as p:
    b=p.chromium.launch(channel='msedge');out=[];er=[]
    for k in ('ai','ugg','sport','lux') if 'o' in sys.argv else ():
        c=b.new_context(viewport=dict(width=390,height=844) if T else dict(width=1440,height=900),is_mobile=T,has_touch=T);pg=c.new_page();pg.on('pageerror',lambda e:er.append(str(e)));pg.goto(U);pg.wait_for_load_state('load');pg.wait_for_timeout(5000)
        at=pg.evaluate("()=>Object.fromEntries([...document.images].map(i=>[(i.currentSrc||i.src).split('/').pop().split('?')[0],(i.closest('.chapter')?.querySelector('[id]')||{}).id||'-']))");LOG.clear()
        pg.evaluate("k=>document.querySelector(`#dock a[href=\"#${k}\"]`).click()",k);pg.wait_for_timeout(4500);q=[at.get(f,'?') for f in LOG]
        print('手机' if T else '桌面','跳到',k,'：前 12 张里本章',sum(x==k for x in q[:12]),'张；4.5 秒内共取',len(q),'张，别的章',sum(x!=k for x in q),'张');c.close()
    if 'o' in sys.argv:print('报错',er);b.close();sys.exit()
    ks=None
    for k in ('cv','index','nike','ai','ugg','sport','lux','contact'):
        c=b.new_context(viewport=dict(width=390,height=844) if T else dict(width=1440,height=900),is_mobile=T,has_touch=T);pg=c.new_page();pg.on('pageerror',lambda e:er.append(str(e)));pg.goto(U);pg.wait_for_load_state('load');pg.wait_for_timeout(2600)
        ks=ks or pg.evaluate("[...document.querySelectorAll('#dock a[href^=\"#\"]')].map(a=>a.getAttribute('href').slice(1))")
        if k not in ks: out.append((k,'底栏没有这一项'));c.close();continue
        pg.evaluate("k=>document.querySelector(`#dock a[href=\"#${k}\"]`).click()",k);y=y0=pg.evaluate('scrollY');still=0;t0=time.time()
        while time.time()-t0<4:  # 先动起来，再连续 3 次不变才算停稳
            pg.wait_for_timeout(50);n=pg.evaluate('scrollY');still=still+1 if n==y!=y0 else 0;y=n
            if still>=3:break
        a=pg.evaluate(JS);t1=time.time()-t0;pg.wait_for_timeout(350);out.append((k,a,pg.evaluate(JS),round(t1,1)));c.close()
    print('手机' if T else '桌面','对照' if C else '先取封面','底栏',ks,'报错',er)
    for x in out:print('  跳到',x[0],f'{x[3]} 秒停稳，没到的' if len(x)>3 else '',x[1],'再过 0.35 秒',x[2] if len(x)>2 else '')
    b.close()

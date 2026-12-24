# 逐屏扫一章：python scan.py <章节 id> <d|l|m> <输出目录> <light|dark> [步长=1] [列数=5] [单宽=460]
import sys
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright
from lib import serve
cid,mode,out,theme=sys.argv[1:5];step=float(sys.argv[5]) if len(sys.argv)>5 else 1;cols=int(sys.argv[6]) if len(sys.argv)>6 else 5;w=int(sys.argv[7]) if len(sys.argv)>7 else 460
V=dict(d=(1920,1200),l=(1440,900),m=(390,844))[mode];T=mode=='m';U=serve()
with sync_playwright() as p:
    b=p.chromium.launch(channel='msedge');c=b.new_context(viewport=dict(width=V[0],height=V[1]),is_mobile=T,has_touch=T,device_scale_factor=2 if T else 1)
    c.add_init_script(f"try{{localStorage.setItem('rako_theme','{theme}')}}catch(e){{}}")
    pg=c.new_page();pg.goto(U);pg.wait_for_timeout(900)
    box=pg.evaluate("(i)=>{const e=document.getElementById(i),s=e.closest('.chapter')||e;s.querySelectorAll('img').forEach(x=>x.loading='eager');const r=s.getBoundingClientRect();return [r.top+scrollY,r.height]}",cid)
    y,h=box;n=0;F=[]
    while y<box[0]+h-V[1]*.25 and n<60:
        pg.evaluate("(y)=>scrollTo({top:y,behavior:'instant'})",y);pg.wait_for_timeout(1150);f=Path(out)/f'{cid}_{mode}_{n:02d}.png';pg.screenshot(path=str(f));F.append(f);y+=V[1]*step;n+=1
    b.close()
I=[Image.open(f).convert('RGB') for f in F];I=[i.resize((w,round(i.height*w/i.width)),Image.LANCZOS) for i in I];hh=I[0].height;r=-(-len(I)//cols)
S=Image.new('RGB',(cols*(w+6),r*(hh+6)),(255,0,255))
for k,i in enumerate(I):S.paste(i,((k%cols)*(w+6),(k//cols)*(hh+6)))
S.save(Path(out)/f'sheet_{cid}_{mode}.jpg',quality=86);print(cid,mode,len(F),'张')

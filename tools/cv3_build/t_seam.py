# 换章衔接：python -X utf8 t_seam.py <宽x高[m]> <light|dark> [nike,ugg,…]   从收尾屏露头到下一章封面铺满，逐步截图拼成一张；并核对封面铺满时缩放归位、卡片下方不露底
import sys
from PIL import Image
from playwright.sync_api import sync_playwright
from lib import serve
a,th=sys.argv[1:3];N=sys.argv[3].split(',') if len(sys.argv)>3 else ('nike','ugg','ai','arena','lux');m=a.endswith('m');w,h=map(int,a.rstrip('m').split('x'));U=serve()
with sync_playwright() as p:
    b=p.chromium.launch(channel='msedge');c=b.new_context(viewport=dict(width=w,height=h),is_mobile=m,has_touch=m)
    c.add_init_script(f"try{{localStorage.setItem('rako_theme','{th}')}}catch(e){{}}")
    pg=c.new_page();er=[];pg.on('pageerror',lambda e:er.append(str(e)));pg.goto(U);pg.wait_for_load_state('load')
    go=lambda y:pg.evaluate('y=>scrollTo({top:y,behavior:"instant"})',y);ims=[]
    for n in N:
        top=pg.evaluate('n=>{const r=document.getElementById(n).parentElement.getBoundingClientRect();return r.top+scrollY}',n);sh=pg.evaluate('n=>document.querySelector(":is(.seam,.index).to-"+n).offsetHeight',n);print(n,'收尾屏高',sh,'=',round(sh/h,2),'屏')
        go(top-h*2);pg.wait_for_timeout(900)
        for k in (1.25,.95,.7,.45,.2,0):
            top=pg.evaluate('n=>{const r=document.getElementById(n).parentElement.getBoundingClientRect();return r.top+scrollY}',n);go(top-h*k);pg.wait_for_timeout(1100 if k>.9 else 500)
            q=pg.evaluate('n=>{const e=document.getElementById(n),r=e.getBoundingClientRect();return [e.style.scale,Math.round(r.top),Math.round(r.bottom),e.offsetHeight]}',n)
            if (q[2]<h and q[3]>=h) or (k==0 and q[0]): print('  有问题',n,k,q)
            f=f'shots/seam/x{a}_{th}_{n}_{k}.png';pg.screenshot(path=f);ims.append(Image.open(f).convert('RGB'))
    print(a,th,'报错',er,'横向溢出',pg.evaluate('document.documentElement.scrollWidth-innerWidth'));b.close()
cw=250 if m else 640;ch=cw*h//w;n=6 if m else 3;s=Image.new('RGB',(n*(cw+8),(len(ims)//n)*(ch+8)),'red')
for i,x in enumerate(ims): s.paste(x.resize((cw,ch)),(i%n*(cw+8),i//n*(ch+8)))
s.save(f'shots/seam/s_{a}_{th}{'_'+'-'.join(N) if len(sys.argv)>3 else ''}.png')

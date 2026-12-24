# 把新增素材裁好、转成 webp，放进 img/。只读原图，不改动
import sys, os
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
kv,pn,nk,out=sys.argv[1:5]
os.makedirs(out,exist_ok=True)
def save(im,name,w=None,q=84):
    if im.mode!='RGB':
        bg=Image.new('RGB',im.size,(255,255,255))
        if 'A' in im.getbands(): bg.paste(im,mask=im.getchannel('A'))
        else: bg=im.convert('RGB')
        im=bg
    if w and im.width>w: im=im.resize((w,round(im.height*w/im.width)),Image.LANCZOS)
    p=os.path.join(out,name+'.webp'); im.save(p,'WEBP',quality=q,method=6)
    return f'{name} {im.size[0]}x{im.size[1]} {os.path.getsize(p)//1024}KB'
def kvj(k):
    im=Image.open(f'{kv}/kv_{k}.png'); im.load()
    if k=='2x1': im=im.crop((12,0,im.width,im.height))
    return save(im,'kv_'+k,{'5x2':2200,'2x1':1800,'16x9':1700}.get(k))
def lay(_):
    im=Image.open(f'{pn}/laydown.jpg'); im.load()
    # 桌面：横幅；手机：竖幅，鞋子居中偏上
    a=save(im,'nk_lay',2000,74)
    w,h=im.size; b=im.crop((round(w*.20),round(h*.06),round(w*.76),round(h*.94)))
    return a+'\n'+save(b,'nk_lay_m',1080,74)
def fl(a):
    n,src,box=a
    im=Image.open(f'{nk}/{src}.webp').convert('RGB')
    return save(im.crop(box),n,None,88)
T=[('nk_t1','nk_page3',(12,517,738,1802)),('nk_t2','nk_page3',(12,1828,738,3157)),('nk_t3','nk_page4',(12,103,738,1505)),('nk_t4','nk_page4',(12,1530,738,2863))]
jobs=[(fl,t) for t in T]+[(kvj,k) for k in ['2x1','16x9','1x1','5x2','3x4','9x16','1x2']]+[(lay,0)]
with ThreadPoolExecutor(8) as ex:
    for r in ex.map(lambda j:j[0](j[1]),jobs): print(r)

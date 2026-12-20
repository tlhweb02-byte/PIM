"""/zg3 素材整理：dl/（Figma 原图）+ panel/（panels.py 渲染结果）+ zg2 同图高清版 → site/img、build.json。"""
import json, os, shutil
from concurrent.futures import ProcessPoolExecutor
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
OUT, Z2 = 'site/img', '../zg2'
def put(im, name, q=86, **k):
    im.save(f'{OUT}/{name}.webp', 'WEBP', quality=q, method=6, **k); return name, im.width, im.height
def run(a):
    kind, name, src, *r = a
    if kind == 'ph': return put(Image.open(src), name, 88)
    if kind == 'col':
        i = Image.open(src).convert('RGB'); return put(i, name, 82)
    i = Image.open(src)
    if kind == 'crop':            # 按设计稿取景，原图像素直出，不放大
        x, y, w, h, mw = r; i = i.convert('RGB').crop((x, y, x + w, y + h))
        return put(i.resize((mw, round(h * mw / w)), Image.LANCZOS) if w > mw else i, name, 90)
    if kind == 'logo':
        i = i.crop(i.getchannel('A').getbbox()); return put(i.resize((552, round(i.height * 552 / i.width)), Image.LANCZOS), name, 90)
    if kind == 'fit':
        w = min(r[0], i.width); i = i.convert('RGB'); return put(i.resize((w, round(i.height * w / i.width)), Image.LANCZOS), name, r[1])
HOME = ['ua-618', 'ua-ip', 'ua-day', 'ugg-d11', 'ugg-51', 'ugg-day']
UA, UGG = 'dl/d2bd9f40bde81ae0.png', f'{Z2}/dl/2936225b05f3b0e5.png'
JOBS = [('ph', f'{n}-ph', f'panel/{n}-ph.png') for n in HOME] + [('col', f'{n}-c{c}', f'panel/{n}-c{c}.png') for n in HOME for c in range(1, 6)] + [
 ('crop', 'cover-ugg', UGG, 1114, 40, 890, 1503, 936), ('crop', 'cover-ua', UA, 1202, 0, 739, 1247, 936),
 ('crop', 'photo-ugg', UGG, 1007, 109, 1107, 1202, 1920), ('crop', 'photo-ua', UA, 1024, 0, 1149, 1247, 1920),
 ('logo', 'logo-ua', f'{Z2}/dl/197cecf586882479.png'), ('logo', 'logo-ugg', f'{Z2}/dl/577191a9b8b1d346.png'),
 ('fit', 'kv-apple', 'dl/027685178cd3ed80.png', 1170, 84), ('fit', 'kv-tempo', 'dl/bc49ccf121e1bf31.png', 1170, 84), ('fit', 'kv-lego', 'dl/108b6ad8cb9ed4e7.png', 1170, 90),
 ('fit', 'kv-starbucks', 'dl/89fdbd44fa64fd17.png', 1170, 84), ('fit', 'kv-versace', 'dl/770be979eb6b8c74.png', 1170, 90), ('fit', 'kv-bose', 'dl/495ea3ccacfc6845.png', 1170, 84),
 ('fit', 'qr', f'{Z2}/dl/c3211c700ee7ef93.png', 720, 95)]
if __name__ == '__main__':
    shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT); img = {}
    with ProcessPoolExecutor(8) as ex:
        for n, w, h in ex.map(run, JOBS): img[n] = [w, h]
    b = json.load(open(f'{Z2}/build.json'))     # 对照长图、规范图、AI 版块配图与 zg2 同源，直接用已做好的高清版
    for n in ('ai-1a', 'ai-1b', 'ai-2a', 'ai-2b', 'ai-3a', 'ai-3b', 'ai-5', 'spec-1', 'spec-2', 'spec-3', 'spec-4', 'spec-5'):
        shutil.copy(f'{Z2}/site/img/{n}.webp', OUT); img[n] = b['img'][n]
    pages = {}
    for n, see in (('ua-old', 11580), ('ua-new', 14312)):
        p = b['pages'][n]; k, y, st = 718 / p['w'], 0, []
        for s in p['strips']:
            if y * k > see: break
            shutil.copy(f'{Z2}/site/img/{s[0]}.webp', OUT); st.append(s); y += s[2]
        assert y * k >= see, n; pages[n] = {'strips': st, 'see': see}
    json.dump({'img': img, 'pages': pages}, open('build.json', 'w'), indent=1)
    print('图片', len(os.listdir(OUT)), '张', round(sum(os.path.getsize(f'{OUT}/{f}') for f in os.listdir(OUT)) / 1e6, 1), 'MB', {k: v for k, v in img.items() if k.startswith(('cover', 'photo', 'logo', 'kv', 'qr'))})

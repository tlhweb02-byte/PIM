"""Nike 章节的网页图：python assets.py <portfolio_work 目录> <输出目录>"""
import sys, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
Image.MAX_IMAGE_PIXELS = None
P, O = Path(sys.argv[1]), Path(sys.argv[2]); L = Image.LANCZOS
def web(im, n, q=82):
    im.convert('RGB').save(O / f'{n}.webp', quality=q, method=6); print(n, im.size, (O / f'{n}.webp').stat().st_size // 1024, 'KB')
def cover(im, w, h, cx=.5, cy=.5):
    s = max(w / im.width, h / im.height); im = im.resize((round(im.width * s), round(im.height * s)), L)
    x, y = int((im.width - w) * cx), int((im.height - h) * cy); return im.crop((x, y, x + w, y + h))
# 宽版主图：画板 2800x1200（1920 居中，两侧各多 440），1 单位 = 1.2px
k = 1.2; W, H = round(2800 * k), round(1200 * k)
r = Image.open(P / 'nike/kv1_full.jpg').convert('RGB'); s = round(1320 * k); r = r.resize((s, s), L).crop((0, round(60 * k), s, round(60 * k) + H))
a = np.array(r).astype(float); sm = lambda e: np.stack([np.convolve(np.pad(e[:, c], 30, 'edge'), np.ones(61) / 61, 'valid') for c in range(3)], 1)
le, ri = sm(a[:, 4:50].mean(1)), sm(a[:, -50:-4].mean(1)); x0 = round((440 + 640) * k)
t = np.clip((np.arange(W) - x0) / s, 0, 1)[None, :, None]; bg = le[:, None] * (1 - t) + ri[:, None] * t
bg += np.random.default_rng(1).normal(0, 1.1, bg.shape[:2])[..., None]
can = Image.fromarray(bg.clip(0, 255).astype('uint8')); m = np.full((H, s), 255.); f = round(240 * k)
m[:, :f] *= np.linspace(0, 1, f); m[:, -f:] *= np.linspace(1, 0, f)
can.paste(r, (x0, 0), Image.fromarray(m.astype('uint8'))); web(can, 'wide_nike', 86)
web(Image.open(P / 'out/cover.jpg').resize((2000, 1250), L), 'hero_nike', 84)
web(Image.open(P / 'out/mood1.jpg').resize((1900, round(1900 * 1214 / 2852)), L), 'nike_1')
for i in (2, 3): web(Image.open(P / f'out/mood{i}.jpg').resize((950, round(950 * 1214 / 1426)), L), f'nike_{i}')
for i in (1, 2, 3): web(Image.open(P / f'out/ph{i}.jpg').resize((1136, 638), L), f'nk_ph{i}', 88)
for i in (1, 2, 3, 4): web(Image.open(P / f'out/pc{i}.jpg').resize((860, 330), L), f'nk_kv{i}', 86)
# 楼层卡片
FL = {n: Image.open(P / f'out/fl_{n}.png').convert('RGB') for n in ('kv', 'quick', 'coupon', 'benefit', 'sport', 'presale')}
def card(p, x0, x1):  # 从模板页里取出整张商品楼层
    im = Image.open(P / p).convert('RGB'); a = np.array(im).astype(int); w = np.abs(a[:, x0 + 4] - 255).sum(1) < 6
    y0 = next(y for y in range(160, 400) if w[y] and w[y + 20] and not w[y - 1]); y1 = y0
    while y1 < 1035 and w[y1 + 1]: y1 += 1
    c = im.crop((x0, y0, x1, y1 + 1)); return c.resize((726, round(c.height * 726 / c.width)), L)
T = {1: card('vc/s56_tm01.png', 482, 879), 2: card('vc/s57.png', 762, 1159), 3: card('vc/s58.png', 762, 1159), 5: card('vc/s60.png', 762, 1159)}
print({k: v.size for k, v in T.items()})
def page(parts, n, q=80):
    y, pos = 104, []
    for p in parts: pos.append((y, p.height)); y += p.height + 24
    S = Image.new('RGB', (750, y + 40), (240, 240, 240))
    for p, (yy, h) in zip(parts, pos):
        m = Image.new('L', (p.width * 3, h * 3), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, p.width * 3 - 1, h * 3 - 1), 72, fill=255)
        S.paste(p, (12, yy), m.resize(p.size, L))
    web(S, n, q); return {'h': S.height, 'pos': pos}
J = {'p1': page([FL[n] for n in ('kv', 'quick', 'coupon', 'benefit', 'sport', 'presale')] + [T[3]], 'nk_page1', 84),
     'p2': page([FL['benefit'], FL['presale'], FL['sport']], 'nk_page2'), 'p3': page([FL['sport'], T[1], T[5]], 'nk_page3'), 'p4': page([T[3], T[2]], 'nk_page4')}
for n, im in FL.items(): web(im, f'nk_f_{n}', 88)
web(T[3], 'nk_f_tpl', 86)
(O / '../nk.json').write_text(json.dumps(J)); print(J)

"""用设计稿截图在高清原图里定位取景框（归一化互相关，先粗后细），并量标志的实际大小。"""
import numpy as np
from PIL import Image
def arr(im): return np.asarray(im.convert('L'), dtype=np.float64)
def ncc(S, T):
    h, w = T.shape; H, W = S.shape
    if h > H or w > W: return -1, 0, 0
    T = T - T.mean(); n = (H, W)
    c = np.fft.irfft2(np.fft.rfft2(S) * np.conj(np.fft.rfft2(T, n)), n)[:H - h + 1, :W - w + 1]
    I = np.pad(S, ((1, 0), (1, 0))).cumsum(0).cumsum(1); J = np.pad(S * S, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    box = lambda A: A[h:, w:] - A[:-h, w:] - A[h:, :-w] + A[:-h, :-w]
    v = np.sqrt(np.maximum(box(J) - box(I) ** 2 / (h * w), 1e-9)) * np.sqrt((T * T).sum()); r = c / v
    y, x = np.unravel_index(r.argmax(), r.shape); return r[y, x], x, y
def find(src, shot, box, name):
    S = Image.open(src).convert('RGB'); T = Image.open(shot).convert('RGB').crop(box); tw, th = T.size
    best = (-1,)
    lo, hi, red = 500, S.height, 8
    for rnd in range(3):
        t = arr(T.resize((tw // red, th // red), Image.LANCZOS))
        for hs in np.linspace(lo, hi, 60 if rnd == 0 else 25):
            k = t.shape[0] / hs
            r, x, y = ncc(arr(S.resize((round(S.width * k), round(S.height * k)), Image.LANCZOS)), t)
            if r > best[0] or rnd and hs == lo: best = max(best, (r, x / k, y / k, hs * tw / th, hs), key=lambda b: b[0])
        st = (hi - lo) / (60 if rnd == 0 else 25) * 1.5; lo, hi, red = max(300, best[4] - st), min(S.height, best[4] + st), max(3, red // 2); best = (-1,) if rnd < 2 else best
    print(name, '相关度 %.4f 取景 x=%.0f y=%.0f w=%.0f h=%.0f' % best)
find('dl/2936225b05f3b0e5.png', 'ref/s01.png', (880, 166, 1348, 956), '封面 UGG')
find('dl/2936225b05f3b0e5.png', 'ref/s12.png', (910, 0, 1920, 1096), '概览 UGG')
find('dl/d2bd9f40bde81ae0.png', 'ref/s01.png', (1372, 166, 1840, 956), '封面 UA')
find('dl/d2bd9f40bde81ae0.png', 'ref/s05.png', (910, 0, 1920, 1096), '概览 UA')
def bbox(shot, box, name, dark=True):
    a = arr(Image.open(shot).crop(box)); ys, xs = np.where(a > 130)
    print(name, '标志范围 x=%d y=%d w=%d h=%d' % (box[0] + xs.min(), box[1] + ys.min(), np.ptp(xs) + 1, np.ptp(ys) + 1))
bbox('ref/s04.png', (800, 330, 1120, 620), 'UA 章节'); bbox('ref/s11.png', (800, 330, 1120, 620), 'UGG 章节')
bbox('ref/s05.png', (84, 146, 249, 239), 'UA 底板'); bbox('ref/s12.png', (84, 146, 249, 239), 'UGG 底板')
for f in ('dl/197cecf586882479.png', 'dl/577191a9b8b1d346.png', 'dl/360a993ac991cd86.png'):
    i = Image.open(f); print(f, i.size, '不透明区域', i.getchannel('A').getbbox())
for f in ('ref/lego_raw', 'ref/versace_raw'): print(f, Image.open(f).size)

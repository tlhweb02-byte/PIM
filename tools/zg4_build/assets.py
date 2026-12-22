"""/zg4 新增的图：python assets.py <Figma 原图目录 dl/> <zg4 目录>。按设计稿的取景框从原图裁切，只缩小不放大。
其余图片与 /zg3 相同，由 build.py 从 zg3 复制。"""
import os, re, sys
from PIL import Image
DL, OUT = sys.argv[1], sys.argv[2] + '/img'
os.makedirs(OUT, exist_ok=True)
# 名称: (原图, 取景框宽, 高, 图宽%, 图高%, 左%, 上%, 最大输出宽)，百分比照抄设计代码；图宽为 None 表示居中铺满
CROPS = {
    'cover-ugg': ('ugg.png', 376, 554, 352.61, 132.8, -126.34, -9.3, 900),
    'cover-ua': ('ua.png', 376, 554, 314.76, 114.68, -157.32, -11.47, 900),
    'cover-winter': ('winter.png', 398.844, 551.464, 118.33, 128.57, -8.17, -10.78, 950),
    'ai-1a': ('ugg.png', 320, 428, 339.21, 142.86, -122.98, -14.29, 800),
    'ai-1b': ('ai1.png', 760, 428, None, None, 0, 0, 1520),
    'ai-2a': ('ai2.png', 390, 480, 113.64, 138.7, -9.09, 0, 980),
    'ai-2b': ('ai3.png', 390, 480, 121.95, 149.03, -10.98, -5.96, 980),
    'ai-3a': ('ai4.png', 390, 480, 100, 257.93, 0, -61.9, 1000),
    'ai-3b': ('ai5.png', 390, 480, 100, 257.93, 0, -41.94, 1000),
    'ai-5': ('ai6.png', 160, 420, 100, 120.93, 0, -0.73, 520),
    'qr': ('qr.png', 170, 206, 100, 122.72, 0, -2.73, 680),
}
for n, (src, w, h, pw, ph, pl, pt, cap) in CROPS.items():
    im = Image.open(f'{DL}/{src}').convert('RGB')
    if pw is None:
        k = min(im.width / w, im.height / h); bw, bh = w * k, h * k; x, y = (im.width - bw) / 2, (im.height - bh) / 2
    else:
        kx, ky = im.width / (w * pw / 100), im.height / (h * ph / 100)
        assert abs(kx / ky - 1) < .035, (n, kx, ky)  # UA 那张设计稿里纵向拉了 2.6%，照设计稿
        x, y, bw, bh = -pl / 100 * w * kx, -pt / 100 * h * ky, w * kx, h * ky
    assert x >= -1 and y >= -1 and x + bw <= im.width + 1.5 and y + bh <= im.height + 1.5, (n, x, y, bw, bh, im.size)
    ow = round(min(bw, cap)); box = (max(0, x), max(0, y), min(im.width, x + bw), min(im.height, y + bh))
    im.resize((ow, round(ow * h / w)), Image.LANCZOS, box=box).save(f'{OUT}/{n}.webp', quality=92 if n == 'qr' else 86, method=6)
    print(n, f'原图可用 {bw:.0f}px → {ow}px', os.path.getsize(f'{OUT}/{n}.webp') // 1024, 'KB')
# 通栏大字：Gotham 是商业字体，不上传，用 Figma 导出的轮廓
s = open(f'{DL}/word.svg', encoding='utf-8').read()
d = re.findall(r'<path id="Portfolio[^>]*? d="([^"]+)"', s); assert len(d) == 1
open(f'{OUT}/word.svg', 'w', encoding='utf-8').write(f'<svg xmlns="http://www.w3.org/2000/svg" width="1760" height="316" viewBox="0 0 1760 316"><path fill="#fffaf0" d="{d[0]}"/></svg>')

"""封面的挥手图：python -I -X utf8 hand.py <设计稿里的原图 300×300，黄色> <cv2/img/hand.webp，肤色小图> <输出.webp>
设计稿里是黄色原图加了调色，导出的小图只有 147 像素宽，放大会糊。这里按小图的颜色给原图调色，得到更清楚的一张。
两侧的摆动线原来是深蓝，深色背景上看不见，改成标题的蓝。"""
import sys
import numpy as np
from PIL import Image

raw, small, out = sys.argv[1:]
im = Image.open(raw).convert("RGBA"); im = im.crop(im.getbbox()); s = Image.open(small).convert("RGBA")
A = np.asarray(im).astype(float); a = np.asarray(im.resize(s.size, Image.LANCZOS)).astype(float); b = np.asarray(s).astype(float)
# 连通块：最大的一块是手，其余四条是摆动线
M = A[..., 3] > 40; lab = np.zeros(M.shape, int); size = {}
for y, x in zip(*np.nonzero(M)):
    if lab[y, x]: continue
    k = len(size) + 1; st = [(y, x)]; lab[y, x] = k; c = 0
    while st:
        i, j = st.pop(); c += 1
        for u, v in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if 0 <= u < M.shape[0] and 0 <= v < M.shape[1] and M[u, v] and not lab[u, v]: lab[u, v] = k; st.append((u, v))
    size[k] = c
hand = max(size, key=size.get); print("连通块", sorted(size.values(), reverse=True))
basis = lambda p: np.stack([np.ones(len(p))] + [p[:, i] for i in range(3)] + [p[:, i] * p[:, j] for i in range(3) for j in range(i, 3)], 1)  # 二次多项式
warm = (a[..., 3] > 250) & (b[..., 3] > 250) & (a[..., 0] > 120)  # 只拿手上的点来配色
X, Y = a[warm][:, :3] / 255, b[warm][:, :3] / 255; w = np.linalg.lstsq(basis(X), Y, rcond=None)[0]
print("配色误差（0-255）", np.abs(basis(X) @ w - Y).mean(0).round(4) * 255)
P = A.copy(); px = A[..., :3].reshape(-1, 3) / 255; P[..., :3] = (np.clip(basis(px) @ w, 0, 1) * 255).reshape(A[..., :3].shape)
line = (lab != hand) & (A[..., 3] > 0) & ~((lab == 0) & (A[..., 0] > 120))
P[line, :3] = (44, 114, 253)
ok = (A[..., 3] > 250); C = np.where(ok[..., None], P[..., :3], 0.)
for _ in range(6):  # 半透明的边缘用旁边实色像素的颜色，不然浅色背景上有一圈灰边
    n = np.zeros(ok.shape); t = np.zeros(C.shape)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)): k = np.roll(ok, (dy, dx), (0, 1)); n += k; t += np.roll(C, (dy, dx), (0, 1)) * k[..., None]
    new = ~ok & (n > 0); C[new] = t[new] / n[new][:, None]; ok |= new
P[..., :3] = np.where(ok[..., None], C, P[..., :3])
pad = 5; r = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad)); r.paste(Image.fromarray(P.round().astype("uint8")), (pad, pad))
r.save(out, quality=92, method=6); print(r.size)

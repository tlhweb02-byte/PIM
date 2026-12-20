"""/zg2 素材处理：dl/（Figma 原图）→ site/img/*.webp + build.json（长图高度等），并把封面 / 结尾字标拼成内联 SVG。"""
import json, os, re
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageFilter
Image.MAX_IMAGE_PIXELS = None
OUT = 'site/img'

def op(n): return Image.open(f'dl/{n}.png')
def save(im, name, q=80):
    im.save(f'{OUT}/{name}.webp', 'WEBP', quality=q, method=6)
    return name, im.width, im.height

# ---------- 长图：名称 → (切片, 输出宽度) ----------
D11 = '1b20155823fafa5e a77ccdb2bcc22efd fd60e1d9f57d3f64 a75d860ef70a50cb e9743ee240409881 b16fa45a0b5965c2 2c6bbd88936791b1'
PAGES = {
 'ua-old': ('49e1bc318388eb45 517e499c6add34ba ad025bc49958857c 2bd85e27f79c4207 0c0ad8baa478317d 9a3bea37afc58be3', 1080),
 'ua-new': ('678ad77e7ad41a81 73e8a0a38f8ae177 513a4ac1159d4f36 c0fcc7344533e03d 91fcc2b240491b7d 64cf399edbe0f332 a0492fefadf3ce49 a1b82c2d49cb26f4', 1080),
 'ua-618': ('1423479dfc62cf81 985a86ade44abbcb 9251ba9c3c345e75 21720e12e6dff4ae 4c1aef949ef2c059 b4a701f15f4638ce 08f2de50245becdc 10ca898103ec4f0b', 750),
 'ua-ip': ('943305f905bbb230 9eadf9a1f67a8305 f41c2803bb06091b 17839aa2e12b4f99 ebe7ff537f3786b9 301914825b19f622 9ca36bc5d5a65eab 150bfba32e7f21e7', 750),
 'ugg-d11': (D11, 750),
 'ugg-51': ('418d4bfebda09c91 6c3f82f4236b8bde 9914fd290d724507 3a7ee1e3312ae240 4b69bb5ffc016e58', 750),
 'ugg-day': ('d56d3cab9a8b1ccd 5059acc523d989e7 fa3fbb505a58710c 80415725987776f4 1cb90903ca493040 0c32d7208c7649e8', 750),
}
# 右侧五栏：设计稿里每栏是同一张长图的一段，(该段按多宽排, 五个起点)
COLS = {
 'ua-618': (206, (0, 716, 1530, 2027, 3134)), 'ua-ip': (205, (0, 688, 1470, 2138, 3039)),
 'ua-new': (205, (0, 618, 1319, 1864, 2993)), 'ugg-d11': (206, (1, 532.5, 937.3, 1718.4, 2402.7)),
 'ugg-51': (206, (0, 584, 1227, 1789, 2350)), 'ugg-day': (204, (0, 662, 1213, 1878, 2654)),
}

def page(name):
    ids, w = PAGES[name]
    ims = [op(i).convert('RGB') for i in ids.split()]
    if name == 'ugg-d11':   # 设计稿把第 2 片中间一段（59.18～106.3，按 206 宽计）剪掉了
        a, k = ims[1], 1260 / 206
        y1, y2 = round(59.184 * k), round(106.3 * k)
        b = Image.new('RGB', (1260, a.height - (y2 - y1)))
        b.paste(a.crop((0, 0, 1260, y1)), (0, 0)); b.paste(a.crop((0, y2, 1260, a.height)), (0, y1))
        ims[1] = b
    W = ims[0].width
    full = Image.new('RGB', (W, sum(i.height for i in ims)))
    y = 0
    for i in ims: full.paste(i, (0, y)); y += i.height
    H = round(full.height * w / W)
    small = full.resize((w, H), Image.LANCZOS)
    strips, y, n = [], 0, 0
    while y < H:
        h = min(1600, H - y); n += 1
        strips.append(save(small.crop((0, y, w, y + h)), f'{name}-{n}', 78)); y += h
    if name in COLS:
        cw, tops = COLS[name]; k = W / cw
        for c, t in enumerate(tops, 1):
            top = round(t * k); hh = round(843 * k)
            save(full.crop((0, top, W, min(top + hh, full.height))).resize((440, round(440 * min(hh, full.height - top) / W)), Image.LANCZOS), f'{name}-c{c}', 80)
    return name, {'w': w, 'h': H, 'strips': strips}

# ---------- 首屏大图：底图 + 左侧正片叠底的渐变压暗，裁到画板可见范围 ----------
def hero(a):
    name, bg, size, pos, svg, mask, msize = a
    im = op(bg).convert('RGB').resize(size, Image.LANCZOS).crop((-pos[0], -pos[1], -pos[0] + 1922, -pos[1] + 1082))
    s = open(f'dl/{svg}.svg').read()
    c = re.search(r'<path[^>]*fill="#(\w{6})"', s)[1]; o = float((re.search(r'opacity="([\d.]+)"', s) or [0, 1])[1])
    c = [int(c[i:i + 2], 16) for i in (0, 2, 4)]
    m = op(mask).getchannel('A').resize(msize, Image.LANCZOS).crop((284, 130, 284 + 1922, 130 + 1082)).point(lambda v: int(v * o))
    mul = Image.merge('RGB', [ch.point(lambda v, k=k: v * k // 255) for ch, k in zip(im.split(), c)])
    return save(Image.composite(mul, im, m), name, 90) + (c, o)

# ---------- 手机版首屏大图：原图 1:1 取 1170 宽（390 宽的 3 倍屏刚好不放大），上下延伸 ----------
# (名, 原图, 取景左边, 上延伸, 下延伸, 上取色块, 下取色块)：取色块选没有人和鞋的天空 / 草地 / 毯子，拉开再模糊；
# 不要用镜像，会映出倒着的脚和手指。取景避开 UA 原图右下角的水印（x ≥ 2160）
HERO_M = [('hero-ua-m', 'd2bd9f40bde81ae0', 990, 700, 1000, (990, 10, 2160, 110), (250, 1060, 1040, 1240)),
          ('hero-ugg-m', '2936225b05f3b0e5', 885, 600, 700, (885, 40, 2055, 120), (885, 1500, 2055, 1740))]
def hero_m(a):
    name, src, x, up, dn, top, bot = a
    im = op(src).convert('RGB'); h = im.height; H = up + h + dn
    ext = Image.new('RGB', (1170, H))
    ext.paste(im.crop(top).resize((1170, up + 200), Image.BICUBIC), (0, 0))
    ext.paste(im.crop(bot).resize((1170, H - up - 200), Image.BICUBIC), (0, up + 200))
    ext = ext.filter(ImageFilter.GaussianBlur(60))
    col = Image.new('L', (1, h), 255)                  # 照片上沿 130、下沿 170 像素淡入延伸部分，其余一点不动
    for y in range(h): col.putpixel((0, y), min(255, y * 255 // 130, (h - 1 - y) * 255 // 170))
    ext.paste(im.crop((x, 0, x + 1170, h)), (0, up), col.resize((1170, h)))
    return save(ext, name, 88)

# ---------- 小图：(名, 原图, 框宽高, 图宽高%, 左上%) 按设计稿取景，2 倍输出 ----------
P = lambda b, w, h, l, t: (b[0] * w / 100, b[1] * h / 100, b[0] * l / 100, b[1] * t / 100)
CROPS = [
 ('ai-1a', '2936225b05f3b0e5', (256, 268), P((256, 268), 312.5, 168.07, -109.06, -25.04)),
 ('ai-1b', '2936225b05f3b0e5', (256, 141), P((256, 141), 105.26, 107.53, -2.63, -3.76)),
 ('ai-2a', '89fdbd44fa64fd17', (256, 268), P((256, 268), 136.05, 194.93, -19.05, -20.27)),
 ('ai-2b', '495ea3ccacfc6845', (256, 268), P((256, 268), 121.95, 174.83, -10.98, -16.61)),
 ('ai-3a', '542aaaea970fbca2', (256, 268), (256, 812, 0, -195)),
 ('ai-3b', 'fa3fbb505a58710c', (256, 268), (256, 812, 0, -132)),
 ('ai-5', 'd56d3cab9a8b1ccd', (111, 354), (111, 354, 0, 0)),
 ('kv-apple', '027685178cd3ed80', (574, 876), (579, 880, -2, -3)), ('kv-tempo', 'bc49ccf121e1bf31', (574, 876), (585, 879, -5, -1)),
 ('kv-lego', 'cf73feb3a5a359e4', (574, 876), (584, 876, -5, 0)), ('kv-starbucks', '89fdbd44fa64fd17', (574, 876), (583, 875, -4, 0)),
 ('kv-versace', 'b62d1665d1dd4284', (574, 876), (584, 877, -5, 0)), ('kv-bose', '495ea3ccacfc6845', (574, 876), (584, 877, -5, 0)),
 ('qr', 'c3211c700ee7ef93', (160, 161), (209, 285, -25, -71)),
]
def crop(a):
    name, src, (bw, bh), (w, h, l, t) = a
    im = op(src); im = im.convert('RGBA' if im.mode == 'RGBA' else 'RGB')
    if im.mode == 'RGBA':
        bg = Image.new('RGBA', im.size, '#f8f8f8'); bg.alpha_composite(im); im = bg.convert('RGB')
    kx, ky = im.width / w, im.height / h
    s = 4 if name == 'qr' else 2
    s = min(s, max(1, kx))
    im = im.resize((round(bw * s), round(bh * s)), Image.LANCZOS, box=(max(0, -l * kx), max(0, -t * ky), min(im.width, (bw - l) * kx), min(im.height, (bh - t) * ky)))
    if name == 'qr':
        im.save(f'{OUT}/qr.webp', 'WEBP', lossless=True); return name, im.width, im.height
    return save(im, name, 82)

PLAIN = [('frame', '7f6d654b56dfece7', 798), ('ua-logo', '197cecf586882479', 0), ('ugg-logo', '577191a9b8b1d346', 0), ('face', '7d4d31e3f7af7a15', 437),
 ('spec-1', 'ba6e79df0a093571', 735), ('spec-2', '67bd8db9522f772f', 666), ('spec-3', '9ab291b0cebe97c2', 596), ('spec-4', 'a3fc1d4f7402aa9f', 574), ('spec-5', '7ba0d338e7480d36', 457)]
def plain(a):
    name, src, w = a; im = op(src).convert('RGBA')
    if not w:   # 品牌标：框内 object-cover，裁中间一条
        bw, bh = (122, 84) if name == 'ua-logo' else (145, 66)
        h = round(im.width * bh / bw); t = (im.height - h) // 2
        im = im.crop((0, t, im.width, t + h)); w = bw * 3
    return save(im.resize((w, round(im.height * w / im.width)), Image.LANCZOS), name, 86)

# ---------- 字标：各子图层导出的 SVG 去掉画布底、混合模式后按坐标拼起来，每件一个 <g> 供动效用 ----------
def part(f, pre):
    s = open(f, encoding='utf-8').read()
    body = s[s.index('>') + 1:s.rindex('</svg>')]
    body = re.sub(r'<rect width="\d+" height="\d+" fill="#E5E5E5"/>', '', body, count=1)
    body = re.sub(r' clip-path="url\(#clip\w+\)"| style="mix-blend-mode:plus-darker"', '', body)
    body = re.sub(r'<clipPath.*?</clipPath>', '', body, flags=re.S)
    keep = set(re.findall(r'(?:url\(#|href="#)(\w+)', body))
    body = re.sub(r' id="([^"]*)"', lambda m: f' id="{pre}{m[1]}"' if m[1] in keep else '', body)
    return re.sub(r'(url\(#|href="#)', rf'\g<1>{pre}', body).replace('\n', '')

def logos():
    bg = re.search(r'<path id="2026" (d="[^"]+" fill="#FEF2E0")', open('logo_cover.svg', encoding='utf-8').read())[1]
    g = lambda c, x, y, b: f'<g transform="translate({x} {y})"><g class="{c}">{b}</g></g>'
    line = lambda c, x, y: f'<path class="{c}" d="M{x+1.5} {y+231.99}L{x+231.5} {y+1.99}" pathLength="1" stroke="#F39400" stroke-width="2"/>'
    cover = (f'<svg class="mark" viewBox="0 0 1135 424" role="img" aria-label="2026 portfolio"><g class="m-bg"><path {bg}/></g>'
             + g('m-a', 234, -8, part('lc_port.svg', 'a')) + line('m-l1', 235, 0) + g('m-y', 128, 43, part('lc_2026.svg', 'b'))
             + g('m-b', 299, 123, part('lc_folio.svg', 'c')) + g('m-h', 741, 256, part('lc_hi.svg', 'd')) + line('m-l2', 711, 189) + '</svg>')
    s = part('logo_end.svg', 'e').replace('&#194;&#183;', '·')
    # 结尾是一个文件：按出现顺序给六组加类名
    t = open('logo_end.svg', encoding='utf-8').read()
    return cover, s

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    with ProcessPoolExecutor(8) as ex:
        pages = ex.map(page, PAGES)
        heroes = ex.map(hero, [
          ('hero-ua', 'd2bd9f40bde81ae0', (2385, 1247), (-99, -82), 'f86d00a98581f334', '8289831d07c39133', (2162, 1323)),
          ('hero-ugg', '2936225b05f3b0e5', (3122, 1759), (-132, -170), '7bdb56479f1fd17f', '6f717e8187f20c91', (2162, 1324))])
        hm = ex.map(hero_m, HERO_M); crops = ex.map(crop, CROPS); plains = ex.map(plain, PLAIN)
        data = {'pages': dict(pages), 'img': {}}
        for r in list(heroes) + list(hm) + list(crops) + list(plains): data['img'][r[0]] = r[1:3]; print(r)
    c, e = logos()
    open('mark_cover.svg', 'w').write(c); open('mark_end_raw.svg', 'w').write(e)
    json.dump(data, open('build.json', 'w'), indent=1)
    print({k: (v['w'], v['h'], len(v['strips'])) for k, v in data['pages'].items()})
    print('总大小 MB', round(sum(os.path.getsize(f'{OUT}/{f}') for f in os.listdir(OUT)) / 1e6, 1))

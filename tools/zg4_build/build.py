"""/zg4 页面生成：python build.py <zg3 目录> <zg4 目录>。先跑 assets.py。
新稿与 /zg3 只有三处不同（逐屏比对过）：封面改成陶土海报、AI 工作流换了版式、封底二维码换成黑色；其余 16 屏直接取 zg3 的生成结果。
样式源里 12u = 设计稿 12px。文案都来自 zg3，没有新增用字，字体子集原样复用，只加了 src/lat-600.woff2（font.py 生成）。"""
import hashlib, os, re, shutil, sys
from PIL import Image
Z3, OUT = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
rd = lambda p: open(p, encoding='utf-8').read()
H = lambda p: hashlib.sha1(open(p, 'rb').read()).hexdigest()[:8]
os.makedirs(f'{OUT}/img', exist_ok=True); os.makedirs(f'{OUT}/font', exist_ok=True)
NEW = {'cover-ugg', 'cover-ua', 'cover-winter', 'ai-1a', 'ai-1b', 'ai-2a', 'ai-2b', 'ai-3a', 'ai-3b', 'ai-5', 'qr'}
def one(pat, rep, s, flags=re.S):
    r, n = re.subn(pat, lambda m: rep(m) if callable(rep) else rep, s, flags=flags); assert n == 1, (n, pat); return r
def img(n, alt, cls=''):
    w, h = Image.open(f'{OUT}/img/{n}.webp').size
    return f'<img src="zg4/img/{n}.webp" width="{w}" height="{h}" alt="{alt}"' + (f' class="{cls}"' if cls else '') + ' decoding="async">'
html = rd(f'{Z3}/index.html')
html = re.sub(r'\?v=\w{8}', '', html).replace('zg3/', 'zg4/').replace('zg4/zg3.', 'zg4/zg4.')

# 封面：大字用轮廓图，三张照片叠在大字上
html = one(r'<p class="pf">Portfolio</p>', '<img src="zg4/img/word.svg" width="1760" height="316" alt="Portfolio" class="pf" decoding="async">', html)
html = one(r'<figure class="f1">.*?</figure><figure class="f2">.*?</figure>', '', html)
c = re.search(r'<section class="sl k-cover".*?</section>', html, re.S)[0]
pf = re.search(r'<img [^>]*class="pf"[^>]*>', c)[0]
c2 = c.replace(pf, '').replace('<h1>', pf + '<div class="cv">' + img('cover-ugg', 'UGG 品牌摄影', 'a') + img('cover-ua', 'Under Armour 品牌摄影', 'b') + img('cover-winter', 'UGG 冬季主视觉', 'c') + '</div><h1>')
html = html.replace(c, c2)

# AI 工作流：文案不动，重排结构
a = re.search(r'<section class="sl k-ai".*?</section>', html, re.S)[0]; b = a
b = one(r'<p class="eye rv">(.*?)</p>', lambda m: f'<p class="tag rv">{m[1]}</p>', b)
def card(m):
    n, big, delay, s = m[1], ' big' if 'big' in m[2] else '', m[3], m[4]
    h4 = re.search(r'<h4>.*?</h4>', s)[0]; ul = re.search(r'<ul>.*?</ul>', s, re.S)[0]
    tx = ''.join(re.search(rf'<p class="{k}">.*?</p>', s, re.S)[0] for k in ('q', 'tx', 'or'))
    md = re.search(r'<div class="media">.*</div>', s, re.S)[0]
    md = re.sub(r'(<figure class="[^"]*">)(.*?)(<figcaption>)', r'\1<div class="shot">\2</div>\3', md, flags=re.S).replace(' class=""', '')
    num = re.search(r'<span>(\d+)</span>', h4)[1]
    d = {'01': 0, '02': 0, '03': 110, '04': 0, '05': 110}[num]
    if num == '01': return f'<article class="ab w up" style="--d:{d}ms"><div class="txt">{h4}{tx}{ul}</div>{md}</article>'
    return f'<article class="ab{big} up" style="--d:{d}ms">{md}<div class="hh">{h4}{ul}</div>{tx}</article>'
b, n = re.subn(r'<article( )class="(ab[^"]*)" style="--d:(\d+)ms">(.*?)</article>', card, b, flags=re.S); assert n == 5, n
b = one(r'<div class="flow-h cmp-h">(.*?<p class="note rv">.*?</p>)', lambda m: f'<div class="cmp up"><div class="flow-h">{m[1]}</div>', b)
b = one(r'<p class="slogan rv">', '<p class="slogan up">', b)
html = html.replace(a, b)

# 尺寸随新图更新
def size(m):
    if m[1] not in NEW: return m[0]
    w, h = Image.open(f'{OUT}/img/{m[1]}.webp').size
    return f'<img src="zg4/img/{m[1]}.webp" width="{w}" height="{h}"'
html = re.sub(r'<img src="zg4/img/([\w-]+)\.webp" width="\d+" height="\d+"', size, html)

# 样式
css = rd(f'{Z3}/zg3.css'); src = lambda n: rd(f'{HERE}/src/{n}.css')
css = one(r'/\* -+ 封面：静止 -+ \*/.*?(?=/\* -+ 履历)', lambda m: src('cover'), css)
css = one(r'/\* -+ AI 工作流.*?(?=/\* -+ 章节封面)', lambda m: src('ai'), css)
css = one(r'\nh1,\.pf,\.ld,\.idx,\.f1,\.f2\{position:static.*?(?=\n\.me,\.adv)', lambda m: '\n' + src('cover-m').rstrip(), css)
css = one(r'\n\.wrap\{width:auto;.*?\n\.k-ai \.wrap\{padding-bottom:0\}', lambda m: '\n' + src('ai-m').rstrip(), css)
css = one(r'\.qr\{position:absolute;left:[^}]*\}', '.qr{position:absolute;left:559u;top:190u;width:170u;height:206u}', css.replace('.qr{left:auto', '.QR{left:auto')).replace('.QR{', '.qr{').replace('bottom:0.52rem;height:1.9rem', 'bottom:0.52rem;width:1.57rem;height:1.9rem')
css = one(r'\.media img,', '.shot,.shot>img,', css)
css = re.sub(r'(?<![\w#.])(-?\d*\.?\d+)u\b', lambda m: f'{float(m[1]) / 100:.5f}'.rstrip('0').rstrip('.') + 'rem', css)
css = css.replace('/zg3', '/zg4').replace('zg3.js', 'zg4.js')
js = rd(f'{Z3}/zg3.js').replace('/zg3', '/zg4')
assert 'zg3' not in html + css + js

# 复制 zg3 的字体和沿用的图，再写版本号
names = set(re.findall(r'zg4/img/([\w.-]+)', html))
for n in names:
    if n.rsplit('.', 1)[0] not in NEW | {'word'}: shutil.copyfile(f'{Z3}/img/{n}', f'{OUT}/img/{n}')
for n in os.listdir(f'{Z3}/font'): shutil.copyfile(f'{Z3}/font/{n}', f'{OUT}/font/{n}')
shutil.copyfile(f'{HERE}/src/lat-600.woff2', f'{OUT}/font/lat-600.woff2')
for n in set(os.listdir(f'{OUT}/img')) - names: os.remove(f'{OUT}/img/{n}'); print('清掉没用到的', n)
css = re.sub(r'url\(font/([\w.-]+?)(?:\?v=\w+)?\)', lambda m: f'url(font/{m[1]}?v={H(OUT + "/font/" + m[1])})', css)
w = lambda n, s: open(f'{OUT}/{n}', 'w', encoding='utf-8', newline='\n').write(s)
w('zg4.css', css); w('zg4.js', js)
html = re.sub(r'(src|href)="zg4/([\w./-]+)"', lambda m: f'{m[1]}="zg4/{m[2]}?v={H(OUT + "/" + m[2])}"', html)
w('index.html', html)
print('屏数', html.count('<section class="sl'), '图片', len(names), '共', sum(os.path.getsize(f'{OUT}/img/{n}') for n in names) // 1024, 'KB')

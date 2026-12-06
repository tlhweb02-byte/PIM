# 生成 /zg 最终页面：build/full.html + units.json → site/index.html（图片换成 WebP，挂上动效钩子）
import json, os, re, shutil, hashlib
from lxml import html as LH, etree

SITE = 'site'
KIND = {}
for n in ['01']: KIND[n] = 'cover'
KIND['02'] = 'profile'; KIND['03'] = 'catalog'; KIND['23'] = 'banner'; KIND['24'] = 'end'
for n in ['04', '11', '14', '20']: KIND[n] = 'chapter'
for n in ['05', '15']: KIND[n] = 'overview'
for n in ['06', '07', '08', '09', '10', '16', '17', '18', '19']: KIND[n] = 'store'
for n in ['12', '13', '21', '22']: KIND[n] = 'kv'
PIN = {'chapter': 90, 'store': 150, 'overview': 70}   # 钉住时多出来的滚动距离（vh）
TITLE = {  # 章节名（底部进度条悬停提示 / 键盘导航用）
 '01': '封面', '02': '个人履历', '03': '作品目录', '04': 'UGG 店铺首页', '05': 'UGG 品牌概览', '06': 'UGG 618',
 '07': 'UGG 双 11', '08': 'UGG 五一', '09': 'UGG PLUS DAY', '10': 'UGG 日销首页', '11': 'UGG 活动主视觉',
 '12': 'UGG IP 主视觉 · 场景篇', '13': 'UGG IP 主视觉 · 鞋款篇', '14': 'New Balance 店铺首页', '15': 'New Balance 品牌概览',
 '16': 'New Balance 618', '17': 'New Balance 会员日', '18': 'New Balance 礼遇季', '19': 'New Balance 日销首页',
 '20': 'New Balance 活动与投放', '21': 'New Balance 主视觉 · 产品篇', '22': 'New Balance 主视觉 · 人物篇',
 '23': '品销宝与 Banner', '24': '联系方式'}

def px(st, k):
    m = re.search(rf'(?:^|;){k}:(-?[\d.]+)px', st or '')
    return float(m.group(1)) if m else None

def addc(el, *c):
    el.set('class', ' '.join(filter(None, [el.get('class', '')] + list(c))).strip())

def sty(el, extra):
    el.set('style', (el.get('style', '') + ';' + extra).strip(';'))

def short(path):
    return hashlib.sha1(open(path, 'rb').read()).hexdigest()[:8]

def has_text(el):
    return any((t or '').strip() for t in el.itertext())

shutil.rmtree(SITE, ignore_errors=True)
os.makedirs(f'{SITE}/img'); os.makedirs(f'{SITE}/svg')
units = {u['node']: u for u in json.load(open('build/units.json'))}
doc = LH.fromstring(open('build/full.html', encoding='utf-8').read())
stages = doc.xpath('//div[contains(@class,"stage")]')
svgmap = {}
sections = []

for st in stages:
    n = st.get('data-n'); kind = KIND[n]
    eager = n in ('01', '02')
    bg = re.search(r'background:([^;]+)', st.get('style')).group(1)
    st.set('style', 'background:' + bg)
    st.set('class', 'stage')
    del st.attrib['data-n']
    # 1) 图层组换成 WebP
    targets = [el for el in st.iter() if isinstance(el.tag, str) and el.get('data-node-id') in units]
    for el in targets:
        u = units[el.get('data-node-id')]
        src = f'build/img/{u["id"]}.webp'
        name = f'{u["id"]}.webp'
        shutil.copy(src, f'{SITE}/img/{name}')
        v = short(src)
        for c in list(el): el.remove(c)
        img = etree.SubElement(el, 'img')
        img.set('src', f'zg/img/{name}?v={v}'); img.set('alt', u['name'].split(' · ')[0])
        img.set('width', str(u['w'] // 2)); img.set('height', str(u['h'] // 2))
        img.set('decoding', 'async')
        if not eager: img.set('loading', 'lazy')
        if u['type'] == 'screen':
            L = u['layer']
            img.set('class', 'scr')
            img.set('style', f'left:{L["left"]};top:{L["top"]};width:{L["width"]};height:{L["height"]}')
            sh = float(L['height'][:-2]) - px(el.get('style'), 'height')
            sty(el, f'--sh:{max(0, sh):.0f}')
            addc(el, 'screen')
        else:
            img.set('class', 'fill')
        el.set('data-u', u['type'])
    # 2) SVG 小图去重
    for img in st.iter('img'):
        s = img.get('src')
        if s.startswith('../dl/') and s.endswith('.svg'):
            p = s[3:]
            h = short(p)
            if h not in svgmap:
                shutil.copy(p, f'{SITE}/svg/{h}.svg'); svgmap[h] = 1
            img.set('src', f'zg/svg/{h}.svg'); img.set('alt', '')
    # 3) 按图层名 / 结构挂动效钩子
    rv = []
    ring = pop = floor = card = 0
    for c in list(st):
        name = c.get('data-name', '')
        w, h = px(c.get('style'), 'width'), px(c.get('style'), 'height')
        if name == '章节圆环':
            addc(c, 'ring'); sty(c, f'--i:{ring}'); ring += 1
        elif name == '首页楼层展示':
            addc(c, 'panel')
            fi = 0
            for f in c:
                if f.get('data-u'): addc(f, 'floor'); sty(f, f'--i:{fi}'); fi += 1
        elif name == '首屏样机底板':
            addc(c, 'base')
        elif name == '手机外框' or 'screen' in c.get('class', ''):
            addc(c, 'phone')
        elif name == '主视觉底卡':
            addc(c, 'pop', 'under'); sty(c, f'--i:{pop}')
        elif '品牌标识' in name:
            addc(c, 'logo')
        elif kind in ('kv', 'chapter', 'banner') and c.get('data-u'):
            addc(c, 'pop'); sty(c, f'--i:{pop};--dir:{1 if pop % 2 else -1}'); pop += 1
        elif '品牌摄影' in name and c.get('data-u'):
            addc(c, 'photo')
        elif name == '圆形' and w and w >= 100:
            addc(c, 'disc' if w > 200 else 'bub')
        elif kind in ('catalog',) and has_text(c) and c.xpath('.//img'):
            addc(c, 'card'); sty(c, f'--i:{card}'); card += 1
            for s in c.xpath('.//*[contains(@class,"screen")]'): addc(s, 'hover')
        elif name == '张歌 · 联系方式':
            addc(c, 'card'); sty(c, '--i:0')
        elif c.get('data-u') and name == '张歌 · 肖像':
            addc(c, 'portrait')
        elif not len(c) and h is not None and h <= 2:
            addc(c, 'rule'); rv.append(c)
        elif c.tag == 'div' and len(c) >= 2 and all(x.tag == 'p' for x in c) and has_text(c):
            for x in c: rv.append(x); x.set('data-top', str((px(c.get('style'), 'top') or 0) + len(rv)))
        elif name.startswith('↗') or (c.tag == 'p' and c.text and c.text.strip() == '↗'):
            addc(c, 'arrow')
        else:
            rv.append(c)
    # 依次出现：按纵坐标排序
    def top(e):
        t = e.get('data-top')
        return float(t) if t else (px(e.get('style'), 'top') or 0)
    for i, e in enumerate(sorted(rv, key=lambda e: (top(e), px(e.get('style'), 'left') or 0))):
        if 'rule' not in e.get('class', ''): addc(e, 'rv')
        sty(e, f'--d:{min(i, 14) * 55}ms')
        e.attrib.pop('data-top', None)
    # 数字滚动：x 万+ / x 亿+
    for p in st.iter('p'):
        if re.search(r'\d[\d.]*\s*(万|亿)\+', ''.join(p.itertext())): addc(p, 'num')
    for el in st.iter():
        if isinstance(el.tag, str):
            for a in ('data-node-id', 'data-name', 'data-u'): el.attrib.pop(a, None)
    pin = PIN.get(kind)
    attrs = f' data-pin style="--pin:{pin}vh;background:{bg}"' if pin else f' style="background:{bg}"'
    sections.append(f'<section class="sl k-{kind}" id="p{n}" data-t="{TITLE[n]}" aria-label="{n} {TITLE[n]}"{attrs}>'
                    f'<div class="pin">{etree.tostring(st, encoding="unicode", method="html")}</div></section>')

open('build/sections.html', 'w', encoding='utf-8').write('\n'.join(sections))
print('sections', len(sections), 'svg', len(svgmap))

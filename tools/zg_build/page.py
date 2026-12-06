# 拼出 site/index.html，按页面实际用字做字体子集，给 css/js/字体加内容哈希版本号
import hashlib, os, re, shutil, html
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools import subset

SITE = 'site'
H = lambda p: hashlib.sha1(open(p, 'rb').read()).hexdigest()[:8]
sections = open('build/sections.html', encoding='utf-8').read()

TPL = '''<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="robots" content="noindex,nofollow">
<title>张歌 · 电商视觉设计作品集</title>
<meta name="description" content="张歌 2021—2026 电商视觉设计作品集：UGG、New Balance 京东旗舰店首页、大促活动页与活动主视觉。">
<meta name="theme-color" content="#faf9f5">
<link rel="preload" href="zg/font/serif-500.woff2?v=__serif-500__" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="zg/font/sans-400.woff2?v=__sans-400__" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="zg/zg.css?v=__css__">
</head>
<body>
<div class="bar" aria-hidden="true"><i></i></div>
<main>
__sections__
</main>
<script src="zg/zg.js?v=__js__" defer></script>
</body>
</html>
'''

# 页面用到的全部字符（各字体共用一份字表，拉丁字体里没有的汉字会被自动跳过）
text = html.unescape(re.sub(r'<[^>]+>', ' ', sections)) + TPL
chars = ''.join(sorted(set(text) | set('0123456789.+万亿 ')))
os.makedirs(f'{SITE}/font', exist_ok=True)
FONTS = [  # 输出名, 源文件, 轴设置
 ('serif-500', 'NotoSerifSC.ttf', {'wght': 500}), ('serif-600', 'NotoSerifSC.ttf', {'wght': 600}),
 ('sans-400', 'NotoSansSC.ttf', {'wght': 400}), ('sans-500', 'NotoSansSC.ttf', {'wght': 500}),
 ('inter-400', 'Inter.ttf', {'wght': 400, 'opsz': 24}), ('inter-500', 'Inter.ttf', {'wght': 500, 'opsz': 24}),
 ('inter-600', 'Inter.ttf', {'wght': 600, 'opsz': 24}),
 ('mont-400', 'Montserrat.ttf', {'wght': 400}),
 ('inst-400i', 'InstrumentSerif-Italic.ttf', None),
 ('sserif-400', 'SourceSerif4.ttf', {'wght': 400, 'opsz': 60}), ('sserif-500', 'SourceSerif4.ttf', {'wght': 500, 'opsz': 36}),
]
ver = {}
for out, src, axes in FONTS:
    f = TTFont(f'fontsrc/{src}')
    if axes: f = instancer.instantiateVariableFont(f, axes)
    opt = subset.Options(); opt.flavor = 'woff2'; opt.layout_features = ['*']; opt.name_IDs = ['*']; opt.notdef_outline = True
    s = subset.Subsetter(opt); s.populate(text=chars); s.subset(f)
    p = f'{SITE}/font/{out}.woff2'
    f.flavor = 'woff2'; f.save(p)
    ver[out] = H(p)
    print(out, os.path.getsize(p) // 1024, 'KB')
open(f'{SITE}/font/OFL.txt', 'w').write(
 '本目录字体均为 SIL Open Font License 1.1 授权的开源字体子集（只含本页用字）：\n'
 'Noto Serif SC、Noto Sans SC（Google / Adobe）、Inter（Rasmus Andersson）、Montserrat（Julieta Ulanovsky，代替设计稿里的 Gotham）、\n'
 'Instrument Serif（Instrument）、Source Serif 4（Adobe）。许可证全文：https://openfontlicense.org/open-font-license-official-text/\n')

css = open('site_src/zg.css', encoding='utf-8').read()
for k, v in ver.items(): css = css.replace(f'__{k}__', v)
open(f'{SITE}/zg.css', 'w', encoding='utf-8').write(css)
shutil.copy('site_src/zg.js', f'{SITE}/zg.js')
page = TPL.replace('__sections__', sections).replace('__css__', H(f'{SITE}/zg.css')).replace('__js__', H(f'{SITE}/zg.js'))
for k, v in ver.items(): page = page.replace(f'__{k}__', v)
assert '__' not in page.replace('__sections__', ''), re.findall(r'__\w+__', page)
open(f'{SITE}/index.html', 'w', encoding='utf-8').write(page)
print('index', len(page) // 1024, 'KB')

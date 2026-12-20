"""/zg3 页面生成：文案 + build.json → site/index.html、zg3.css、zg3.js、字体子集。样式源里 12u = 设计稿 12px。
AI 工作流版块的文案与 /zg2 完全相同，结构和样式取自 zg2，只换配色（见 ai_css）。"""
import hashlib, html, json, os, re
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
SITE, Z2 = 'site', '../zg2'
B = json.load(open('build.json'))
H = lambda p: hashlib.sha1(open(p, 'rb').read()).hexdigest()[:8]
def img(n, alt='', cls='', size=None, eager=False):
    w, h = size or B['img'][n]
    return (f'<img src="zg3/img/{n}.webp?v={H(f"{SITE}/img/{n}.webp")}" width="{w}" height="{h}" alt="{html.escape(alt)}"' + (f' class="{cls}"' if cls else '') + ('' if eager else ' loading="lazy"') + ' decoding="async">')
sl = lambda s: s.replace(' / ', '&nbsp; / &nbsp;')
o = lambda s: f'<em>{s}</em>'
N, S = 19, []
def foot(label):
    n = len(S) + 1
    return f'<footer class="ft"><span>{sl(label)}</span><button class="pg" type="button" aria-haspopup="dialog" aria-label="第 {n} 屏，共 {N} 屏，打开章节目录">{n:02d}&nbsp; / &nbsp;{N}</button></footer>'
def sec(kind, sid, title, body, label, pin=0, tall=False):
    a = f' data-pin style="--pin:{pin}svh"' if pin else ''
    inner = body + foot(label) if tall else f'<div class="stage">{body}{foot(label)}</div>'
    S.append(f'<section class="sl k-{kind}" id="{sid}" data-t="{title}" aria-label="{title}"{a}><div class="pin">{inner}</div></section>')
def hd(tag, t, sub): return f'<header class="hd"><p class="tag rv">{sl(tag)}</p><h2 class="ln"><span>{t}</span></h2><p class="sub rv" style="--d:160ms">{sub}</p></header>'

# 01 封面：静止
sec('cover', 'cover', '封面', f'''<p class="c1">E-COMMERCE VISUAL DESIGN</p><p class="c2">2026</p><h1>电商视觉<br>设计作品集<i class="sf">.</i></h1><p class="pf">Portfolio</p>
<p class="ld">从 AI 辅助换品到京东旗舰店改版，展示 Under Armour <br>与 UGG 的日销首页、活动页面及主视觉设计。</p>
<ol class="idx"><li><i>01</i>日销改版</li><li><i>02</i>活动首页</li><li><i>03</i>活动主视觉</li></ol>
<figure class="f1">{img('cover-ugg', 'UGG 品牌摄影', eager=True)}<figcaption>{sl('UGG / 品牌摄影')}</figcaption></figure><figure class="f2">{img('cover-ua', 'Under Armour 品牌摄影', eager=True)}<figcaption>{sl('UNDER ARMOUR / 品牌摄影')}</figcaption></figure>''', '张歌 / ZHANG GE')
# 02 履历
li = lambda a, d, st=50: ''.join(f'<li class="rv" style="--d:{d + i * st}ms">{x}</li>' for i, x in enumerate(a))
info = [('电话', '<a href="tel:15225068712">152 2506 8712</a>'), ('邮箱', '<a href="mailto:564411027@qq.com">564411027@qq.com</a>'), ('学历', '装饰艺术设计 · 大专')]
adv = ['熟悉淘宝、天猫、京东等平台规则，拥有 10 年电商工作经验。', f'熟练使用 {o("PS、AI、PR")} 和 {o("Figma")}，掌握电商动效、主图及短视频制作。', f'使用 {o("AI")} 辅助素材探索与创意构思，提高设计制作效率。',
       f'与运营及产品{o("团队协作")}，统筹大促节点、制作流程与交付。', '关注设计细节和落地质量，具备跨团队沟通和快速学习能力。']
jobs = [('2026.03 - 至今', '上海百秋尚美科技服务集团股份有限公司', '资深设计师', [f'负责 Under Armour 京东自营旗舰店{o("整体形象更新")}，促销活动页面创意设计。', f'对品牌形象{o("精准排版")}，根据活动节点变换界面风格，色彩及布局。', '产品主图制作，详情页设计，专题页设计及其他创意性设计。', '参与公司 BD 竞稿设计工作。']),
        ('2023.09 - 2026.01', '上海宝尊电子商务有限公司', '设计师', [f'负责 UGG 京东官方旗舰店{o("页面视觉设计")}，日常店铺素材设计制作。', f'负责{o("品牌视觉设计对接")}，根据需求参与设计创意构思，执行创意视觉与表达。', f'负责店铺页面整体{o("视觉更新")}，促销活动页面创意设计。',
          f'独立策划并完成专题页面设计，将{o("产品卖点与视觉相结合")}，引导用户消费。', '负责收集竟品页面及动效，分析整理，优化产品图片效果。'])]
sec('about', 'about', '个人履历', f'''<div class="me"><p class="who rv">{sl('ABOUT / 个人履历')}</p><h2 class="ln"><span>张歌</span></h2><p class="en rv" style="--d:120ms">Zhang Ge</p><p class="ro rv" style="--d:180ms">电商视觉设计师</p>
<dl>{''.join(f'<div class="rule" style="--d:{250 + i * 110}ms"><dt>{a}</dt><dd>{b}</dd></div>' for i, (a, b) in enumerate(info))}</dl></div>
<div class="adv up" style="--d:120ms"><h3>个人优势</h3><ul>{li(adv, 300)}</ul></div><div class="jobs"><h3 class="rv" style="--d:260ms">工作经历</h3>
{''.join(f'<article class="rule" style="--d:{340 + j * 180}ms"><time>{a}</time><div><h4>{b}<span>{c}</span></h4><ul>{li(d, 420 + j * 180)}</ul></div></article>' for j, (a, b, c, d) in enumerate(jobs))}</div>''', 'ABOUT / ZHANG GE')
# 03 AI 工作流（取自 zg2）
z2 = open(f'{Z2}/site/index.html', encoding='utf-8').read()
ai = re.search(r'<section class="sl k-ai".*?<div class="pin">(.*?)</div></section>', z2, re.S)[1]
ai = re.sub(r'<button class="burger".*?</button>', '', ai).replace('zg2/img/', 'zg3/img/')
assert 'burger' not in ai and ai.count('<article') == 5 and ai.rstrip().endswith('</div>')
sec('ai', 'ai', 'AI 辅助设计工作流', ai.rstrip()[:-6], 'JD.COM / AI WORKFLOW', tall=True)
S[-1] = S[-1].replace('</div></section>', '</div></div></section>')
# 04 / 11 / 16 章节封面
def chap(sid, part, en, mid, brand, t, sub, label):
    sec('chap', sid, f'{part} · {brand} {t}', f'<p class="pt rv">{part}</p><p class="er rv">{en}</p>{mid}<p class="bn ln"><span>{brand}</span></p><h2 class="ln" style="--d:90ms"><span>{t}</span></h2><p class="cs rv" style="--d:220ms">{sl(sub)}</p>', label, 70)
disc = lambda l, a, w: f'<div class="disc"></div><div class="dl" style="--w:{w}">{img(l, a)}</div>'
def over(sid, tag, lg, lw, ph, l1, l2, sub, nums, fans, label):
    k = ''.join(f'<div class="rv{" hot" if i == 2 else ""}" style="--d:{260 + i * 80}ms"><dt>{a}</dt><dd><span class="num">{b}</span> {c} <i class="sf">+</i></dd></div>' for i, (a, b, c) in enumerate(nums))
    sec('over', sid, f'{l1}{l2}', f'''<figure class="photo">{img(ph, l1 + '品牌摄影')}</figure><p class="tag rv">{sl(tag)}</p><div class="plate rv" style="--d:60ms;--w:{lw}">{img(lg, l1.split()[0] + ' 标志')}</div>
<h2><span class="ln" style="--d:100ms"><span>{l1}</span></span><span class="ln" style="--d:180ms"><span>{l2}</span></span></h2><p class="os rv" style="--d:220ms">{sl(sub)}</p><dl class="kpi">{k}</dl><p class="fans rv" style="--d:600ms">全网粉丝数&nbsp; {fans}</p>''', label, 60)
def home(sid, brand, t, sub, page):
    plain = re.sub('<[^>]+>', '', t)
    sec('home', sid, f'{brand} {plain}', hd(f'{"UNDER ARMOUR" if brand == "UA" else "UGG"} / STORE DESIGN', t, sub) + f'''<div class="pp"><div class="ph">{img(page + '-ph', f'{brand} {plain}，手机首屏')}</div></div>
<div class="cp"><div class="cols" tabindex="0" role="group" aria-label="{plain}完整页面分段">{''.join(f'<div class="col" style="--i:{i};--dir:{1 if i % 2 == 0 else -1}">{img(f"{page}-c{i + 1}")}</div>' for i in range(5))}</div></div>''', f'{"UNDER ARMOUR" if brand == "UA" else "UGG"} / FLAGSHIP STORE')
def kv(sid, t, sub, items):
    sec('kv', sid, re.sub('<[^>]+>', '', t), hd('UGG / KEY VISUALS', t, sub) + '<div class="kvs">' + ''.join(f'<figure style="--i:{i}"><div class="po">{img(n, "UGG × " + a + " 联名主视觉")}</div><figcaption>{a} 联名</figcaption></figure>' for i, (n, a) in enumerate(items)) + '</div>', 'UGG / KEY VISUALS')

chap('part1', 'Part 01', 'FLAGSHIP STORE<br>VISUAL DESIGN', disc('logo-ua', 'Under Armour 标志', 184), 'Under Armour', '京东旗舰店视觉设计', '店铺视觉 / 改版策略 / 活动首页', 'Under Armour / VISUAL DESIGN')
over('ua', 'Under Armour / JD.COM', 'logo-ua', 67, 'photo-ua', 'Under Armour', '京东自营旗舰店', '日销改版 / 活动首页', [('全年 GMV', 2, '亿'), ('全年 UV', 800, '万'), ('618 大促 GMV', 4500, '万'), ('双 11 大促 GMV', 3500, '万')], '891W+', 'Under Armour / BRAND OVERVIEW')
old = ['整体页面色彩比较杂', '版式比较单一', '未体现出品牌调性', '用户体验容易造成视觉疲劳']
new = ['大量运用品牌素材（整体页面风格统一）', '色彩运用黑色、白色、灰色（体现品牌调性）', '丰富每个板块形式，增加板块动效', '形成视觉冲击力，提升用户体验', '制定品牌视觉规范：字体大小、位置、距离等']
spec = [('spec-1', '首屏 KV 规范标注', 245.05), ('spec-2', '优惠券规范标注', 221.85), ('spec-3', '酷爽夏日楼层规范标注', 198.65), ('spec-4', '热销鞋楼层规范标注', 191.4), ('spec-5', '热销服楼层规范标注', 152.25)]
sec('redo', 'redo', '日销页面改版', hd('UNDER ARMOUR / REDESIGN', '日销页面改版', '围绕品牌一致性、内容层次和视觉规范，重新组织京东旗舰店的日销首页。')
    + f'<div class="two"><article class="up"><h3>改版前</h3><ul>{li(old, 250, 70)}</ul></article><article class="up" style="--d:120ms"><h3>改版后</h3><ul>{li(new, 370, 70)}</ul></article></div><h3 class="sp rv">视觉规范与模块标注</h3><div class="specs">'
    + ''.join(f'<div class="up" style="--w:{w};--d:{i * 80}ms">{img(n, a)}</div>' for i, (n, a, w) in enumerate(spec)) + '</div>', 'UNDER ARMOUR / DESIGN STRATEGY')
def strip(n, sw):
    p = B['pages'][n]
    return f'<div class="win"><div class="scr" style="--sw:{sw};--sh:{p["see"] + 31}">' + ''.join(img(s[0], size=(s[1], s[2])) for s in p['strips']) + '</div></div>'
sec('vs', 'versus', '首页改版对照', hd('UNDER ARMOUR / BEFORE &amp; AFTER', '首页改版对照', '左侧为改版前，右侧为改版后。两栏保留原稿的连续页面，便于逐段查看模块变化。')
    + f'<figure class="l"><figcaption>改版前</figcaption>{strip("ua-old", 718)}</figure><figure class="r"><figcaption>改版后</figcaption>{strip("ua-new", 719)}</figure>', 'UNDER ARMOUR / HOMEPAGE COMPARISON', 640)
home('ua-618', 'UA', '618 活动首页', '618 大促首屏与后续销售模块的完整设计展示。', 'ua-618')
home('ua-ip', 'UA', 'IP 活动首页', '以 IP 活动视觉连接首屏、内容模块与商品展示。', 'ua-ip')
home('ua-day', 'UA', '日销首页', '从首屏到商品分区，呈现日常店铺的完整浏览路径。', 'ua-day')
chap('part2', 'Part 02', 'FLAGSHIP STORE<br>VISUAL DESIGN', disc('logo-ugg', 'UGG 标志', 184), 'UGG', '京东旗舰店首页设计', '店铺视觉 / 活动首页 / 日销首页', 'UGG / VISUAL DESIGN')
over('ugg', 'UGG / JD.COM', 'logo-ugg', 69, 'photo-ugg', 'UGG 京东', '官方旗舰店', '首页设计 / 活动主视觉', [('全年 GMV', 1, '亿'), ('全年 UV', 500, '万'), ('618 大促 GMV', 700, '万'), ('双 11 大促 GMV', 5000, '万')], '742W+', 'UGG / BRAND OVERVIEW')
home('ugg-d11', 'UGG', 'D11 活动首页', '以暖棕色产品摄影串联主题首屏、主推单品与分类货品。', 'ugg-d11')
home('ugg-51', 'UGG', '五一活动首页', '用户外生活场景、活动利益点和商品陈列组织页面。', 'ugg-51')
home('ugg-day', 'UGG', '日销首页', '以品牌摄影和商品分区承接日常浏览。', 'ugg-day')
chap('part3', 'Part 03', 'CAMPAIGN KEY VISUALS', f'<div class="fan a">{img("kv-apple", "UGG × Apple Watch 联名主视觉")}</div><div class="fan b">{img("kv-bose", "UGG × BOSE 联名主视觉")}</div>', 'UGG', '品牌活动主视觉', '鞋款场景演绎 / 联名与礼赠', 'UGG / KEY VISUALS')
kv('kv-1', 'IP 活动主视觉', '用冬季场景、产品静物与联名创意呈现不同鞋款和主题。', [('kv-apple', 'Apple Watch'), ('kv-tempo', 'Tempo'), ('kv-lego', 'LEGO')])
kv('kv-2', 'IP 活动主视觉 · 联名与礼赠', '从户外穿搭到礼赠和联名场景，展示 UGG 的另一组活动主视觉。', [('kv-starbucks', 'STARBUCKS'), ('kv-versace', 'VERSACE'), ('kv-bose', 'BOSE')])
# 19 封底：静止
sec('end', 'end', '封底与联系', f'''<p class="c1">THE END</p><p class="th">THANKS<br>FOR<br>WATCHING</p><h2>谢谢观看<i class="sf">.</i></h2><div class="card"><h3>张歌<small>ZHANG GE</small></h3><dl><dt>电话</dt><dd><a href="tel:15225068712">152 2506 8712</a></dd><dt>邮箱</dt><dd><a href="mailto:564411027@qq.com">564411027@qq.com</a></dd></dl>{img('qr', '张歌的微信二维码', 'qr')}</div>''', 'ZHANG GE / E-COMMERCE DESIGN')
assert len(S) == N, len(S)

sections = '\n'.join(S)
toc = ''.join(f'<li><a href="#{i}"><i>{n:02d}</i>{t}</a></li>' for n, (i, t) in enumerate(re.findall(r'id="([\w-]+)" data-t="([^"]+)"', sections), 1))
TPL = f'''<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="robots" content="noindex,nofollow">
<title>张歌 · 电商视觉设计作品集 2026</title>
<meta name="description" content="张歌，电商视觉设计师。收录 AI 辅助换品工作流，以及 Under Armour、UGG 京东旗舰店的日销改版、活动首页与活动主视觉。">
<meta name="theme-color" content="#faf9f5">
<script>document.documentElement.className='js'</script>
<link rel="preload" href="zg3/font/han-700.woff2?v=__han-700__" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="zg3/font/lat-400.woff2?v=__lat-400__" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="zg3/zg3.css?v=__css__">
</head>
<body>
<div class="bar" aria-hidden="true"><i></i></div>
<main>
{sections}
</main>
<dialog class="toc" aria-label="章节目录"><form method="dialog"><button aria-label="关闭目录">关闭</button></form><ol>{toc}</ol></dialog>
<div class="veil" aria-hidden="true"></div>
<script src="zg3/zg3.js?v=__js__" defer></script>
</body>
</html>
'''
text = html.unescape(re.sub(r'<(script|style)[^>]*>.*?</\1>|<[^>]+>', ' ', TPL, flags=re.S))
LAT, BOLD = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 .+/%@&,·-', '电商视觉设计作品集'
key = hashlib.sha1((''.join(sorted(set(text))) + LAT + BOLD).encode()).hexdigest()
c = json.load(open('font.json')) if os.path.exists('font.json') else {}
ver = c.get('ver') if c.get('key') == key else None
if not ver:
    ver = {}; os.makedirs(f'{SITE}/font', exist_ok=True)
    for out, src, w, ch in [('lat-400', 'fontsrc/Montserrat.ttf', 400, LAT), ('lat-500', 'fontsrc/Montserrat.ttf', 500, LAT), ('han-400', 'fontsrc/NotoSansSC.ttf', 400, text), ('han-500', 'fontsrc/NotoSansSC.ttf', 500, text),
                            ('han-700', 'fontsrc/NotoSansSC.ttf', 700, BOLD), ('ser-500', '../ref/zg/font/serif-500.woff2', None, '.+')]:
        f = TTFont(src); opt = subset.Options(); opt.layout_features = ['kern', 'liga', 'locl', 'ccmp', 'mark']; opt.name_IDs = ['*']
        if not set(ch) - {' '} <= {chr(x) for x in f.getBestCmap()} and w is None: raise SystemExit('衬线字体缺字')
        s = subset.Subsetter(opt); s.populate(text=ch); s.subset(f)
        if w: f = instancer.instantiateVariableFont(f, {'wght': w})
        f.flavor = 'woff2'; p = f'{SITE}/font/{out}.woff2'; f.save(p); ver[out] = H(p); print(out, os.path.getsize(p) // 1024, 'KB')
    json.dump({'key': key, 'ver': ver}, open('font.json', 'w'))
open(f'{SITE}/font/OFL.txt', 'w').write('本目录字体均为 SIL Open Font License 1.1 授权的开源字体子集（只含本页用字）：\nNoto Sans SC（即设计稿的思源黑体）、Noto Serif SC（Google / Adobe）、Montserrat（Julieta Ulanovsky，代替设计稿里的商业字体 Gotham）。\n许可证全文：https://openfontlicense.org/open-font-license-official-text/\n')
def ai_css():
    s = open(f'{Z2}/src/zg2.css', encoding='utf-8').read()
    d = s[s.index('/* ---------- AI 工作流'):s.index('/* ---------- 品牌封面')]
    m = s[s.index('.wrap{width:auto;'):s.index('.hero img{position:absolute')]
    m = re.sub(r'\.k-ai \.burger,\.hd \.burger\{[^}]*\}\.burger i\{[^}]*\}', '', m); assert 'burger' not in d + m
    for a, b in (('background:#fff;border', 'background:#fffefa;border'), ('background:#fff;overflow', 'background:#fffefa;overflow'), ('background:#fff;font', 'background:#fffefa;font'), ('#191919', '#1f1e1d'), ('#535353', '#6b6a65'), ('#f3f3f3', '#f0eee8'),
                 ('#fff1df', '#f4e4da'), ('#e2e2e2', '#ddd9d0'), ('#fff6e9', '#f6eae2'), ('2px solid #e5e5e5', '2px solid #ddd9d0'), ('color:#fff;', 'color:#fffefa;'), ('color:#fff}', 'color:#fffefa}')):
        d = d.replace(a, b)
    d = re.sub(r'(\.eye\{[^}]*)color:#1f1e1d', r'\1color:var(--or)', d); assert 'color:var(--or)}\n.eye::before' in d.replace('}.eye', '}\n.eye')
    return d, m
css = open('src/zg3.css', encoding='utf-8').read()
d, m = ai_css(); css = css.replace('/*__AI__*/', d).replace('/*__AI_M__*/', m)
css = re.sub(r'(?<![\w#.])(-?\d*\.?\d+)u\b', lambda m: f'{float(m[1]) / 100:.4f}'.rstrip('0').rstrip('.') + 'rem', css)
js = open('src/zg3.js', encoding='utf-8').read(); page = TPL
for k, v in ver.items(): css = css.replace(f'__{k}__', v); page = page.replace(f'__{k}__', v)
open(f'{SITE}/zg3.css', 'w', encoding='utf-8').write(css); open(f'{SITE}/zg3.js', 'w', encoding='utf-8').write(js)
page = page.replace('__css__', H(f'{SITE}/zg3.css')).replace('__js__', H(f'{SITE}/zg3.js'))
assert not re.findall(r'__[\w-]+__', page + css), re.findall(r'__[\w-]+__', page + css)
open(f'{SITE}/index.html', 'w', encoding='utf-8').write(page)
un = [f for f in os.listdir(f'{SITE}/img') if f'img/{f}' not in page]
for f in un: os.remove(f'{SITE}/img/{f}')
print('index', len(page) // 1024, 'KB，', len(S), '屏', '清掉没用到的 ' + ' '.join(un) if un else '')

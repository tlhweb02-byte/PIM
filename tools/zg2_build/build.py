"""/zg2 页面生成：版块数据 + build.json + 字标 SVG → site/index.html、zg2.css、zg2.js、字体子集。
样式源里的 12u 表示设计稿 12px，生成时换成 .12rem（根字号由窗口宽高决定，见 zg2.css）。"""
import hashlib, html, json, os, re, shutil
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from lxml import etree

SITE = 'site'
B = json.load(open('build.json'))
H = lambda p: hashlib.sha1(open(p, 'rb').read()).hexdigest()[:8]
def img(name, alt='', cls='', eager=False, pre=''):
    w, h = B['img'][name] if name in B['img'] else pre
    f = f'{name}.webp'
    return (f'<img src="zg2/img/{f}?v={H(f"{SITE}/img/{f}")}" width="{w}" height="{h}" alt="{html.escape(alt)}"'
            + (f' class="{cls}"' if cls else '') + ('' if eager else ' loading="lazy"') + ' decoding="async">')

def scr(name, w, limit=None):
    """整页长图：切片竖排。--sh 是按 w 宽排时的总高（设计稿 px），limit 是设计稿里露出的高度。"""
    p = B['pages'][name]; k = w / p['w']; full = p['h'] * k
    out, y = [], 0
    for s in p['strips']:
        if limit and y * k > limit: break
        out.append(img(s[0], pre=(s[1], s[2]))); y += s[2]
    return f'<div class="scr" style="--sw:{w};--sh:{min(full, limit or full):.0f}">{"".join(out)}</div>'

MENU = '<button class="burger" type="button" aria-label="打开章节目录" aria-haspopup="dialog"><i></i><i></i><i></i></button>'
def head(t, en): return f'<header class="hd"><h2 class="rv">{t}</h2><p class="rv" style="--d:80ms">{en}</p>{MENU}</header>'

def sec(kind, sid, title, body, pin=0, style=''):
    a = f' data-pin style="--pin:{pin}svh;{style}"' if pin else (f' style="{style}"' if style else '')
    return f'<section class="sl k-{kind}" id="{sid}" data-t="{title}" aria-label="{title}"{a}><div class="pin">{body}</div></section>'

# ---------- 封面 / 结尾 ----------
cover = open('mark_cover.svg', encoding='utf-8').read()
raw = open('mark_end_raw.svg', encoding='utf-8').read()
t = etree.fromstring('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" class="mark" viewBox="0 0 1476 424" role="img" aria-label="Thank You">' + raw + '</svg>')
g = t[0]
while len(g) == 1: g = g[0]
assert len(g) == 7, len(g)
for el, c in zip(g, ['m-bg', 'm-a', 'm-l1', 'm-y', 'm-b', 'm-h', 'm-l2']):
    el.set('class', c)
for c in ('m-l1', 'm-l2'):
    [p.set('pathLength', '1') for e in g if e.get('class') == c for p in e]
end = etree.tostring(t, encoding='unicode')
S = [sec('cover', 'cover', '封面', f'<h1 class="stage">{cover}<span class="by rv" style="--d:1100ms">电商设计 - 张歌</span></h1>', 60)]

# ---------- 介绍 ----------
o = lambda s: f'<em>{s}</em>'
adv = [f'1.拥有 {o("10 年")}电商工作经验，熟悉淘宝、天猫、京东等各个平台规则。',
       f'2.熟练运用 {o("PS/AI/PR/Figma")}等工具，掌握电商动效、主图短视频剪辑技能，紧跟行业设计趋势，<br>打造差异化视觉内容。',
       f'3.善用 {o("AI设计工具辅助")} 素材探索、画面构思，结合专业审美完成设计落地，提升设计产出效率。',
       f'4.精准对接运营、产品等需求，快速响应大促节点。通过{o("流程规划")}、{o("时间安排")}、{o("拆分任务")}，平稳有序的<br>完成设计相关工作。',
       '5.注重设计感，把控设计细节。有良好的协调沟通能力和学习能力，适应性强。']
jobs = [('2026.03 - 至今', '上海百秋尚美科技服务集团股份有限公司', '资深设计师',
         [f'1.负责 Under Armour 京东自营旗舰店{o("整体形象更新")}，促销活动页面创意设计。', f'2.对品牌形象{o("精准排版")}，根据活动节点变换界面风格，色彩及布局。',
          '3.产品主图制作，详情页设计，专题页设计及其他创意性设计。', '4.参与公司 BD 竞稿设计工作。']),
        ('2023.09 - 2026.01', '上海宝尊电子商务有限公司', '设计师',
         [f'1.负责 UGG 京东官方旗舰店{o("页面视觉设计")}，日常店铺素材设计制作。', f'2.负责{o("品牌视觉设计对接")}，根据需求参与设计创意构思，执行创意视觉与表达。',
          f'3.独立策划并完成专题页面设计，将{o("产品卖点与视觉相结合")}，引导用户消费。', '4.负责项目内其他部门紧密协作，准确把握设计主旨，确保工作顺利进行。',
          f'5.负责店铺页面整体{o("视觉更新")}，促销活动页面创意设计。', '6.负责收集竟品页面及动效，分析整理，优化产品图片效果。'])]
lis = lambda a, d0, st=45: ''.join(f'<li class="rv" style="--d:{d0 + i * st}ms">{x}</li>' for i, x in enumerate(a))
info = [('职位', '电商视觉设计师'), ('学历', '大专（装饰艺术设计）'), ('电话', '<a href="tel:15225068712">152 2506 8712</a>'), ('邮箱', '<a href="mailto:564411027@qq.com">564411027@qq.com</a>')]
S.append(sec('intro', 'intro', '个人介绍', f'''<div class="stage">
<div class="me"><div class="face">{img('face', '张歌的证件照')}</div>
<h2 class="rv" style="--d:250ms">张歌 <small>Zhang Ge</small></h2>
<dl>{''.join(f'<div class="rv" style="--d:{330 + i * 60}ms"><dt>{a}</dt><dd>{b}</dd></div>' for i, (a, b) in enumerate(info))}</dl></div>
<div class="cv"><h3 class="tag">个人优势</h3><ol class="adv">{lis(adv, 250, 70)}</ol>
<h3 class="tag t2">工作经历</h3><div class="jobs">{''.join(f'<article><time class="rv" style="--d:{300 + j * 250}ms">{a}</time><div><h4 class="rv" style="--d:{330 + j * 250}ms">{b}<span>{c}</span></h4><ol>{lis(d, 380 + j * 250)}</ol></div></article>' for j, (a, b, c, d) in enumerate(jobs))}</div></div>
</div>'''))

# ---------- AI 工作流 ----------
stats = [('1.5–2 天 → 1 天', '单次换品到装修上线'), ('5 个环节', '从素材准备到上线复查'), ('7 款工具', '按图像、文案与页面任务组合使用')]
flow = [('素材处理', 'PS · 即梦 · 豆包', '核对光影与细节'), ('产品替换', 'PS · Figma', '核对货号与款色'), ('价格与标题更新', 'Claude · ChatGPT · 豆包', '核对优惠规则'),
        ('后台首页装修', 'Figma · Codex · Claude', '检查移动端预览'), ('上线', '京东店铺后台', '复查商品链接')]
def media(*xs): return '<div class="media">' + ''.join(xs) + '</div>'
def half(cap, inner, cls=''): return f'<figure class="{cls}">{inner}<figcaption>{cap}</figcaption></figure>'
ab = [('扩图', '让一张主图适配多个广告位。', '我先锁定商品和人物，再向留白方向扩图。<br>沿墙面和地面纹理检查透视，修正接缝。', '同一素材适配横幅与竖版首屏', 'PS 即梦 豆包',
       media(half('局部构图', img('ai-1a', '毛绒靠垫上的 UGG 短靴，竖版局部构图')), half('横幅取景', img('ai-1b', '同一场景的横幅取景'), 'wide'))),
      ('背景生成', '为同款商品探索不同的场景气氛。', '按活动主题生成背景，再合成商品。<br>我对照实物色，统一光源、投影和接触面。', '保留产品质感，减少场景重拍', '即梦 豆包 PS',
       media(half('咖啡场景', img('ai-2a', '咖啡豆场景里的 UGG 短靴')), half('绒面场景', img('ai-2b', '绒毛场景里的 UGG 拖鞋')))),
      ('首页产品替换', '在固定版式中批量更新主推款。', '用 AI 抠图，按货号匹配当期商品图。<br>我复核款色、比例和朝向，再替换商品卡。', '换款时保持货架视觉统一', 'PS Figma',
       media(half('款式 A', img('ai-3a', '首页货架，款式 A')), half('款式 B', img('ai-3b', '首页货架，款式 B')))),
      ('价格与标题文案', '把活动机制转成用户能一眼读懂的标题。', '我提供优惠规则，让 AI 分别从品类和利益点拟写标题。<br>选定版本后，逐项核对活动价、适用范围、时间和门槛。', '多版文案共用模板，保留必要限定词', '豆包 Claude ChatGPT',
       media(half('商品信息示意', '<div class="copy"><b>秋冬新品</b><p>会员专享优惠<br>活动价 ¥ XXX</p></div>'),
             half('首页文案示意', '<div class="copy dk"><i>会员专享</i><b>秋冬新品限时购</b><p>指定款到手价 ¥ XXX</p></div>'))),
      ('后台首页装修', '把审核后的素材和文案装入京东首页。', '我用 AI 整理楼层顺序、起草模块文案，辅助调整自定义模块。<br>在 Figma 核对间距，再到后台预览手机端，逐个测试跳转。', '按清单检查，减少上线前的反复调整', 'Claude Codex Figma',
       media(half('模块结构示意', '<div class="mods"><span>首屏主视觉</span><span>会员权益</span><span>主推商品</span></div>'), half('页面排版示意', img('ai-5', '首页排版预览'), 'thin')))]
abil = ''.join(f'''<article class="ab{' big' if i > 3 else ''} up" style="--d:{((i - 1) % 3) * 90}ms"><h4><span>0{i}</span>{a}</h4><p class="q">{b}</p><p class="tx">{c}</p><p class="or">{d}</p>
<ul>{''.join(f'<li>{x}</li>' for x in e.split())}</ul>{m}</article>''' for i, (a, b, c, d, e, m) in enumerate(ab, 1))
def bars(name, cls, ws, tm):
    n = '素材 换品 文案 装修 上线'.split()
    return f'<div class="row {cls}"><b>{name}</b><div class="bars">' + ''.join(f'<span style="--w:{w};--i:{i}"><u>{x}</u></span>' for i, (x, w) in enumerate(zip(n, ws))) + f'</div><em>{tm}</em></div>'
S.append(sec('ai', 'ai', 'AI 辅助设计工作流', f'''<div class="wrap">
<header><p class="eye rv">AI WORKFLOW / JD.COM</p><h2 class="rv" style="--d:60ms">AI 辅助设计工作流</h2>
<p class="lead rv" style="--d:120ms">在京东店铺日常换品中，我用 AI 处理素材、匹配商品信息、起草标题并辅助后台装修。<br>从收到换品清单到首页上线，单次用时从 1.5–2 天缩短至约 1 天。商品还原度、品牌风格和价格规则由我逐项核对。</p>{MENU}</header>
<div class="stats">{''.join(f'<div class="up" style="--d:{i * 90}ms"><b>{a}</b><p>{b}</p></div>' for i, (a, b) in enumerate(stats))}</div>
<div class="flow-h"><h3 class="rv">从换品清单到首页上线</h3><p class="rv">AI 提速 &nbsp;/&nbsp; 人工把关</p></div>
<ol class="flow go">{''.join(f'<li style="--i:{i}"><i>0{i + 1}</i><b>{a}</b><p>{b}</p><span>{c}</span></li>' for i, (a, b, c) in enumerate(flow))}</ol>
<div class="flow-h"><h3 class="rv">我如何把 AI 用在京东首页</h3><p class="rv sm">项目局部与应用示意，价格已替换</p></div>
<div class="abs">{abil}</div>
<div class="flow-h cmp-h"><h3 class="rv">换品到上线，节省了多少时间？</h3><p class="rv big">周期缩短约 33%–50%</p></div>
<div class="time go">{bars('传统流程', 'old', (371, 303, 228, 358, 96), '1.5–2 天')}{bars('AI 辅助流程', 'new', (190, 148, 134, 182, 112), '约 1 天')}</div>
<p class="note rv">示意 &nbsp;/&nbsp; 同类京东首页换品任务，按实际整体用时估算。各环节分段仅示意，不代表独立计时。</p>
<p class="slogan rv">AI 提速，我来把关。产品、价格与品牌信息，逐项核对后再上线。</p></div>'''))

# ---------- 品牌封面：手机单独出图，1:1 不放大 ----------
def src_m(n):
    w, h = B['img'][n]
    return f'<source media="(max-width:820px)" srcset="zg2/img/{n}.webp?v={H(f"{SITE}/img/{n}.webp")}" width="{w}" height="{h}">'
def brand(sid, title, logo, hero, name, sub, nums, fans, dy):
    th = ''.join(f'<div class="rv" style="--d:{420 + i * 70}ms"><dt>{a}</dt><dd class="num">{b}</dd></div>' for i, (a, b) in enumerate(nums))
    return sec('brand', sid, title, f'''<div class="hero"><picture>{src_m(hero + '-m')}{img(hero, name + '主视觉')}</picture></div><div class="stage"><div class="bd" style="--top:{dy}">
<div class="lg rv">{img(logo, name.split('京东')[0].strip() + ' 标志')}</div><h2 class="rv" style="--d:120ms">{name.replace('京东', '<span>京东')}</span></h2><p class="sub rv" style="--d:200ms"><span>{sub[0]}</span><span>{sub[1]}</span></p>
<dl class="kpi">{th}</dl><p class="fans rv num" style="--d:760ms">全网粉丝数：{fans}</p><p class="fn rv" style="--d:820ms">*全网粉丝数指：天猫+京东平台店铺关注粉丝量</p></div></div>''', 50)
S.append(brand('ua', 'Under Armour 京东自营旗舰店', 'ua-logo', 'hero-ua', 'Under Armour 京东自营旗舰店', ('页面改版', '活动首页'),
               [('全年 GMV', '2 亿 +'), ('全年 UV', '800 万 +'), ('618 大促 GMV', '4500 万 +'), ('双 11 狂欢 GMV', '3500 万 +')], '891.8 W+', 231))

# ---------- 日销页面改版 ----------
old = ['整体页面色彩比较杂', '版式比较单一', '未体现出品牌调性', '用户体验容易造成视觉疲劳']
new = ['大量运用品牌素材（整体页面风格统一）', '色彩运用黑色、白色、灰色（体现品牌调性）', '丰富每个板块形式，增加板块动效', '形成视觉冲击力，提升用户体验', o('制定品牌视觉规范：字体大小、位置、距离等')]
spec = [('spec-1', '首屏 KV 规范标注', 245.05), ('spec-2', '优惠券规范标注', 221.85), ('spec-3', '酷爽夏日楼层规范标注', 198.65), ('spec-4', '热销鞋楼层规范标注', 191.4), ('spec-5', '热销服楼层规范标注', 152.25)]
S.append(sec('redo', 'redo', '日销页面改版', f'''<div class="stage"><h2 class="rv">日销页面改版</h2><p class="lead rv" style="--d:70ms">围绕品牌一致性、内容层次和视觉规范，重新组织京东旗舰店的日销首页。</p>
<div class="two"><article class="up"><h3>1. 改版前</h3><ul>{lis(old, 250, 70)}</ul></article><article class="up" style="--d:120ms"><h3>2. 改版后</h3><ul>{lis(new, 370, 70)}</ul></article></div>
<h3 class="sp rv">视觉规范与模块标注</h3><div class="specs">{''.join(f'<div class="up" style="--w:{w};--d:{i * 80}ms">{img(n, a)}</div>' for i, (n, a, w) in enumerate(spec))}</div></div>'''))
S.append(sec('versus', 'versus', '改版前后对照', f'''<div class="stage"><figure class="l"><figcaption>改版前</figcaption><div class="win">{scr('ua-old', 718, 11545)}</div></figure>
<figure class="r"><figcaption>改版后</figcaption><div class="win">{scr('ua-new', 720, 14308)}</div></figure></div>''', 620))

# ---------- 店铺首页：样机固定显示首屏（用户要求），只带盖住一屏的切片 ----------
def home(sid, t, en, page, bg, w=373, x=0):
    cols = ''
    for i in range(1, 6):
        f = f'{page}-c{i}'
        from PIL import Image
        cols += f'<div class="col" style="--i:{i - 1}">{img(f, pre=Image.open(f"{SITE}/img/{f}.webp").size)}</div>'
    ttl = html.unescape(re.sub('<[^>]+>', '', t)).replace(' ', '')
    return sec('home', sid, ('UA ' if sid.startswith('ua') else 'UGG ') + ttl, f'''<div class="stage">{head(t, en)}<div class="ph"><div class="win" style="--xo:{x}">{scr(page, w, 829)}</div>{img('frame', cls='fr')}</div>
<div class="cols" tabindex="0" role="group" aria-label="{ttl}分段展示">{cols}</div></div>''', 0, f'background:{bg}')
A, D = 'Activity Homepage Creation', 'Daily Sales Homepage Creation'
S += [home('ua-618', '618 活动首页制作', A, 'ua-618', '#fcfcfc', 371), home('ua-ip', 'IP 活动首页制作', A, 'ua-ip', '#f8f8f8', 371), home('ua-day', '日销首页制作', D, 'ua-new', '#fcfcfc')]
S.append(brand('ugg', 'UGG 京东官方旗舰店', 'ugg-logo', 'hero-ugg', 'UGG 京东官方旗舰店', ('首页', '活动 KV'),
               [('全年 GMV', '1 亿 +'), ('全年 UV', '500 万 +'), ('618 大促 GMV', '700 万 +'), ('双 11 狂欢 GMV', '5000 万 +')], '742 W+', 249))
S += [home('ugg-d11', 'D11 活动首页制作', A, 'ugg-d11', '#f8f8f8'), home('ugg-51', '51 活动首页制作', A, 'ugg-51', '#fcfcfc', 389, -9), home('ugg-day', '日销首页制作', D, 'ugg-day', '#fcfcfc', 371)]

# ---------- KV ----------
def kv(sid, items, bg):
    return sec('kv', sid, 'UGG IP 活动 KV · ' + items[0][1].split('×')[1].strip() + ' 等', f'''<div class="stage">{head('IP 活动 KV 制作', 'Activity KV Production')}<div class="kvs">{''.join(f'<div class="kvc" style="--i:{i}"><div>{img(n, a + " 联名主视觉")}</div></div>' for i, (n, a) in enumerate(items))}</div></div>''', 0, f'background:{bg}')
S += [kv('kv-1', [('kv-apple', 'UGG × Apple Watch'), ('kv-tempo', 'UGG × Tempo'), ('kv-lego', 'UGG × LEGO')], '#f8f8f8'),
      kv('kv-2', [('kv-starbucks', 'UGG × 星巴克'), ('kv-versace', 'UGG × VERSACE'), ('kv-bose', 'UGG × BOSE')], '#fcfcfc')]
S.append(sec('end', 'end', '结尾', f'<div class="stage">{end}<div class="qr up" style="--d:900ms">{img("qr", "张歌的微信二维码")}</div></div>'))

sections = '\n'.join(S)
toc = ''.join(f'<li><a href="#{i}">{t}</a></li>' for i, t in re.findall(r'id="([\w-]+)" data-t="([^"]+)"', sections))
TPL = f'''<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="robots" content="noindex,nofollow">
<title>张歌 · 电商设计作品集 2026</title>
<meta name="description" content="张歌，电商视觉设计师。Under Armour、UGG 京东旗舰店首页、活动页与 KV 作品集，以及 AI 辅助设计工作流。">
<meta name="theme-color" content="#f8f8f8">
<script>document.documentElement.className='js'</script>
<link rel="preload" href="zg2/font/lat-500.woff2?v=__lat-500__" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="zg2/font/han-500.woff2?v=__han-500__" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="zg2/zg2.css?v=__css__">
</head>
<body>
<div class="bar" aria-hidden="true"><i></i></div>
<main>
{sections}
</main>
<dialog class="toc" aria-label="章节目录"><form method="dialog"><button aria-label="关闭目录">关闭</button></form><ol>{toc}</ol></dialog>
<div class="veil" aria-hidden="true"></div>
<script src="zg2/zg2.js?v=__js__" defer></script>
</body>
</html>
'''
text = html.unescape(re.sub(r'<(script|style)[^>]*>.*?</\1>|<[^>]+>', ' ', TPL, flags=re.S))
os.makedirs(f'{SITE}/font', exist_ok=True)
LAT = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 .+/%@,·'
BOLD = '个人优势工作经历'
ver = {}
key = hashlib.sha1((''.join(sorted(set(text))) + LAT).encode()).hexdigest()
old_key = json.load(open('font.json')) if os.path.exists('font.json') else {}
if old_key.get('key') == key: ver = old_key['ver']
else:
    for out, src, w, chars in [('lat-400', 'Montserrat', 400, LAT), ('lat-500', 'Montserrat', 500, LAT), ('han-400', 'NotoSansSC', 400, text), ('han-500', 'NotoSansSC', 500, text), ('han-700', 'NotoSansSC', 700, BOLD)]:
        f = TTFont(f'fontsrc/{src}.ttf')
        opt = subset.Options(); opt.layout_features = ['kern', 'liga', 'palt', 'locl', 'ccmp', 'mark']; opt.name_IDs = ['*']
        s = subset.Subsetter(opt); s.populate(text=chars); s.subset(f)      # 先取子集再定字重，快很多
        f = instancer.instantiateVariableFont(f, {'wght': w}); f.flavor = 'woff2'
        p = f'{SITE}/font/{out}.woff2'; f.save(p); ver[out] = H(p); print(out, os.path.getsize(p) // 1024, 'KB')
    json.dump({'key': key, 'ver': ver}, open('font.json', 'w'))
open(f'{SITE}/font/OFL.txt', 'w').write('本目录字体均为 SIL Open Font License 1.1 授权的开源字体子集（只含本页用字）：\nNoto Sans SC（Google / Adobe，即设计稿的思源黑体）、Montserrat（Julieta Ulanovsky，代替设计稿里的商业字体 Gotham）。\n许可证全文：https://openfontlicense.org/open-font-license-official-text/\n')
css = open('src/zg2.css', encoding='utf-8').read()
css = re.sub(r'(?<![\w#.])(-?\d*\.?\d+)u\b', lambda m: f'{float(m[1]) / 100:.4f}'.rstrip('0').rstrip('.') + 'rem', css)
for k, v in ver.items(): css = css.replace(f'__{k}__', v)
open(f'{SITE}/zg2.css', 'w', encoding='utf-8').write(css)
shutil.copy('src/zg2.js', f'{SITE}/zg2.js')
page = TPL.replace('__css__', H(f'{SITE}/zg2.css')).replace('__js__', H(f'{SITE}/zg2.js'))
for k, v in ver.items(): page = page.replace(f'__{k}__', v)
assert not re.findall(r'__[\w-]+__', page + css)
open(f'{SITE}/index.html', 'w', encoding='utf-8').write(page)
for f in os.listdir(f'{SITE}/img'):   # 设计稿没露出来的切片不上线
    if f'img/{f}' not in page: os.remove(f'{SITE}/img/{f}'); print('去掉没用到的', f)
print('index', len(page) // 1024, 'KB，', len(S), '屏')

# 设计稿 React+Tailwind 代码 → 纯 HTML（内联样式），输出 build/full.html 供截图
import re, os, glob, html, json
from lxml import html as LH, etree

FONTS = {
 'Noto_Serif_SC': 'var(--f-serif)', 'Noto_Sans_SC': 'var(--f-sans)', 'Inter': 'var(--f-inter)',
 'Gotham_Book': 'var(--f-gotham)', 'Instrument_Serif': 'var(--f-inst)', 'Source_Serif_4': 'var(--f-sserif)',
}
WEIGHT = {'Regular':400,'Medium':500,'SemiBold':600,'Semi_Bold':600,'Bold':700,'Italic':400}

def num(v):
    v = v.strip()
    return v if not re.fullmatch(r'-?[\d.]+', v) else v + 'px'

def tw(cls):
    st = {}
    tr = []
    for c in cls.split():
        m = re.fullmatch(r'(-?)(left|top|w|h|size|px|pt|pb|rounded|tracking|leading)-\[(.+)\]', c)
        if m:
            neg, k, v = m.groups(); v = (neg + v)
            if k != 'leading' and not v.endswith(('px','%')): v = num(v)   # 行高的纯数字是倍数，不加单位
            if k == 'left': st['left'] = v
            elif k == 'top': st['top'] = v
            elif k == 'w': st['width'] = v
            elif k == 'h': st['height'] = v
            elif k == 'size': st['width'] = st['height'] = v
            elif k == 'px': st['padding-left'] = st['padding-right'] = v
            elif k == 'pt': st['padding-top'] = v
            elif k == 'pb': st['padding-bottom'] = v
            elif k == 'rounded': st['border-radius'] = v
            elif k == 'tracking': st['letter-spacing'] = v
            elif k == 'leading': st['line-height'] = '0' if v in ('0','0px') else v
            continue
        m = re.fullmatch(r'text-\[(.+)\]', c)
        if m:
            v = m.group(1)
            if v.startswith('#'): st['color'] = v
            else: st['font-size'] = num(v)
            continue
        m = re.fullmatch(r'bg-\[(.+)\]', c)
        if m: st['background'] = m.group(1); continue
        m = re.fullmatch(r'border-\[(.+)\]', c)
        if m:
            v = m.group(1)
            if v.startswith('#'): st['border-color'] = v
            else: st['border-width'] = num(v)
            continue
        m = re.fullmatch(r"font-\['(\w+?):(\w+)'\]", c)
        if m:
            fam, w = m.groups()
            st['font-family'] = FONTS[fam]
            st['font-weight'] = str(WEIGHT.get(w, 400))
            if w == 'Italic': st['font-style'] = 'italic'
            continue
        simple = {
         'absolute': ('position','absolute'), 'relative': ('position','relative'), 'block': ('display','block'),
         'flex': ('display','flex'), 'items-start': ('align-items','flex-start'), 'shrink-0': ('flex-shrink','0'),
         'overflow-clip': ('overflow','clip'), 'left-0': ('left','0'), 'top-0': ('top','0'),
         'bg-black': ('background','#000'), 'border-solid': ('border-style','solid'),
         'whitespace-nowrap': ('white-space','nowrap'), 'whitespace-pre': ('white-space','pre'),
         'whitespace-pre-wrap': ('white-space','pre-wrap'), 'text-right': ('text-align','right'),
         'text-center': ('text-align','center'), 'mb-0': ('margin-bottom','0'), 'h-px': ('height','1px'),
         'opacity-46': ('opacity','.46'), 'mix-blend-multiply': ('mix-blend-mode','multiply'),
         'mix-blend-difference': ('mix-blend-mode','difference'), 'italic': ('font-style','italic'),
         'not-italic': ('font-style','normal'), 'font-normal': ('font-weight','400'),
         'font-medium': ('font-weight','500'), 'font-semibold': ('font-weight','600'),
         'max-w-none': ('max-width','none'), 'pointer-events-none': ('pointer-events','none'),
         'object-contain': ('object-fit','contain'),
        }
        if c in simple:
            k, v = simple[c]
            if k == 'font-weight' and 'font-weight' in st: continue  # font-[...] 里的字重优先
            st[k] = v; continue
        if c == 'size-full': st['width'] = st['height'] = '100%'; continue
        if c == 'inset-0': st.update({'left':'0','top':'0','right':'0','bottom':'0'}); continue
        if c == '-translate-x-full': tr.append('translateX(-100%)'); continue
        if c == '-translate-x-1/2': tr.append('translateX(-50%)'); continue
        if c in ('content-stretch','cursor-pointer','[word-break:break-word]'): continue
        raise SystemExit('未处理的样式类: ' + c)
    if tr: st['translate'] = ' '.join(t.replace('translateX(','').replace(')','') for t in tr)
    return st

def css(st): return ';'.join(f'{k}:{v}' for k, v in st.items())

slides = []
assets = {}
for f in sorted(glob.glob('raw/*.jsx')):
    n = os.path.basename(f)[:2]
    t = open(f, encoding='utf-8').read()
    var = dict(re.findall(r'const (\w+) = "(https://[^"]+)";', t))
    body = t[t.index('return (') + 8 : t.rindex(');')]
    body = re.sub(r'src=\{(\w+)\}', lambda m: f'src="../dl/{os.path.basename(var[m.group(1)])}"', body)
    # JSX 规则：含换行的空白（标签之间的缩进）不算文字
    body = re.sub(r'>\s*\n\s*', '>', body)
    body = re.sub(r'\s*\n\s*<', '<', body)
    body = re.sub(r'\{`(.*?)`\}', lambda m: html.escape(m.group(1)), body, flags=re.S)
    body = body.replace('className=', 'class=')
    root = LH.fragment_fromstring(body.strip())
    for el in root.iter():
        if not isinstance(el.tag, str): continue
        c = el.attrib.pop('class', '')
        st = tw(c)
        if el.tag == 'a': el.tag = 'div'
        if el.tag == 'p': st.pop('margin-bottom', None); st['margin'] = '0'
        el.attrib['style'] = css(st)
    # 画板本身
    rs = el = root
    s = tw('')  # 占位
    root.attrib['class'] = 'stage'
    root.attrib['data-n'] = n
    slides.append(etree.tostring(root, encoding='unicode', method='html'))

FONTCSS = open('tools/fonts.css').read() if os.path.exists('tools/fonts.css') else ''
os.makedirs('build', exist_ok=True)
open('build/full.html', 'w', encoding='utf-8').write(f'''<!doctype html><meta charset="utf-8">
<style>{FONTCSS}
:root{{--f-serif:"ZG Serif",serif;--f-sans:"ZG Sans",sans-serif;--f-inter:"ZG Inter",sans-serif;--f-gotham:"ZG Gotham",sans-serif;--f-inst:"ZG Inst",serif;--f-sserif:"ZG SSerif",serif}}
body{{margin:0}} .stage{{position:relative!important;width:1920px!important;height:1200px!important;overflow:hidden}}
</style>
{''.join(slides)}''')
print(len(slides), 'slides')

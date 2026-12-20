"""手机样机和右侧分栏：把设计代码转成 HTML，用真实素材 3 倍精度渲染后截取（不用 Figma 截图当素材）。"""
import asyncio, functools, http.server, json, os, re, threading
from lxml import etree, html as LH
from playwright.async_api import async_playwright
# 版块文件 → (页面名, 手机节点, 分栏节点)
P = {'238-372': ('ua-618', '238:377', '238:386'), '238-426': ('ua-ip', '238:431', '238:440'), '238-481': ('ua-day', '238:486', '238:495'),
     '238-570': ('ugg-d11', '238:575', '238:586'), '238-661': ('ugg-51', '238:666', '238:679'), '238-729': ('ugg-day', '238:734', '238:742')}
SWAP = {k: '7f6d654b56dfece7.png' for k in ('595b4c47e6ff5b15.png', '2bb5271b27403d86.png', '3d33f41a6fc46ad4.png')}   # 手机外框换成同一张高清原图
KEY = {'left': 'left', 'top': 'top', 'w': 'width', 'h': 'height', 'rounded': 'border-radius', 'mask-size': 'mask-size', 'mask-position': 'mask-position'}
FIX = {'absolute': 'position:absolute', 'relative': 'position:relative', 'block': 'display:block', 'contents': 'display:contents', 'inset-0': 'inset:0', 'left-0': 'left:0', 'top-0': 'top:0',
       'left-1/2': 'left:50%', 'size-full': 'width:100%;height:100%', 'w-full': 'width:100%', 'h-full': 'height:100%', 'overflow-hidden': 'overflow:hidden', 'overflow-clip': 'overflow:clip',
       'object-cover': 'object-fit:cover', 'max-w-none': 'max-width:none', 'mask-alpha': 'mask-mode:alpha', 'mask-intersect': 'mask-composite:intersect', 'mask-no-clip': 'mask-clip:no-clip',
       'mask-no-repeat': 'mask-repeat:no-repeat', 'pointer-events-none': '', 'left-px': 'left:1px', 'top-px': 'top:1px'}
def tw(cls):
    out, tr = [], ['0', '0']
    for c in cls.split():
        if c == '-translate-x-1/2': tr[0] = '-50%'; continue
        if c == '-translate-y-1/2': tr[1] = '-50%'; continue
        if c in FIX: out.append(FIX[c]); continue
        m = re.fullmatch(r'([a-z-]+?)-\[(.+)\]', c)
        if not m: raise SystemExit('未处理的样式类 ' + c)
        k, v = m.groups(); v = v.replace('_', ' ')
        v = re.sub(r'calc\((.+?)([+-])([\d.]+px)\)', r'calc(\1 \2 \3)', v)
        if k == 'bg': continue                       # 面板底色由页面样式画
        if k == 'inset': out.append('inset:' + v); continue
        out.append(f'{KEY[k]}:{v}')
    if tr != ['0', '0']: out.append('translate:' + ' '.join(tr))
    return ';'.join(filter(None, out))
def load(f):
    t = open(f'raw/{f}.jsx', encoding='utf-8').read()
    v = {k: SWAP.get(n, n) for k, n in re.findall(r'const (\w+) = `\$\{assetPathPrefix\}/([\w.]+)`', t)}
    b = t[t.index('return (') + 8:t.rindex(');')]
    b = re.sub(r'style=\{\{ maskImage: `url\("\$\{(\w+)\}"\)` \}\}', lambda m: f'data-mask="dl/{v[m[1]]}"', b)
    b = re.sub(r'src=\{(\w+)\}', lambda m: f'src="dl/{v[m[1]]}"', b)
    b = re.sub(r'<p .*?</p>', '', b, flags=re.S)
    b = re.sub(r'<div([^>]*?)\s*/>', r'<div\1></div>', b).replace('className=', 'class=')
    return LH.fragment_fromstring(b.strip())
def node(root, nid):
    el = root.xpath(f'.//*[@data-node-id="{nid}"]')[0]
    for e in el.iter():
        st = tw(e.attrib.pop('class', ''))
        if e.get('data-mask'): st += f';mask-image:url({e.attrib.pop("data-mask")})'
        e.set('style', st)
    el.set('style', 'position:relative;overflow:hidden;' + ';'.join(x for x in el.get('style').split(';') if x.startswith(('width', 'height'))))
    return etree.tostring(el, encoding='unicode', method='html', with_tail=False)
async def main():
    body = ''
    for f, (n, a, b) in P.items():
        r = load(f); body += f'<section id="{n}-ph">{node(r, a)}</section><section id="{n}-co">{node(r, b)}</section>'
    open('panel.html', 'w', encoding='utf-8').write('<!doctype html><meta charset=utf-8><style>*{margin:0;box-sizing:border-box}html,body{background:transparent}section{display:block;width:max-content;margin-bottom:20px}</style>' + body)
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory='.'))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    os.makedirs('panel', exist_ok=True)
    async with async_playwright() as p:
        br = await p.chromium.launch(executable_path='/usr/bin/chromium')
        pg = await br.new_page(viewport={'width': 1300, 'height': 900}, device_scale_factor=3); bad = []
        pg.on('response', lambda r: bad.append(r.url) if r.status >= 400 and 'favicon' not in r.url else None)
        await pg.goto(f'http://127.0.0.1:{srv.server_port}/panel.html', wait_until='networkidle')
        await pg.evaluate('Promise.all([...document.images].map(i => i.decode()))')
        assert not bad, bad
        for n, _, _ in P.values():
            for kind in ('ph', 'co'):
                bx = await pg.locator(f'#{n}-{kind} > *').bounding_box()
                clips = [(f'{n}-ph', 72.64, 27.3, 350.721, 745.392)] if kind == 'ph' else [(f'{n}-c{i+1}', 49.33 + 238.067 * i + 1.2, 31.2, 178.6, 737.6) for i in range(5)]
                for name, x, y, w, h in clips:
                    await pg.screenshot(path=f'panel/{name}.png', clip=dict(x=bx['x'] + x, y=bx['y'] + y, width=w, height=h), omit_background=True, full_page=True)
        await br.close()
    srv.shutdown(); print('渲染完成', len(os.listdir('panel')))
asyncio.run(main())

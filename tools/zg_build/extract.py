# 从会话记录里提取 24 屏的设计稿代码
import json, re, sys, os
src = sys.argv[1]
os.makedirs('raw', exist_ok=True)
got = {}
for line in open(src, encoding='utf-8'):
    try: o = json.loads(line)
    except: continue
    msg = o.get('message') or {}
    cont = msg.get('content')
    if not isinstance(cont, list): continue
    for c in cont:
        if c.get('type') != 'tool_result': continue
        parts = c.get('content')
        if isinstance(parts, str): parts = [{'type':'text','text':parts}]
        for p in parts or []:
            t = p.get('text', '') if isinstance(p, dict) else ''
            m = re.search(r'data-node-id="(114:\d+)" data-name="(\d\d) / ', t)
            if 'export default function Component' in t and m:
                got[m.group(2)] = t
for k, t in sorted(got.items()):
    open(f'raw/{k}.jsx', 'w', encoding='utf-8').write(t)
print(sorted(got))

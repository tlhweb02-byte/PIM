# 从会话记录和落盘结果里取出各版块的设计代码 → raw/<节点>.jsx，并列出素材地址
import json,glob,re,os,sys
base=sys.argv[1]; got={}
def take(t):
    if 'export default function' not in t: return
    m=re.search(r'data-node-id="(238:\d+)"',t)
    if m: got[m.group(1)]=t
def walk(o):
    if isinstance(o,str): take(o)
    elif isinstance(o,list): [walk(x) for x in o]
    elif isinstance(o,dict): [walk(x) for x in o.values()]
for f in glob.glob(base+'*.jsonl'):
    for l in open(f,encoding='utf-8'):
        if 'assetPathPrefix' in l:
            try: walk(json.loads(l))
            except ValueError: pass
for f in glob.glob(base+'*/tool-results/toolu_*.json'):
    walk(json.load(open(f,encoding='utf-8')))
urls={}
for k,t in got.items():
    open('raw/'+k.replace(':','-')+'.jsx','w',encoding='utf-8').write(t)
    p=re.search(r'assetPathPrefix = "([^"]+)"',t)
    if not p: print(k,'没有图片'); continue
    p=p.group(1)
    for n in re.findall(r'\$\{assetPathPrefix\}/([\w.]+)`',t): urls.setdefault(n,p+'/'+n)
    print(k,len(t),len(re.findall('data-node-id',t)))
open('urls.txt','w').write(''.join(f'{u} {n}\n' for n,u in urls.items()))
print('素材',len(urls))

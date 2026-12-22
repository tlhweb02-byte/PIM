"""AI 工作流用的 Montserrat 600 子集（比 500 更接近设计稿的 Gotham Medium）：python font.py <Montserrat 可变字体.ttf> <输出.woff2>"""
import sys
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
f = instancer.instantiateVariableFont(TTFont(sys.argv[1]), {'wght': 600})
o = subset.Options(); o.layout_features = ['kern', 'liga', 'locl', 'ccmp', 'mark']; o.name_IDs = ['*']
s = subset.Subsetter(o); s.populate(text='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 .+/%@&,·-–'); s.subset(f)
f.flavor = 'woff2'; f.save(sys.argv[2])

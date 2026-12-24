# python sheet.py <输出> <列数> <单宽> <图...>
import sys
from PIL import Image
o,n,w=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]);I=[Image.open(f).convert('RGB') for f in sys.argv[4:]]
I=[i.resize((w,round(i.height*w/i.width)),Image.LANCZOS) for i in I];h=max(i.height for i in I);r=-(-len(I)//n)
S=Image.new('RGB',(n*(w+8),r*(h+8)),(255,0,255))
for k,i in enumerate(I):S.paste(i,((k%n)*(w+8),(k//n)*(h+8)))
S.save(o,quality=88)

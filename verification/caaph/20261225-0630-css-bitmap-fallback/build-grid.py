import json
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
font=TTFont('outline.ttf');patterns=json.load(open('synthetic-patterns.json'))
def boundary(rows):
 edges=set()
 for r,row in enumerate(rows):
  for c,v in enumerate(row):
   if v!='#':continue
   corners=[(c,9-r),(c,10-r),(c+1,10-r),(c+1,9-r)]
   for a,b in zip(corners,corners[1:]+corners[:1]):
    if (b,a) in edges:edges.remove((b,a))
    else:edges.add((a,b))
 loops=[]
 while edges:
  a,b=min(edges);start=a;loop=[a];edges.remove((a,b))
  while b!=start:
   loop.append(b)
   dx,dy=b[0]-a[0],b[1]-a[1]
   desired=[(dy,-dx),(dx,dy),(-dy,dx),(-dx,-dy)]
   for vx,vy in desired:
    c=(b[0]+vx,b[1]+vy)
    if (b,c) in edges:break
   else:raise AssertionError((a,b,loop))
   edges.remove((b,c));a,b=b,c
  loops.append(loop)
 return loops
for name,rows in patterns.items():
 if name=='.notdef':continue
 pen=TTGlyphPen(None)
 for loop in boundary(rows):
  coords=[(x*100,y*100) for x,y in loop]
  pen.moveTo(coords[0])
  for item in coords[1:]:pen.lineTo(item)
  pen.closePath()
 font['glyf'][name]=pen.glyph()
 font['hmtx'].metrics[name]=(1200,min((c*100 for row in rows for c,v in enumerate(row) if v=='#'),default=0))
font.save('grid.ttf')
a=TTFont('grid.ttf'); b=TTFont('outline.ttf')
assert {n:x for n,(x,y) in a['hmtx'].metrics.items()}=={n:x for n,(x,y) in b['hmtx'].metrics.items()}
assert [s.uvsDict for s in a['cmap'].tables if s.format==14]==[s.uvsDict for s in b['cmap'].tables if s.format==14]

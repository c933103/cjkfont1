import json
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
font=TTFont('outline.ttf')
patterns=json.load(open('synthetic-patterns.json'))
for name, rows in patterns.items():
 if name=='.notdef':continue
 pen=TTGlyphPen(None)
 for r,row in enumerate(rows):
  c=0
  while c<12:
   if row[c]!='#':c+=1;continue
   end=c+1
   while end<12 and row[end]=='#':end+=1
   x0,x1=c*100,end*100
   y0,y1=(9-r)*100,(10-r)*100
   pen.moveTo((x0,y0));pen.lineTo((x0,y1));pen.lineTo((x1,y1));pen.lineTo((x1,y0));pen.closePath()
   c=end
 font['glyf'][name]=pen.glyph()
 font['hmtx'].metrics[name]=(1200,min((c*100 for row in rows for c,v in enumerate(row) if v=='#'),default=0))
font.save('grid.ttf')
assert {n:a for n,(a,b) in TTFont('grid.ttf')['hmtx'].metrics.items()}=={n:a for n,(a,b) in TTFont('outline.ttf')['hmtx'].metrics.items()}
assert TTFont('grid.ttf')['cmap'].tables[-1].cmap==TTFont('outline.ttf')['cmap'].tables[-1].cmap

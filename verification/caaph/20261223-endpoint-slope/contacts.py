import json,os
from pathlib import Path
from fontTools.ttLib import TTFont
import pathops
p=Path(os.environ['CAAPH_INPUT_DIR'])
prev=Path(os.environ['CAAPH_PREVIOUS_DIR'])
data={}
for w in [100,300,350,400,500,700,900]:
 f=TTFont(p/f'combined-Sans-{w}.ttf')
 name=f.getBestCmap()[0xe048]; pp=pathops.Path();f.getGlyphSet()[name].draw(pp.getPen())
 st=json.load(open(prev/f'group-witness-{w}.json'))['strokes']; groups=[]
 for g in st:
  a=pathops.Path()
  for c in list(pp.contours)[slice(*g['contours'])]:a.addPath(c)
  groups.append(pathops.simplify(a))
 data[w]=[{'upperStroke':i,'lowerStroke':j,'intersectionArea':round(area,4)} for i in range(5) for j in range(5,12) if (area:=pathops.op(groups[i],groups[j],pathops.PathOp.INTERSECTION).area)>.01]
print(json.dumps(data,indent=2))

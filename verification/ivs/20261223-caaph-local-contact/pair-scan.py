import json,sys,pathops
from fontTools.ttLib import TTFont
from pathlib import Path
p=Path('/tmp/cjkfont-caaph-phase2000');prev=Path('/tmp/cjkfont-2330-geometry');cp=0xe000+72
for w in (350,400,500,700,900):
 f=TTFont(p/f'combined-Sans-{w}.ttf');name=f.getBestCmap()[cp];pp=pathops.Path();f.getGlyphSet()[name].draw(pp.getPen());cs=list(pp.contours);wit=json.loads((prev/f'group-witness-{w}.json').read_text())
 strokes=[]
 for s in wit['strokes']:
  a,b=s['contours'];q=pathops.Path()
  for c in cs[a:b]:q.addPath(c)
  strokes.append(pathops.simplify(q))
 pairs=[]
 for i,a in enumerate(strokes[:5]):
  for j,b in enumerate(strokes[5:],5):
   v=pathops.op(a,b,pathops.PathOp.INTERSECTION).area
   if v>.001:pairs.append((i,j,v,list(a.bounds),list(b.bounds)))
 print(w,pairs)

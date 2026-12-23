import json,os
from pathlib import Path
from fontTools.ttLib import TTFont
import pathops
p=Path(os.environ['CAAPH_INPUT_DIR']); prev=Path(os.environ['CAAPH_PREVIOUS_DIR']); root=Path(os.environ['CAAPH_RUN_ROOT'])
def compare(path,w):
 f=TTFont(path); n=f.getBestCmap()[0xe048]; q=pathops.Path();f.getGlyphSet()[n].draw(q.getPen())
 st=json.load(open(prev/f'group-witness-{w}.json'))['strokes']; groups=[]
 for g in st[:3]:
  a=pathops.Path()
  for c in list(q.contours)[slice(*g['contours'])]:a.addPath(c)
  groups.append(pathops.simplify(a))
 # Any overlapping top bar and lower diagonal outside the downstroke hides
 # the reference's open wedge. Measure the newly merged ink there.
 overlap=pathops.op(groups[0],groups[2],pathops.PathOp.INTERSECTION)
 outside=pathops.op(overlap,groups[1],pathops.PathOp.DIFFERENCE)
 return round(outside.area,4)
d={}
for w in [100,300,350,400,500,700,900]:
 base=p/f'combined-Sans-{w}.ttf'; d[w]={'baseline':compare(base,w)}
 for s in ['endpoint2','slope']:
  cand=root/f'cjkfont-0230-{s}'/f'private-joint-{w}.ttf'
  d[w][s]=compare(cand if cand.exists() else base,w)
print(json.dumps(d,indent=2))

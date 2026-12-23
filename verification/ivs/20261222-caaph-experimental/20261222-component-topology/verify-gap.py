import json,hashlib,sys
from pathlib import Path
import pathops
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen
from collections import Counter
p,o,alternates=map(Path,sys.argv[1:4]); cp=0xe000+72;weights=[100,300,350,400,500,700,900]
data=json.loads((o/'component-gap.json').read_text()); old=set();new=set();n=0
for r in data['raster']:
 for v,s in [('old',old),('gap',new)]:
  for a,b,x,y in zip(weights,weights[1:],r[v]['inks'],r[v]['inks'][1:]):
   if y<x:s.add((r['mode'],r['px'],tuple(r['phase']),a,b))
for w in weights:
 a=TTFont(p/f'combined-Sans-{w}.ttf');b=TTFont(o/f'private-gap-{w}.ttf');assert a.getBestCmap()==b.getBestCmap() and a['hmtx'].metrics==b['hmtx'].metrics
 for c,name in a.getBestCmap().items():
  if c==cp:continue
  s=RecordingPen();t=RecordingPen();a.getGlyphSet()[name].draw(s);b.getGlyphSet()[name].draw(t);assert s.value==t.value,(w,c);n+=1
assert n==756
opts=[]
for f in sorted(alternates.glob('**/*-Sans-*.ttf')):
 if not f.name.endswith(('-700.ttf','-900.ttf')):continue
 a=TTFont(f);name=a.getBestCmap()[cp];q=pathops.Path();a.getGlyphSet()[name].draw(q.getPen());u=pathops.simplify(q);cs=list(u.contours);opts.append({'path':str(f.relative_to(alternates)),'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'topology':[sum(not c.clockwise for c in cs),sum(c.clockwise for c in cs)],'area':u.area})
res={'unaffectedOutlines':n,'allCmapAndHmtxExact':True,'alternate700900Forms':opts,'alternateReferenceTopologyMatches':sum(q['topology']==[3,3] for q in opts),'rasterReversalDelta':{},'unhintedTopologyBySize':{}}
for m in ('default','unhinted','light'):
 a={x for x in old if x[0]==m};b={x for x in new if x[0]==m};res['rasterReversalDelta'][m]={'removed':len(a-b),'introduced':len(b-a),'retained':len(a&b)}
for px in (12,16,24,32,48,64,96,128):
 r=[x for x in data['raster'] if x['px']==px and x['mode']=='unhinted'];res['unhintedTopologyBySize'][px]={v:sum(t==[3,3] for q in r for t in q[v]['topologyAt128']) for v in ('old','gap')}
(o/'verification.json').write_text(json.dumps(res,indent=2)+'\n');print(json.dumps({k:v for k,v in res.items() if k!='alternate700900Forms'},indent=2))

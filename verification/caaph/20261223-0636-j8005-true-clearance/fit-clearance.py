from pathlib import Path
import json,hashlib,itertools
import numpy as np
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen
import pathops
# Import exact same verified boundary metric without rerunning its top-level output.
R=Path(__file__).parent; scope={'__file__':str(R/'clearance.py')};exec((R/'clearance.py').read_text().split('results={}')[0],scope)
calc=scope['calc'];Q=scope['Q'];cp=0xe013
# Independent chart establishes detached rectangle; local downward reposition only, no stroke thickness changes.
report={}
for w in (400,500,700,900):
 src=Q/f'private-aperture-joint-{w}.ttf'; orig=TTFont(src); n=orig.getBestCmap()[cp]; g0=orig['glyf'][n]; ends=g0.endPtsOfContours; assert len(ends)==13
 base=calc(src); entries=[]
 for lower,inner in itertools.product((0,10,20,30,40,50,60),(0,5,10,15,20,25,30,35,40)):
  if not (inner<=lower):continue
  f=TTFont(src);g=f['glyf'][n]
  for j in range(ends[4]+1,ends[8]+1):x,y=g.coordinates[j];g.coordinates[j]=(x,y-inner)
  for j in range(ends[11]+1,ends[12]+1):x,y=g.coordinates[j];g.coordinates[j]=(x,y-lower)
  assert all(g.coordinates[j]==g0.coordinates[j] for j in range(ends[4]+1)) and all(g.coordinates[j]==g0.coordinates[j] for j in range(ends[8]+1,ends[11]+1))
  f.save(R/'fit-scratch.ttf')
  try:c=calc(R/'fit-scratch.ttf')
  except (AssertionError,StopIteration):continue
  if c['topology']!=[2,2] or c['outerBounds']!=base['outerBounds']:continue
  if min(c['outerCounterBounds'][2]-c['outerCounterBounds'][0],c['innerCounterBounds'][2]-c['innerCounterBounds'][0])<=0:continue
  # Keep lower bar bottom above outer vertical ends and preserve full width; no loss of stroke area.
  if min(g.coordinates[j][1] for j in range(ends[11]+1,ends[12]+1))<min(g0.coordinates[j][1] for j in range(ends[8]+1,ends[11]+1)):continue
  entries.append({'lower':lower,'inner':inner,'gap':c['actualInkBoundaryGap'][2][0],'clearance':c})
 # Pre-set geometry budget: 40 font units outer, 25 inner. Do not use raster outcomes to select.
 viable=[e for e in entries if e['lower']<=40 and e['inner']<=25]
 best=max(viable,key=lambda e:(e['gap'],-e['lower']-e['inner']))
 f=TTFont(src);g=f['glyf'][n]
 for j in range(ends[4]+1,ends[8]+1):x,y=g.coordinates[j];g.coordinates[j]=(x,y-best['inner'])
 for j in range(ends[11]+1,ends[12]+1):x,y=g.coordinates[j];g.coordinates[j]=(x,y-best['lower'])
 out=R/f'private-fit-{w}.ttf';f.save(out);f=TTFont(out);assert calc(out)['actualInkBoundaryGap'][2][0]==best['gap'];assert f.getBestCmap()==orig.getBestCmap();assert f['hmtx'].metrics==orig['hmtx'].metrics
 for other in f.getGlyphOrder():
  if other==n:continue
  a,b=RecordingPen(),RecordingPen();f.getGlyphSet()[other].draw(a);orig.getGlyphSet()[other].draw(b);assert a.value==b.value
 report[str(w)]={'baseGap':base['actualInkBoundaryGap'][2][0],'testedGeometryCandidates':len(entries),'bestWithin40_25':best,'candidateSHA256':hashlib.sha256(out.read_bytes()).hexdigest(),'all':[{k:v for k,v in e.items() if k!='clearance'} for e in entries]};print(w,report[str(w)]['baseGap'],best['gap'],best['lower'],best['inner'],flush=True)
(R/'fit-clearance.json').write_text(json.dumps(report,indent=2)+'\n')

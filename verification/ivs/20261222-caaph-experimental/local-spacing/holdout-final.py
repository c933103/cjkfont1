from pathlib import Path
import json
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import label
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen
p=Path(__file__).parent;old=Path('/tmp/cjkfont-caaph-new1507')
keys=sorted(json.load(open(p/'root-map.json')),key=lambda k:tuple(int(v,16)for v in k.split()))
weights=(100,300,350,400,500,700,900)
def render(font,c,px):
 im=Image.new('L',(2*px,2*px));ImageDraw.Draw(im).text((px,px),chr(c),font=font,fill=255,anchor='mm');return np.asarray(im)
def enclosed(a):
 lbl,n=label(a<128);outer=set(np.concatenate((lbl[0,:],lbl[-1,:],lbl[:,0],lbl[:,-1])));return lbl,[i for i in range(1,n+1)if i not in outer]
def loss(base,candidate):
 bl,bi=enclosed(base);cl,ci=enclosed(candidate);failed=0;total=0
 for i in bi:
  m=bl==i;n=np.count_nonzero(m)
  if n<2:continue
  total+=1
  if max((np.count_nonzero(m&(cl==j))for j in ci),default=0)<max(1,int(np.ceil(n*.2))):failed+=1
 return failed,total
result={}
for px in (24,32,48,64,96):
 fs=[ImageFont.truetype(str(f),px)for f in (old/'selected-Sans-400.ttf',old/'selected-Sans-900.ttf',p/'geometry-Sans-900.ttf')]
 rows=[]
 for i,k in enumerate(keys):
  a,b,c=[render(font,0xe000+i,px)for font in fs]
  x,t=loss(a,b);y,t2=loss(a,c);assert t==t2
  rows.append({'key':k,'total':t,'before':x,'after':y})
 result[str(px)]=rows
 print(px,'total',sum(x['total']for x in rows),'lost',sum(x['before']for x in rows),sum(x['after']for x in rows),'improved glyphs',sum(x['after']<x['before']for x in rows),'regressed glyphs',sum(x['after']>x['before']for x in rows),flush=True)
fs=[ImageFont.truetype(str((p/f'geometry-final-Sans-{w}.ttf' if w==500 else p/f'geometry-Sans-{w}.ttf')),128)for w in weights]
non=[]
for i,k in enumerate(keys):
 a=[int(render(f,0xe000+i,128).sum())for f in fs]
 if a!=sorted(a):non.append({'key':k,'ink':a})
# Verify lower weights are exactly equal to previously measured selected drawing.
unchanged=0
for w in (100,300,350,400):
 with TTFont((p/f'geometry-final-Sans-{w}.ttf' if w==500 else p/f'geometry-Sans-{w}.ttf')) as a,TTFont(old/f'selected-Sans-{w}.ttf')as b:
  for i in range(len(keys)):
   n=f'v{i:03}';x=RecordingPen();y=RecordingPen();a.getGlyphSet()[n].draw(x);b.getGlyphSet()[n].draw(y);assert x.value==y.value;unchanged+=1
print('nonmonotone',len(non),non,'exact lower-weight outlines',unchanged,flush=True)
(p/'heldout-final-results.json').write_text(json.dumps({'counter':result,'nonmonotone':non,'lowerWeightExact':unchanged,'shapedPreviewGlyphs':7*len(keys)},indent=2)+'\n')

from pathlib import Path
import numpy as np,json
from PIL import Image,ImageFont
from scipy.ndimage import label
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen
p=Path(__file__).parent;old=Path('/tmp/cjkfont-caaph-new1507');prev=Path('/tmp/cjkfont-caaph-clearance1533')
keys=sorted(json.load(open(p/'root-map.json')),key=lambda k:tuple(int(v,16)for v in k.split()))
weights=(100,300,350,400,500,700,900)
def render(font,c,px,phase=(0.,0.)):
 mask,offset=font.getmask2(chr(c),mode='L',anchor='mm',start=phase)
 g=np.asarray(mask,dtype=np.uint8).reshape(mask.size[1],mask.size[0]);a=np.zeros((2*px+8,2*px+8),np.uint8)
 y=px+4+offset[1];x=px+4+offset[0];a[y:y+g.shape[0],x:x+g.shape[1]]=g
 return a
def regions(a):
 lbl,n=label(a<128);out=set(np.concatenate((lbl[0,:],lbl[-1,:],lbl[:,0],lbl[:,-1])));return lbl,[i for i in range(1,n+1)if i not in out]
def count(base, candidate):
 bl,bi=regions(base);cl,ci=regions(candidate);total=failed=0
 for i in bi:
  m=bl==i;n=int(np.count_nonzero(m))
  if n<2:continue
  total+=1
  if max((np.count_nonzero(m&(cl==j))for j in ci),default=0)<max(1,int(np.ceil(n*.2))):failed+=1
 return failed,total
out={}
for px in (20,24,28,32,40,48,56,64,80,96,112):
 fs=[ImageFont.truetype(str(f),px)for f in (old/'selected-Sans-400.ttf',old/'selected-Sans-900.ttf',prev/'geometry-Sans-900.ttf',p/'combined-Sans-900.ttf')]
 rows=[]
 for phase in ([0,0],[.25,.75],[.75,.25]):
  for i,k in enumerate(keys):
   a,b,c,d=[render(f,0xe000+i,px,phase)for f in fs]
   x,t=count(a,b);y,t2=count(a,c);z,t3=count(a,d);assert t==t2==t3
   rows.append({'key':k,'phase':phase,'total':t,'original':x,'prior':y,'new':z})
 out[str(px)]=rows
 print(px,'n',len(rows),'loss orig/prior/new',*[sum(x[k]for x in rows)for k in ('original','prior','new')],'regress v orig/prior',sum(x['new']>x['original']for x in rows),sum(x['new']>x['prior']for x in rows),flush=True)
fonts=[ImageFont.truetype(str(p/f'combined-Sans-{w}.ttf'),128)for w in weights]
non=[]
for i,k in enumerate(keys):
 inks=[int(render(f,0xe000+i,128).sum())for f in fonts]
 if inks!=sorted(inks):non.append({'key':k,'ink':inks})
unchanged=0
for w in (100,300,350,400):
 with TTFont(p/f'combined-Sans-{w}.ttf') as a,TTFont(old/f'selected-Sans-{w}.ttf') as b:
  for i in range(len(keys)):
   n=f'v{i:03}';x=RecordingPen();y=RecordingPen();a.getGlyphSet()[n].draw(x);b.getGlyphSet()[n].draw(y);assert x.value==y.value;unchanged+=1
print('nonmonotone',len(non),non,'exact lower',unchanged,flush=True)
(p/'combined-validation-results.json').write_text(json.dumps({'sizes':out,'nonmonotone':non,'exactLower':unchanged},indent=2)+'\n')

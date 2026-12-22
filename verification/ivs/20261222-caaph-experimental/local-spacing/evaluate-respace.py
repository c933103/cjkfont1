from pathlib import Path
import json
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import label
p=Path(__file__).parent;old=Path('/tmp/cjkfont-caaph-new1507')
keys=sorted(json.load(open(p/'root-map.json')),key=lambda k:tuple(int(v,16) for v in k.split()))
def raster(f,c,px):
 im=Image.new('L',(px*2,px*2));ImageDraw.Draw(im).text((px,px),chr(c),font=f,fill=255,anchor='mm');return np.asarray(im)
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
reg={px:ImageFont.truetype(str(old/'selected-Sans-400.ttf'),px)for px in (32,64)}
baseline=json.load(open(old/'constrained-style.json'))['Sans'];ratios={x['key']:x['ratio'][6]for x in baseline['rows']}
result=[]
for gap in ['5-4','5-8','5-12','7-4','7-8','7-12']:
 fs={w:{px:ImageFont.truetype(str((old/f'selected-Sans-{w}.ttf') if gap==0 else(p/f'respace-{gap}-Sans-{w}.ttf')),px)for px in (32,64,128)}for w in (400,700,900)}
 rows=[]
 for i,k in enumerate(keys):
  c=0xe000+i;ink=[int(raster(fs[w][128],c,128).sum())for w in (400,700,900)]
  a={px:raster(reg[px],c,px)for px in (32,64)}
  b={px:raster(fs[900][px],c,px)for px in (32,64)}
  oldink=int(raster(ImageFont.truetype(str(old/'selected-Sans-900.ttf'),128),c,128).sum())
  rr=ratios[k]
  rows.append({'key':k,'ink':ink,'monotone':ink==sorted(ink),'massRatioVsNoto':None if rr is None else float(rr*ink[-1]/oldink),'loss32':loss(a[32],b[32]),'loss64':loss(a[64],b[64]),'baselineMassFraction':float(ink[-1]/oldink)})
 result.append({'gap':gap,'rows':rows})
 print(gap,'lost regions at 32/64px',sum(r['loss32'][0]for r in rows),sum(r['loss64'][0]for r in rows),'glyphs with loss',sum(r['loss32'][0]>0 for r in rows),sum(r['loss64'][0]>0 for r in rows),'median mass',np.median([r['massRatioVsNoto']for r in rows if r['massRatioVsNoto'] is not None]),'monotone',sum(r['monotone']for r in rows),flush=True)
(p/'respace-results.json').write_text(json.dumps(result,indent=2)+'\n')

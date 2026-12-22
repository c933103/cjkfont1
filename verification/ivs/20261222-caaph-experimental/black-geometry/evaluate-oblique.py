from pathlib import Path
import json,numpy as np
from PIL import Image,ImageFont
from scipy.ndimage import label
p=Path(__file__).parent;old=Path('/tmp/cjkfont-caaph-new1507')
keys=sorted(json.load(open(p/'root-map.json')),key=lambda k:tuple(int(v,16)for v in k.split()))
def render(f,c,px):
 mask,offset=f.getmask2(chr(c),mode='L',anchor='mm',start=(0,0))
 a=np.zeros((2*px+8,2*px+8),np.uint8);g=np.asarray(mask,dtype=np.uint8).reshape(mask.size[1],mask.size[0]);x=px+4+offset[0];y=px+4+offset[1];a[y:y+g.shape[0],x:x+g.shape[1]]=g;return a
def regions(a):
 lbl,n=label(a<128);out=set(np.concatenate((lbl[0,:],lbl[-1,:],lbl[:,0],lbl[:,-1])));return lbl,[i for i in range(1,n+1)if i not in out]
def loss(a,b):
 bl,bi=a;cl,ci=regions(b);return sum(max((np.count_nonzero((bl==i)&(cl==j))for j in ci),default=0)<max(1,int(np.ceil(np.count_nonzero(bl==i)*.2))) for i in bi if np.count_nonzero(bl==i)>=2)
sizes=(24,32,48,64,96)
prior={px:ImageFont.truetype(str(p/'geometry-Sans-900.ttf'),px)for px in sizes}
reg={px:ImageFont.truetype(str(old/'selected-Sans-400.ttf'),px)for px in sizes}
obs={g:{px:ImageFont.truetype(str(p/f'oblique-{g}-Sans-900.ttf'),px)for px in sizes}for g in (5,7,9)}
fine={g:{w:ImageFont.truetype(str(p/f'oblique-{g}-Sans-{w}.ttf'),128)for w in (700,900)}for g in (5,7,9)}
regular=ImageFont.truetype(str(old/'selected-Sans-400.ttf'),128);original=ImageFont.truetype(str(old/'selected-Sans-900.ttf'),128)
robust=ImageFont.truetype(str(p/'geometry-Sans-900.ttf'),128)
existing={x['key']:x['variant']for x in json.load(open(p/'selected-geometry.json'))}
out=[]
for i,k in enumerate(keys):
 c=0xe000+i;bases={px:regions(render(reg[px],c,px))for px in sizes};before=[loss(bases[px],render(prior[px],c,px))for px in sizes]
 baseink=int(render(original,c,128).sum());regularink=int(render(regular,c,128).sum());robustink=int(render(robust,c,128).sum());opts=[]
 for g in (5,7,9):
  ls=[loss(bases[px],render(obs[g][px],c,px))for px in sizes]
  ink=[regularink]+[int(render(fine[g][w],c,128).sum())for w in (700,900)]
  opts.append({'variant':'O'+str(g),'loss':ls,'ink':ink,'eligible':ink==sorted(ink) and ink[-1]>=.85*baseink and ink[-1]>=.95*robustink and all(a<=b for a,b in zip(ls,before)) and sum(ls)<sum(before)})
 feasible=[x for x in opts if x['eligible']]
 best=min(feasible,key=lambda x:(sum(x['loss']),-x['ink'][-1],x['variant'])) if feasible else None
 out.append({'key':k,'robust':existing[k],'before':before,'candidates':opts,'selected':best['variant']if best else existing[k],'after':best['loss']if best else before})
(p/'oblique-selection.json').write_text(json.dumps(out,indent=2,default=lambda x:x.item())+'\n')
for idx,px in enumerate(sizes):print(px,sum(r['before'][idx]for r in out),sum(r['after'][idx]for r in out))
print('accepted oblique',sum(r['selected']!=r['robust']for r in out))
for x in out:
 if x['selected']!=x['robust']:print(x['key'],x['robust'],x['selected'],x['before'],x['after'])

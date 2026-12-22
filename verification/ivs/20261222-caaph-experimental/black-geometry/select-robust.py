from pathlib import Path
import json,numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import label
p=Path(__file__).parent;r=Path('/tmp/cjkfont-caaph-clearance1533');old=Path('/tmp/cjkfont-caaph-new1507')
keys=sorted(json.load(open(p/'root-map.json')),key=lambda k:tuple(int(v,16)for v in k.split()))
variants=[0,3,5,7,9,'5-4','5-8','5-12','7-4','7-8','7-12']
sizes=[24,32,48,64,96]
def fn(v,w):
 return old/f'selected-Sans-{w}.ttf' if v==0 else r/f'{"clearance" if isinstance(v,int) else "respace"}-{v}-Sans-{w}.ttf'
def render(font,c,px,phase=(0,0)):
 im=Image.new('L',(2*px+4,2*px+4));ImageDraw.Draw(im).text((px+2+phase[0],px+2+phase[1]),chr(c),font=font,fill=255,anchor='mm');return np.asarray(im)
def regions(a):
 lbl,n=label(a<128); out=set(np.concatenate((lbl[0,:],lbl[-1,:],lbl[:,0],lbl[:,-1]))); return lbl,[i for i in range(1,n+1)if i not in out]
def loss(base,candidate):
 bl,bi=base;cl,ci=regions(candidate);failed=0;total=0
 for i in bi:
  m=bl==i;n=np.count_nonzero(m)
  if n<2:continue
  total+=1
  if max((np.count_nonzero(m&(cl==j))for j in ci),default=0)<max(1,int(np.ceil(n*.2))):failed+=1
 return failed,total
# Predeclared training: five prior sizes at two placements. No codepoint rules.
phases=[(0,0),(.5,.5)]
regular={px:ImageFont.truetype(str(fn(0,400)),px)for px in sizes}
candidates={v:{px:ImageFont.truetype(str(fn(v,900)),px)for px in sizes}for v in variants}
fine={v:{w:ImageFont.truetype(str(fn(v,w)),128)for w in (400,700,900)}for v in variants}
prev={x['key']:x['variant']for x in json.load(open(p/'previous-selected-geometry.json'))}
rows=[]
for i,k in enumerate(keys):
 c=0xe000+i
 base=[(px,a,regions(render(regular[px],c,px,a)))for px in sizes for a in phases]
 scores=[]
 for v in variants:
  losses=[loss(br,render(candidates[v][px],c,px,a))[0]for px,a,br in base]
  ink=[int(render(fine[v][w],c,128).sum())for w in (400,700,900)]
  scores.append({'variant':v,'loss':losses,'ink':ink,'monotone':ink==sorted(ink)})
 original=scores[0]
 # Hard Pareto criterion at each training sample, no global warp unless it
 # strictly improves all samples vs the best stationary geometry in aggregate
 # with zero per-sample regression and no excessive stem dilution.
 feasible=[s for s in scores if s['monotone'] and s['ink'][-1]>=.85*original['ink'][-1] and all(a<=b for a,b in zip(s['loss'],original['loss']))]
 rank=lambda s:(sum(s['loss']),max(s['loss']),-s['ink'][-1],s['variant'] if isinstance(s['variant'],int) else 100)
 stationary=min((s for s in feasible if isinstance(s['variant'],int)),key=rank)
 warp=[s for s in feasible if isinstance(s['variant'],str) and sum(s['loss'])<sum(stationary['loss']) and all(a<=b for a,b in zip(s['loss'],stationary['loss']))]
 best=min([stationary]+warp,key=rank)
 rows.append({'key':k,'previous':prev[k],'variant':best['variant'],'original':original,'selected':best,'scores':scores})
p.joinpath('selected-geometry.json').write_text(json.dumps([{'key':x['key'],'variant':x['variant']}for x in rows],indent=2)+'\n')
p.joinpath('training-results.json').write_text(json.dumps(rows,indent=2)+'\n')
for idx,(px,phase,_) in enumerate(base):
 print(px,phase,'loss',sum(x['original']['loss'][idx]for x in rows),sum(x['selected']['loss'][idx]for x in rows),flush=True)
print('changed',sum(x['variant']!=0 for x in rows),'different from previous',sum(x['variant']!=x['previous']for x in rows),'warp',sum(isinstance(x['variant'],str)for x in rows),'mean ink fraction',float(np.mean([x['selected']['ink'][-1]/x['original']['ink'][-1]for x in rows])),flush=True)

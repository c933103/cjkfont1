"""Candidate selection only: preserve white regions and require monotone ink mass."""
from pathlib import Path
import json,math
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import label
p=Path(__file__).parent
records=json.load(open(p/'calibration.json'))
keys=sorted(json.load(open(p/'root-map.json')),key=lambda k:tuple(int(v,16) for v in k.split()))
def raster(f,c,px):
 im=Image.new('L',(px*2,px*2));d=ImageDraw.Draw(im);d.text((px,px),chr(c),font=f,fill=255,anchor='mm');return np.asarray(im)
def enclosed(a):
 lbl,n=label(a<128);outer=set(np.concatenate((lbl[0,:],lbl[-1,:],lbl[:,0],lbl[:,-1])));return lbl,[i for i in range(1,n+1)if i not in outer]
def loss(base,candidate):
 bl,bi=enclosed(base);cl,ci=enclosed(candidate)
 # Every baseline enclosed white region of at least two pixels must overlap
 # a candidate enclosed region covering at least 20% of its original area.
 failed=0
 for i in bi:
  m=bl==i;n=np.count_nonzero(m)
  if n<2:continue
  if max((np.count_nonzero(m&(cl==j))for j in ci),default=0)<max(1,math.ceil(n*.2)):failed+=1
 return failed
for row in records:
 fs=[{px:ImageFont.truetype(str(p/c['font']),px) for px in (32,64,128)}for c in row['candidates']]
 opts=[]
 for i,k in enumerate(keys):
  c=0xe000+i;orig={px:raster(fs[0][px],c,px)for px in (32,64)}
  d=[]
  for j,(cand,font) in enumerate(zip(row['candidates'],fs)):
   ratio=cand['detail'][i]['inkRatio'];failed={str(px):loss(orig[px],raster(font[px],c,px))for px in (32,64)}
   ink=int(raster(font[128],c,128).sum())
   d.append({'choice':j,'ink':ink,'ratio':ratio,'loss':failed,'valid':not any(failed.values()) and (j==0 or ratio is not None)})
  opts.append(d)
 row['options']=opts
 print(row['family'],row['weight'],'valid nonbaseline',sum(any(a['valid']for a in x[1:])for x in opts),flush=True)
summary={}
for fam in ('Sans','Serif'):
 rr=[r for r in records if r['family']==fam]
 allrows=[];invalid=[];improved=0
 for i,key in enumerate(keys):
  paths={0:(0,[],0,None)}
  # State holds cost, path, last absolute alpha mass, last option index.
  for wi,row in enumerate(rr):
   nextp={}
   for opt in row['options'][i]:
    if not opt['valid']:continue
    j=opt['choice'];ratio=opt['ratio'];cost=(math.log(ratio)**2 if ratio else 0)+(0.0002 if j else 0)
    for prev,(tot,path,previous_ink,prevj) in paths.items():
     if opt['ink']<previous_ink: continue
     smooth=0 if prevj is None else .003*(prevj-j)**2
     item=(tot+cost+smooth,path+[j],opt['ink'],j)
     if j not in nextp or item[0]<nextp[j][0]:nextp[j]=item
   paths=nextp
   if not paths:break
  if not paths:
   invalid.append(key);continue
  best=min(paths.values(),key=lambda x:x[0]);path=best[1]
  if any(path):improved+=1
  allrows.append({'key':key,'path':path,'ink':[row['options'][i][j]['ink']for row,j in zip(rr,path)],'ratio':[row['options'][i][j]['ratio']for row,j in zip(rr,path)]})
 metrics=[]
 for wi,row in enumerate(rr):
  ratios=[x['ratio'][wi]for x in allrows if x['ratio'][wi] is not None];nominal=[x['inkRatio']for x in row['candidates'][0]['detail']if x['inkRatio']is not None]
  metrics.append({'weight':row['weight'],'origMedian':float(np.median(nominal)),'selectedMedian':float(np.median(ratios)),'nonbaseline':sum(x['path'][wi]!=0 for x in allrows)})
 summary[fam]={'completePaths':len(allrows),'improved':improved,'noMonotonePath':invalid,'metrics':metrics,'rows':allrows}
 print(fam,'complete',len(allrows),'improved',improved,'invalid',invalid,'metrics',metrics,flush=True)
(p/'constrained-style.json').write_text(json.dumps(summary,indent=2)+'\n')

import numpy as np,pathops,json,os
from fontTools.ttLib import TTFont
from pathlib import Path
from itertools import combinations
p=Path(os.environ['CAAPH_INPUT_DIR']);key='70CE E0101';exp=next(x['outlines'] for x in json.load(open(p/'combined-verification.json')) if x['weight']==900);cp=int(exp[key]['pua'],16)
def pts(c):
 a=[]
 for v,ps in c:
  if v==pathops.PathVerb.CLOSE:continue
  assert v in (pathops.PathVerb.MOVE,pathops.PathVerb.LINE),v
  a.append(ps[0])
 return np.asarray(a)
def dist(a,b):
 v=np.roll(b,-1,axis=0)-b
 d=a[:,None,:]-b[None,:,:]; proj=np.clip((d*v[None,:,:]).sum(axis=2)/np.maximum(1e-12,(v*v).sum(axis=1)),0,1)
 rr=(d-v[None,:,:]*proj[:,:,None]);z=(rr*rr).sum(axis=2);ia,ib=np.unravel_index(z.argmin(),z.shape);return float(z[ia,ib]**.5),a[ia].tolist(),(b[ib]+v[ib]*proj[ia,ib]).tolist()
out={}
for path in [p/'combined-Sans-500.ttf',p/'combined-Sans-700.ttf',p/'combined-Sans-900.ttf',Path('private-candidate-900.ttf'),Path('taper/private-candidate-900.ttf'),Path('gapfix/private-candidate-900.ttf')]:
 f=TTFont(path);q=pathops.Path();f.getGlyphSet()[f.getBestCmap()[cp]].draw(q.getPen());c=list(pathops.simplify(q).contours);r=[]
 for i,j in combinations(range(len(c)),2):
  a,b=pts(c[i]),pts(c[j]);d=min(dist(a,b),dist(b,a),key=lambda x:x[0]);r.append({'pair':[i,j],'bounds':[c[i].bounds,c[j].bounds],'gap':d})
 out[path.name if path.is_absolute() else str(path)]=r
print(json.dumps(out,indent=2));Path('gaps.json').write_text(json.dumps(out,indent=2)+'\n')

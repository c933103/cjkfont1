import json,collections,pathlib
from PIL import Image
rows=json.load(open('result.json')); grids=json.load(open('patterns.json')); summary=[]
for r in rows:
 cs=collections.defaultdict(lambda:[0,0,0,0,0,0]);ds=collections.defaultdict(lambda:[0,0,0]); masks={}
 for v in r['values']:
  if 'error' in v: print(r['label'],v);continue
  if v.get('dom'):
   im=Image.open(f"{r['label']}-{v['f']}-{v['s']}.png").convert('RGB'); s=v['s']; ex=[(192,32,64) if char=='#' else (255,255,255) for y in range(s) for k in ['M','J','sentinel'] for char in grids[str(s)][k][y]]; actual=[im.getpixel((v['x']+x,v['y']+y)) for y in range(s) for x in range(s*3)]; n=sum(a!=e for a,e in zip(actual,ex)); total=sum(x!=(255,255,255) for x in im.getdata()); expected=sum(x!=(255,255,255) for x in ex); inside=sum(x!=(255,255,255) for x in actual);ds[v['f']][0]+=1;ds[v['f']][1]+=int(n==0 and total==inside);ds[v['f']][2]+=n+total-inside;v['domDiff']=n;v['outside']=total-inside;v['ink']=total;v['expectedInk']=expected;continue
  k=(v['f'],v['precision']); z=cs[k];z[0]+=1;z[1]+=int(v['different']==0 and v['extra']==0);z[2]+=int(v['different']==0 and v['extra']==0 and all(c=='192,32,64' for c in v['rgb']));z[3]+=int(abs(v['advance']-v['s']*len(v['names'].split(',')))<.01);z[4]+=int(v['ink']==0);z[5]+=v['different']+v['extra']
  m=(v['f'].split('.')[0],v['precision'],v['s'],v['names']);prev=masks.setdefault(m,[]);prev.append((v['f'],v['alpha'],v['advance']));
 eq=sum(len(v)==2 and v[0][1:]==v[1][1:] for v in masks.values()); nt=sum(len(v)==2 for v in masks.values());print(r['label'],r['dpr'],'TTF/WOFF2 paired identical',eq,nt);print('canvas',dict(cs));print('dom',dict(ds))
 summary.append(dict(label=r['label'],version=r['version'],dpr=r['dpr'],canvas=[{'font':k[0],'precision':k[1],'total':v[0],'exact':v[1],'exactColor':v[2],'exactAdvance':v[3],'blank':v[4],'differingPixels':v[5]} for k,v in cs.items()],dom=[{'font':k,'total':v[0],'exact':v[1],'differingPixels':v[2]} for k,v in ds.items()],identicalFormatPairs=eq,totalFormatPairs=nt))
json.dump(summary,open('summary.json','w'),indent=2)

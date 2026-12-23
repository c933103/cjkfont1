"""Jointly select all four defective weights using only the original training grid."""
from pathlib import Path
source=Path(__file__).parent/'screen.py'
exec(compile(source.read_text().split('base={}')[0],str(source),'exec'))
base={}
for w in wts:
 raw,st=gen(w);assert hashlib.sha256(raw).hexdigest()==exp[w][key]['hash']
 path=p/f'combined-Sans-{w}.ttf';f0=TTFont(path);name=f0.getBestCmap()[cp];u=union(groups(f0,name,st))
 base[w]={'area':u.area,'top':topo(u),'bounds':u.bounds,'raster':raster(path),'cap':None}
 if w>=350:base[w]['raster'].update(json.load(open(out/f'extra-base-{w}.json')))
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def node(w,c):
 rr=c['raster'];bb=base[w]['raster']
 return (sum(bb[k]['top']==[2,2] and v['top']!=[2,2] for k,v in rr.items()),0,0,-sum(v['top']==[2,2] for v in rr.values()),round(abs(c['area']-base[w]['area'])),sum(c['cap'] or []))
def edge(a,b,wa,wb):
 if a['area']>b['area']: return (1000000,0,0,0,0,0)
 aa,bb=a['raster'],b['raster'];neg=[k for k in aa if bb[k]['ink']<aa[k]['ink']]
 fresh=sum(base[wb]['raster'][k]['ink']>=base[wa]['raster'][k]['ink'] for k in neg)
 return (0,fresh,len(neg),0,0,0)
prev=[(base[350],(0,0,0,0,0,0),[])]
for wa,w in zip((350,400,500,700),(400,500,700,900)):
 records=json.load(open(out/f'augmented-{w}.json'));assert records,w
 nxt=[]
 for c in records:
  opts=[(add(add(cost,edge(a,c,wa,w)),node(w,c)),hist+[c]) for a,cost,hist in prev]
  best=min(opts,key=lambda t:t[0]);nxt.append((c,*best))
 prev=nxt
cost,hist=min([(cost,hist) for a,cost,hist in prev],key=lambda t:t[0])
assert cost[0]<1000000,cost
result={'objective':cost,'weights':{}}
for w,c in zip((400,500,700,900),hist):
 raw,st=gen(w,c['cap']);assert hashlib.sha256(raw).hexdigest()==c['sourceHash']
 old=TTFont(p/f'combined-Sans-{w}.ttf');f=TTFont(p/f'combined-Sans-{w}.ttf');name=f.getBestCmap()[cp];g=Glyph(raw);g.expand(None);f['glyf'][name]=g;f['hmtx'][name]=(1000,g.xMin)
 file=out/f'private-augmented-{w}.ttf';f.save(file);assert raster(file)=={k:v for k,v in c['raster'].items() if not k.startswith(('prior/','second/'))};assert f.getBestCmap()==old.getBestCmap()
 for n in f.getGlyphOrder():
  if n==name:continue
  assert f['hmtx'][n]==old['hmtx'][n]
  a,b=RecordingPen(),RecordingPen();f.getGlyphSet()[n].draw(a);old.getGlyphSet()[n].draw(b);assert a.value==b.value
 result['weights'][w]={k:v for k,v in c.items() if k!='raster'}
(out/'augmented-joint.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))

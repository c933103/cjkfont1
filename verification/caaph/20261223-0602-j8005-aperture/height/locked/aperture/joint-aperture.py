from screen import *
base={}
for w in wts:
 raw,st=gen(w);assert hashlib.sha256(raw).hexdigest()==exp[w][key]['hash']
 path=p/f'combined-Sans-{w}.ttf';f=TTFont(path);name=f.getBestCmap()[cp];u=union(groups(f,name,st))
 base[w]={'raster':{**raster(path),**ras_extra(path)},'area':u.area,'bounds':u.bounds}
# Array-vectorized joint objective over all 270 training observations.
keys=list(base[350]['raster'])
baselineInk={w:np.array([base[w]['raster'][k]['ink'] for k in keys],dtype=np.int64) for w in wts}
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def node(w,c):
 rr=c['raster'];bb=base[w]['raster']
 return (sum(bb[k]['top']==[2,2] and v['top']!=[2,2] for k,v in rr.items()),0,0,-sum(v['top']==[2,2] for v in rr.values()),round(abs(c['area']-base[w]['area'])),sum(c['cap'])+sum(c['height'])+round(10*c.get('outerBottomExtra',0))+round(abs(c.get('shift',0))*10)+sum(c.get('wide') or []))
def packed(c):
 return np.array([c['raster'][k]['ink'] for k in keys])
prev=[(base[350],baselineInk[350],(0,0,0,0,0,0),[])]
counts={}
for wa,w in zip((350,400,500,700),(400,500,700,900)):
 if w==900:
  records=json.load(open(out.parent.parent/f'height-candidates-{w}.json'))
  for c in records:c['locked']=None
 elif w==700:records=json.load(open(out.parent/f'locked-candidates-{w}.json'))
 else:records=json.load(open(out/f'aperture-candidates-{w}.json'))
 counts[w]=len(records)
 nuc=baselineInk[w]>=baselineInk[wa];nxt=[]
 for c in records:
  ci=packed(c);nc=node(w,c);opts=[]
  for a,ai,cost,hist in prev:
   if a['area']>c['area']:continue
   neg=ci<ai;edge=(0,int(np.count_nonzero(neg&nuc)),int(np.count_nonzero(neg)),0,0,0)
   opts.append((add(add(cost,edge),nc),hist+[c]))
  if not opts: continue
  best=min(opts,key=lambda t:t[0]);nxt.append((c,ci,*best))
 assert nxt,w
 prev=nxt
cost,hist=min([(cost,hist) for a,ai,cost,hist in prev],key=lambda t:t[0])
result={'objective':cost,'counts':counts,'weights':{}}
for w,c in zip((400,500,700,900),hist):
 raw,st=gen(w,c['cap'],c['height'],c['locked'],c.get('shift',0),c.get('wide'));assert hashlib.sha256(raw).hexdigest()==c['sourceHash'],w
 old=TTFont(p/f'combined-Sans-{w}.ttf');f=TTFont(p/f'combined-Sans-{w}.ttf');name=f.getBestCmap()[cp];g=Glyph(raw);g.expand(None);f['glyf'][name]=g;f['hmtx'][name]=(1000,g.xMin);file=out/f'private-aperture-joint-{w}.ttf';f.save(file)
 assert {**raster(file),**ras_extra(file)}==c['raster']
 assert f.getBestCmap()==old.getBestCmap()
 for n in f.getGlyphOrder():
  if n==name:continue
  assert f['hmtx'][n]==old['hmtx'][n]
  a,b=RecordingPen(),RecordingPen();f.getGlyphSet()[n].draw(a);old.getGlyphSet()[n].draw(b);assert a.value==b.value
 result['weights'][w]={k:v for k,v in c.items() if k!='raster'}
 result['weights'][w]['actualLosses']=[k for k,v in c['raster'].items() if base[w]['raster'][k]['top']==[2,2] and v['top']!=[2,2]]
(out/'aperture-joint.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))

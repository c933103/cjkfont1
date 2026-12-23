from screen import *
from collections import Counter
base={}
for w in wts:
 raw,st=gen(w);assert hashlib.sha256(raw).hexdigest()==exp[w][key]['hash']
 path=p/f'combined-Sans-{w}.ttf';f=TTFont(path);name=f.getBestCmap()[cp];u=union(groups(f,name,st))
 base[w]={'raster':{**raster(path),**ras_extra(path)},'area':u.area,'bounds':u.bounds}
for w in (400,500,700,900):
 old=TTFont(p/f'combined-Sans-{w}.ttf');f=TTFont(p/f'combined-Sans-{w}.ttf');name=f.getBestCmap()[cp]
 raw,st=gen(w);bg=groups(f,name,st)
 prev=json.load(open(out.parent/f'augmented-{w}.json'))
 for c in prev:c['height']=[0,0]
 records=list(prev);rejected=Counter();tested=0
 pairs=[(i,i) for i in range(2,25,2)]+[(i,i+2) for i in range(2,23,2)]+[(i+2,i) for i in range(2,23,2)]
 for height in ((0,2),(0,4),(0,6),(2,0),(4,0),(6,0),(2,2),(4,2),(2,4),(4,4)):
  for cap in pairs:
   tested+=1
   # longest allowed inner stem is original length + expansion
   if max(cap)>=23.54+sum(height):rejected['trimRange']+=1;continue
   raw,st=gen(w,list(cap),list(height));g=Glyph(raw);g.expand(None);f['glyf'][name]=g;f['hmtx'][name]=(1000,g.xMin);gs=groups(f,name,st)
   if any(list(gs[i])!=list(bg[i]) for i in range(13) if i not in (5,6,7,8)):rejected['untouched']+=1;continue
   u=union(gs)
   if topo(u)!=[2,2]:rejected['topology']+=1;continue
   if u.bounds!=base[w]['bounds']:rejected['bounds']+=1;continue
   if not base[wts[wts.index(w)-1]]['area']*.93<=u.area<=base[w]['area']*1.035:rejected['vectorInk']+=1;continue
   gap=components_gap(u)
   if gap<10:rejected['componentGap']+=1;continue
   if any(overlap(gs[i],gs[j])>.01 for i in (5,6,7,8) for j in (9,10,11,12)):rejected['outerContact']+=1;continue
   if any(overlap(gs[i],gs[j])<20 for i in (5,7) for j in (6,8)):rejected['innerContact']+=1;continue
   fn=out/'scratch.ttf';f.save(fn);rr={**raster(fn),**ras_extra(fn)}
   bb=base[w]['raster'];lost=[k for k,v in rr.items() if bb[k]['top']==[2,2] and v['top']!=[2,2]]
   records.append({'height':height,'cap':cap,'area':u.area,'gap':gap,'raster':rr,'lost':lost,'sourceHash':hashlib.sha256(raw).hexdigest()})
 caps=[c for c in records if c['height']!=[0,0] and c['height']!=(0,0)]
 # all candidates preserve original training and prior holdouts; record individual floor.
 def count(c):return sum(base[w]['raster'][k]['top']==[2,2] and v['top']!=[2,2] for k,v in c['raster'].items())
 summary={'weight':w,'trials':tested,'feasibleNew':len(caps),'oldCount':len(prev),'rejected':dict(rejected),'minimumLossOld':min(map(count,prev)),'minimumLossNew':min(map(count,caps)) if caps else None}
 (out/f'height-candidates-{w}.json').write_text(json.dumps(records,separators=(',',':'))+'\n'); (out/f'height-summary-{w}.json').write_text(json.dumps(summary,indent=2)+'\n')
 print(summary,flush=True)

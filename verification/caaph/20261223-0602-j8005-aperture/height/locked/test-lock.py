from screen import *
from collections import Counter
base={}
for w in wts:
 raw,st=gen(w);assert hashlib.sha256(raw).hexdigest()==exp[w][key]['hash']
 path=p/f'combined-Sans-{w}.ttf';f=TTFont(path);name=f.getBestCmap()[cp];u=union(groups(f,name,st))
 base[w]={'raster':{**raster(path),**ras_extra(path)},'area':u.area,'bounds':u.bounds}
for w in (400,500,700):
 old=TTFont(p/f'combined-Sans-{w}.ttf');f=TTFont(p/f'combined-Sans-{w}.ttf');name=f.getBestCmap()[cp]
 raw,st=gen(w);bg=groups(f,name,st);baselineCaps=[x['cap'] for x in st]
 prev=json.load(open(out.parent/f'height-candidates-{w}.json'))
 for c in prev:c['locked']=None
 records=list(prev);rejected=Counter();tested=0
 values=range(4,21,2) if w==400 else range(8,25,2)
 pairs=[(i,i) for i in values]+[(i,i+2) for i in values if i+2<=max(values)]+[(i+2,i) for i in values if i+2<=max(values)]
 heights=((0,0),(2,0),(0,2),(2,2)) if w==400 else ((2,2),(4,2),(2,4),(4,4),(6,0),(0,6))
 extras=(.4,.8,1.2) if w==400 else (0,)
 for height in heights:
  for extra in extras:
   locked=list(baselineCaps);locked[12]+=extra
   for cap in pairs:
    tested+=1
    if max(cap)>=23.54+sum(height):rejected['trimRange']+=1;continue
    raw,st=gen(w,list(cap),list(height),locked);g=Glyph(raw);g.expand(None);f['glyf'][name]=g;f['hmtx'][name]=(1000,g.xMin);gs=groups(f,name,st)
    changedAllowed=(5,6,7,8,12) if extra else (5,6,7,8)
    if any(list(gs[i])!=list(bg[i]) for i in range(13) if i not in changedAllowed):rejected['untouched']+=1;continue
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
    records.append({'height':height,'cap':cap,'locked':locked,'outerBottomExtra':extra,'area':u.area,'gap':gap,'raster':rr,'lost':lost,'sourceHash':hashlib.sha256(raw).hexdigest()})
 new=[c for c in records if c['locked'] is not None]
 def count(c):return sum(base[w]['raster'][k]['top']==[2,2] and v['top']!=[2,2] for k,v in c['raster'].items())
 summary={'weight':w,'trials':tested,'feasibleNew':len(new),'oldCount':len(prev),'rejected':dict(rejected),'minimumLossOld':min(map(count,prev)),'minimumLossNew':min(map(count,new)) if new else None}
 (out/f'locked-candidates-{w}.json').write_text(json.dumps(records,separators=(',',':'))+'\n'); (out/f'locked-summary-{w}.json').write_text(json.dumps(summary,indent=2)+'\n')
 print(summary,flush=True)

from screen import *
from collections import Counter
base={}
for w in (350,400,500):
 raw,st=gen(w);assert hashlib.sha256(raw).hexdigest()==exp[w][key]['hash']
 path=p/f'combined-Sans-{w}.ttf';f=TTFont(path);name=f.getBestCmap()[cp];u=union(groups(f,name,st))
 base[w]={'raster':{**raster(path),**ras_extra(path)},'area':u.area,'bounds':u.bounds}
for w in (400,500):
 f=TTFont(p/f'combined-Sans-{w}.ttf');name=f.getBestCmap()[cp]
 raw,st=gen(w);bg=groups(f,name,st)
 records=json.load(open(out.parent/f'locked-candidates-{w}.json'))
 for c in records:c['shift']=0;c['wide']=None
 def losses(c):return [k for k,v in base[w]['raster'].items() if v['top']==[2,2] and c['raster'][k]['top']!=[2,2]]
 seeds=[c for c in records if len(losses(c))==1]
 if w==400:
  # Representative across all three original loss types, cap/height/weight-support cases.
  groupsBy={}
  for c in sorted(seeds,key=lambda x:(len(losses(x)),-sum(v['top']==[2,2] for v in x['raster'].values()),abs(x['area']-base[w]['area']))):
   key=(losses(c)[0],tuple(c['height']),c.get('outerBottomExtra',0))
   if key not in groupsBy:groupsBy[key]=c
  seeds=list(groupsBy.values())[:18]
 options=[(x,None) for x in (-3,-2,-1.5,-1,-.5,.5,1,1.5,2,3)] if w==400 else [(0,x) for x in ([1,1],[2,2],[3,3],[4,4],[1,3],[3,1],[2,4],[4,2])]
 rejected=Counter();tested=0;new=[]
 for seed in seeds:
  for shift,wide in options:
   tested+=1
   raw,st=gen(w,seed['cap'],seed['height'],seed['locked'],shift,wide);g=Glyph(raw);g.expand(None);f['glyf'][name]=g;f['hmtx'][name]=(1000,g.xMin);gs=groups(f,name,st)
   allowed=(5,6,7,8,12) if shift else (5,6,7,8)
   if any(list(gs[i])!=list(bg[i]) for i in range(13) if i not in allowed):rejected['untouched']+=1;continue
   u=union(gs)
   if topo(u)!=[2,2]:rejected['topology']+=1;continue
   if u.bounds!=base[w]['bounds']:rejected['bounds']+=1;continue
   if not base[350 if w==400 else 400]['area']*.93<=u.area<=base[w]['area']*1.035:rejected['vectorInk']+=1;continue
   gap=components_gap(u)
   if gap<10:rejected['componentGap']+=1;continue
   if any(overlap(gs[i],gs[j])>.01 for i in (5,6,7,8) for j in (9,10,11,12)):rejected['outerContact']+=1;continue
   if any(overlap(gs[i],gs[j])<20 for i in (5,7) for j in (6,8)):rejected['innerContact']+=1;continue
   if any(overlap(gs[12],gs[i])<20 for i in (9,11)):rejected['outerFrameContact']+=1;continue
   fn=out/'scratch.ttf';f.save(fn);rr={**raster(fn),**ras_extra(fn)}
   bb=base[w]['raster'];lost=[k for k,v in rr.items() if bb[k]['top']==[2,2] and v['top']!=[2,2]]
   new.append({'height':seed['height'],'cap':seed['cap'],'locked':seed['locked'],'outerBottomExtra':seed.get('outerBottomExtra',0),'shift':shift,'wide':wide,'area':u.area,'gap':gap,'raster':rr,'lost':lost,'sourceHash':hashlib.sha256(raw).hexdigest()})
 records.extend(new)
 summary={'weight':w,'seeds':len(seeds),'trials':tested,'feasibleNew':len(new),'rejected':dict(rejected),'minimumLossNew':min(map(lambda c:len(losses(c)),new)) if new else None,'oldFloor':1}
 (out/f'aperture-candidates-{w}.json').write_text(json.dumps(records,separators=(',',':'))+'\n');(out/f'aperture-summary-{w}.json').write_text(json.dumps(summary,indent=2)+'\n')
 print(summary,flush=True)

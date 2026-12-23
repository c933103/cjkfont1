"""Distinguish heavy bridges between verified thin stroke groups from internal pair contacts."""
import json,os
from pathlib import Path
from collections import defaultdict
root=Path(__file__).parent
source=json.load(open(Path(os.environ['CAAPH_AUDIT_DIR'])/'new-contacts.json'))
native=json.load(open(Path(os.environ['CAAPH_AUDIT_DIR'])/'native-topology-audit.json'))
ref={x['key']:x for x in native['summary']['thinMatchHeavyMismatch']}
def parts(n,edges):
 parent=list(range(n))
 def find(x):
  while x!=parent[x]:
   parent[x]=parent[parent[x]];x=parent[x]
  return x
 for a,b in edges:
  a,b=find(a),find(b)
  if a!=b:parent[b]=a
 d=defaultdict(list)
 for i in range(n):d[find(i)].append(i)
 return sorted(d.values())
def edges(ws,w):return [tuple(map(int,k.split(':'))) for k in ws[str(w)]['pairAreas']]
rows=[]
for k,ws in source['sourceWitness'].items():
 n=ws['100']['strokeCount'];assert all(v['strokeCount']==n for v in ws.values())
 a,b=parts(n,edges(ws,100)),parts(n,edges(ws,300));r=ref[k];top=r['referenceTopology']['fg4_bg8']
 valid=a==b and len(a)==top[0]
 row={'key':k,'label':r['label'],'reference':top,'thinGroups100':a,'thinGroups300':b,'stableAndCountMatches':valid,'byWeight':{}}
 if valid:
  label={i:j for j,g in enumerate(a) for i in g};thin=set(edges(ws,100))|set(edges(ws,300))
  for w in (700,900):
   pairs=ws[str(w)]['pairAreas'];fresh={p:v for p,v in pairs.items() if tuple(map(int,p.split(':'))) not in thin}
   cross=defaultdict(list);internal={}
   for p,v in fresh.items():
    i,j=map(int,p.split(':'));a1,b1=sorted((label[i],label[j]))
    if a1==b1:internal[p]=v
    else:cross[f'{a1}:{b1}'].append([p,v])
   actual=parts(n,edges(ws,w));vec=r['vector'][str(w)]['topology']
   row['byWeight'][str(w)]={'crossGroup':dict(cross),'withinGroup':internal,'heavyGroups':actual,'actualTopology':vec,'graphCountMatchesVector':len(actual)==vec[0],'bridgesResolvedBaselineLoss':len(a)-len(actual)}
 rows.append(row)
qual=[x for x in rows if x['stableAndCountMatches']]
single=[]
for x in qual:
 for w,z in x['byWeight'].items():
  if z['graphCountMatchesVector'] and len(z['crossGroup'])==1 and z['bridgesResolvedBaselineLoss']==1:
   single.append({'key':x['key'],'label':x['label'],'weight':w,'reference':x['reference'],'actual':z['actualTopology'],'groupBridge':z['crossGroup'],'extraInternalCount':len(z['withinGroup'])})
summary={'suspects':len(rows),'qualifiedThinPartitions':len(qual),'weightsWithCrossGroupBridges':{w:sum(bool(x['byWeight'][w]['crossGroup']) for x in qual) for w in ('700','900')},'weightsGraphCountMatchesVector':{w:sum(x['byWeight'][w]['graphCountMatchesVector'] for x in qual) for w in ('700','900')},'singleSeparatedGroupBridge':single,'caution':'Graph uses positive pairwise stroke overlap, not contour touching or multiple contours within one stroke. Equal count and stable partition are necessary screening conditions, not proof of shape fidelity. Internal new contacts can create/destroy counters without changing foreground component count; evaluate independently against the reference.'}
(root/'contact-graph.json').write_text(json.dumps({'summary':summary,'rows':rows},indent=2)+'\n')
print(json.dumps(summary,indent=2))

"""Locate heavy-weight new pairwise stroke overlaps in chart-topology suspects."""
from pathlib import Path
import json,sys,os,subprocess,struct,hashlib,collections,itertools
from fontTools.ttLib import TTFont
import pathops
p=Path(sys.argv[1]);out=Path(__file__).parent
native=json.load(open(out/'native-topology-audit.json'));keys=[x['key'] for x in native['summary']['thinMatchHeavyMismatch']]
r=json.load(open(p/'root-map.json'));geometry={x['key']:x['selected']['choice'] for x in json.load(open(p/'phase-selected.json'))}
cal=json.load(open(p/'calibration.json'));choices=json.load(open(p/'constrained-style.json'))
wts=(100,300,700,900); expected={x['weight']:x['outlines'] for x in json.load(open(p/'combined-verification.json'))}
data=(' '.join(r[k]['id'] for k in keys)+'\n').encode()+(p/'strokes.tsv').read_bytes()
results={k:{} for k in keys}; verified=0
def inter(a,b):
 if a is None or b is None:return 0
 ax,ay,aX,aY=a.bounds;bx,by,bX,bY=b.bounds
 if min(aX,bX)<=max(ax,bx) or min(aY,bY)<=max(ay,by):return 0
 return pathops.op(a,b,pathops.PathOp.INTERSECTION).area
for w in wts:
 wi=(100,300,350,400,500,700,900).index(w)
 row=next(x for x in cal if x['family']=='Sans' and x['weight']==w);paths={x['key']:x['path'][wi] for x in choices['Sans']['rows']}
 opts={r[k]['source']:{'scale':row['candidates'][paths[k]]['scale'],'densityPenalty':row['candidates'][paths[k]]['densityPenalty']} for k in keys}
 for k in keys:
  choice=geometry[k];oblique=isinstance(choice,str) and choice.startswith('O')
  g,shift=(int(choice[1:]),0) if oblique else (map(int,choice.split('-')) if '-' in str(choice) else (int(choice),0))
  if w<=400:g=shift=0
  opts[r[k]['source']].update(clearance=g,shift=shift,oblique=int(oblique))
 pr=subprocess.run(['node',str(out/'group-engine.cjs'),'Sans',str(w)],input=data,env={**os.environ,'NODE_PATH':os.environ['CAAPH_KAGE_NODE_PATH'],'CAAPH_OVERRIDES':json.dumps(opts)},capture_output=True,check=True)
 records=[];gr=[]
 for l in pr.stderr.decode().splitlines():
  x=json.loads(l)
  if x['stroke']==0 and gr:records.append(gr);gr=[]
  gr.append(x)
 if gr:records.append(gr)
 assert len(records)==len(keys),(w,len(records),len(keys))
 f=TTFont(p/f'combined-Sans-{w}.ttf');off=0
 for k,st in zip(keys,records):
  n=struct.unpack_from('>I',pr.stdout,off)[0];off+=4;b=pr.stdout[off:off+n];off+=n;hash0=hashlib.sha256(b).hexdigest()
  assert hash0==expected[w][k]['hash'],(w,k,hash0,expected[w][k]['hash'])
  verified+=1;name=f.getBestCmap()[int(expected[w][k]['pua'],16)];path=pathops.Path();f.getGlyphSet()[name].draw(path.getPen());cs=list(path.contours)
  assert len(cs)==st[-1]['contours'][1]
  gs=[]
  for z in st:
   pp=pathops.Path()
   for c in cs[slice(*z['contours'])]:pp.addPath(c)
   gs.append(pathops.simplify(pp) if len(pp) else None)
  aa={}
  for i,j in itertools.combinations(range(len(gs)),2):
   area=inter(gs[i],gs[j])
   if area>.01:aa[f'{i}:{j}']=round(area,4)
  results[k][w]={'glyphHash':hash0,'strokeCount':len(st),'pairAreas':aa}
 assert off==len(pr.stdout)
 print(w,'verified',len(keys),flush=True)
summary=[]
for k,ws in results.items():
 thin=set(ws[100]['pairAreas'])|set(ws[300]['pairAreas'])
 new={}
 for w in (700,900):
  new[w]={p:a for p,a in ws[w]['pairAreas'].items() if p not in thin}
 summary.append({'key':k,'newPairs':new,'pairCounts':{w:len(v['pairAreas']) for w,v in ws.items()},'maxNew900':max(new[900].values(),default=0)})
summary.sort(key=lambda x:-x['maxNew900'])
report={'verifiedGlyphs':verified,'suspects':len(keys),'suspectsWithNewPair700':sum(bool(x['newPairs'][700]) for x in summary),'suspectsWithNewPair900':sum(bool(x['newPairs'][900]) for x in summary),'newPairCount700':sum(len(x['newPairs'][700]) for x in summary),'newPairCount900':sum(len(x['newPairs'][900]) for x in summary),'rows':summary,'warning':'Flattened stroke-pair overlap is an evidence-ranked screen. Pairwise areas can double count ink; topology and chart geometry must establish intended versus erroneous contacts. No blanket automated shape change.'}
(out/'new-contacts.json').write_text(json.dumps({'summary':report,'sourceWitness':results},indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k!='rows'},indent=2));print([(x['key'],len(x['newPairs'][900]),x['maxNew900']) for x in summary[:10]])

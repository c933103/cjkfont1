"""Public numeric topology audit of 109 experimental forms; no chart raster exported."""
from pathlib import Path
import json,sys,hashlib,collections
from fontTools.ttLib import TTFont
import pathops, fitz, numpy as np
from scipy.ndimage import label,find_objects
p=Path(sys.argv[1]); pdf=Path(sys.argv[2]); ivd=Path(sys.argv[3]); out=Path(__file__).parent
rows=json.load(open(p/'phase-selected.json'));wts=[100,300,350,400,500,700,900]
mapping={a.strip():c.strip() for l in ivd.read_text().splitlines() if '; CAAPH;' in l for a,b,c in [l.split(';')]}
ref=fitz.open(pdf);words=[(pg,pg.get_text('words')) for pg in ref]
def topology(m):
 fg,n=label(m); bg,k=label(~m)
 return [n,sum(bool(s[0].start and s[1].start and s[0].stop<m.shape[0] and s[1].stop<m.shape[1]) for s in find_objects(bg))]
fonts={w:TTFont(p/f'combined-Sans-{w}.ttf') for w in wts}
result=[]
for i,r in enumerate(rows):
 key=r['key'];identifier=mapping[key];selector=key.split()[1]; found=[]
 for pg,ws in words:
  for a in ws:
   if a[4]!=identifier:continue
   match=[q for q in ws if q[4]==selector and abs(q[0]-a[0])<3 and abs(q[1]-(a[1]-12))<3]
   if match:found.append((pg,match[0]))
 if len(found)!=1:
  result.append({'key':key,'label':identifier,'status':'ambiguous chart location','matches':len(found)});continue
 pg,q=found[0];mid=(q[0]+q[2])/2;y=q[1];rect=fitz.Rect(mid-20,y-30,mid+20,y-1)
 px=pg.get_pixmap(matrix=fitz.Matrix(8,8),clip=rect,colorspace=fitz.csGRAY,alpha=False); im=np.frombuffer(px.samples,dtype=np.uint8).reshape(px.height,px.width)
 tops={str(t):topology(im<t) for t in (64,128,192)};mask=im<192
 boundary=bool(mask[0,:].any() or mask[-1,:].any() or mask[:,0].any() or mask[:,-1].any())
 stable=len(set(tuple(x) for x in tops.values()))==1 and not boundary and sum(tops['128'])>0
 r0={'key':key,'label':identifier,'page':pg.number+1,'clip':list(rect),'referenceTopology':tops,'boundaryInk':boundary,'stable':stable,'vector':{}}
 for w,f in fonts.items():
  name=f.getBestCmap()[0xe000+i];path=pathops.Path();f.getGlyphSet()[name].draw(path.getPen());g=pathops.simplify(path);t=[sum(not c.clockwise for c in g.contours),sum(c.clockwise for c in g.contours)]
  r0['vector'][str(w)]={'topology':t,'filledArea':round(g.area,4),'match':stable and t==tops['128']}
 if stable:
  matches=[w for w in wts if r0['vector'][str(w)]['match']]
  r0['thinMatchHeavyMismatch']=100 in matches and 300 in matches and any(w not in matches for w in (700,900))
  r0['allWeightsMatch']=len(matches)==len(wts)
 result.append(r0)
good=[r for r in result if r.get('stable')]
sus=[r for r in good if r['thinMatchHeavyMismatch']]
summary={'pdfSha256':hashlib.sha256(pdf.read_bytes()).hexdigest(),'ivdSha256':hashlib.sha256(ivd.read_bytes()).hexdigest(),'referenceRows':len(result),'stableReferenceRows':len(good),'unstableOrAmbiguous':len(result)-len(good),'matchesByWeight':{w:sum(r['vector'][str(w)]['match'] for r in good) for w in wts},'allWeightsMatch':sum(r['allWeightsMatch'] for r in good),'thinMatchHeavyMismatch':[{k:r[k] for k in ('key','label','referenceTopology','vector')} for r in sus],'caution':'Component and hole counts are screening evidence, not proof of glyph identity or correctness. Chart font style and resolution can differ; no candidate automatically accepted.'}
(out/'topology-audit.json').write_text(json.dumps({'summary':summary,'rows':result},indent=2)+'\n')
print(json.dumps({k:v for k,v in summary.items() if k!='thinMatchHeavyMismatch'},indent=2))
print('Thin match/heavy mismatch:',[(r['key'],r['label'],r['referenceTopology']['128'],[r['vector'][str(w)]['topology'] for w in wts]) for r in sus])

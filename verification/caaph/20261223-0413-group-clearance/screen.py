"""J8117 Bold: reference-specific detached clearance, paired with accepted-limited Black candidate."""
from pathlib import Path
import os,json,hashlib,subprocess,struct
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph
from fontTools.pens.recordingPen import RecordingPen
import pathops,freetype,numpy as np
from scipy.ndimage import label,find_objects
from PIL import Image,ImageDraw
out=Path(__file__).parent;p=Path(os.environ['CAAPH_INPUT_DIR']);key='70CE E0101';wts=(100,300,350,400,500,700,900)
roots=json.load(open(p/'root-map.json'));cal=json.load(open(p/'calibration.json'));choices=json.load(open(p/'constrained-style.json'));exp={x['weight']:x['outlines'] for x in json.load(open(p/'combined-verification.json'))};cp=int(exp[900][key]['pua'],16)
assert freetype.version()==(2,13,3)
def gen(w,cap=None):
 row=next(x for x in cal if x['family']=='Sans' and x['weight']==w);idx=next(x['path'][wts.index(w)] for x in choices['Sans']['rows'] if x['key']==key)
 cfg={'scale':row['candidates'][idx]['scale'],'densityPenalty':row['candidates'][idx]['densityPenalty'],'clearance':0,'shift':0,'oblique':0}
 if cap is not None:cfg['cap']=cap
 q=subprocess.run(['node',str(out/'cap-engine.cjs'),'Sans',str(w)],input=(roots[key]['id']+'\n').encode()+(p/'strokes.tsv').read_bytes(),env={**os.environ,'NODE_PATH':os.environ['CAAPH_KAGE_NODE_PATH'],'CAAPH_OVERRIDES':json.dumps({roots[key]['source']:cfg})},check=False,capture_output=True)
 if q.returncode: raise RuntimeError(q.stderr.decode())
 assert struct.unpack_from('>I',q.stdout)[0]==len(q.stdout)-4
 return q.stdout[4:],[json.loads(l) for l in q.stderr.decode().splitlines()]
def groups(f,n,st):
 p=pathops.Path();f.getGlyphSet()[n].draw(p.getPen());cs=list(p.contours);assert len(cs)==st[-1]['contours'][1]
 res=[]
 for s in st:
  a=pathops.Path()
  for c in cs[slice(*s['contours'])]:a.addPath(c)
  res.append(a)
 return res
def union(gs):
 p=pathops.Path()
 for g in gs:p.addPath(g)
 return pathops.simplify(p)
def topo(g):return [sum(not c.clockwise for c in g.contours),sum(c.clockwise for c in g.contours)]
def overlap(a,b):return pathops.op(pathops.simplify(a),pathops.simplify(b),pathops.PathOp.INTERSECTION).area
def raster(path):
 f=freetype.Face(str(path));m=freetype.Matrix(65536,0,0,65536);d={}
 for px in (12,16,24,32,48,64,96,128):
  for i,ph in enumerate(((0,0),(16,48),(48,16))):
   for mode,flag in [('default',freetype.FT_LOAD_DEFAULT),('unhinted',freetype.FT_LOAD_NO_HINTING),('light',freetype.FT_LOAD_TARGET_LIGHT)]:
    f.set_pixel_sizes(0,px);f.set_transform(m,freetype.Vector(*ph));f.load_char(cp,flag|freetype.FT_LOAD_RENDER);b=f.glyph.bitmap;raw=np.array(b.buffer,dtype=np.uint8).reshape(b.rows,abs(b.pitch))[:,:b.width];mask=np.pad(raw>127,1);_,n=label(mask);bg,_=label(~mask);h=sum(bool(s[0].start and s[1].start and s[0].stop<mask.shape[0] and s[1].stop<mask.shape[1]) for s in find_objects(bg));d[f'{px}/{mode}/{i}']={'ink':int(raw.sum()),'top':[n,h]}
 return d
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

from itertools import combinations,product
def gaps(u):
 cs=list(u.contours)
 return sorted(min(dist(pts(cs[i]),pts(cs[j])),dist(pts(cs[j]),pts(cs[i])),key=lambda x:x[0])[0] for i,j in combinations(range(len(cs)),2))
base={}
for w in wts:
 raw,st=gen(w);assert hashlib.sha256(raw).hexdigest()==exp[w][key]['hash']
 path=p/f'combined-Sans-{w}.ttf'; f0=TTFont(path);name=f0.getBestCmap()[cp];u=union(groups(f0,name,st))
 base[w]={'area':u.area,'top':topo(u),'gap':gaps(u),'bounds':u.bounds,'raster':raster(path)}
old=TTFont(p/'combined-Sans-700.ttf');f=TTFont(p/'combined-Sans-700.ttf');name=f.getBestCmap()[cp]; raw,st=gen(700);bg=groups(f,name,st)
blackPath=Path(os.environ['CAAPH_PREVIOUS_DIR'])/'gapfix/private-candidate-900.ttf'
black=TTFont(blackPath);raw9,st9=gen(900,[4,8,.25,2,.5]);assert hashlib.sha256(raw9).hexdigest()=='0786859f3c27cc4641cf2dd666ed08c42c5ee0ccfd4ba14c659632c882e7f294'
blackUnion=union(groups(black,name,st9));blackRaster=raster(blackPath)
records=[];rejected={};trials=0
def reject(reason):rejected[reason]=rejected.get(reason,0)+1
# Modify only the two detached stroke starts and upper stem end if needed.
# Prefer minimal local displacement; a 12-unit gap is a screen, not universal typography threshold.
for c in product((0,1,2),(0,2,4,6),(0,.15,.25),(0,1,2),(0,)):
 cap=list(c);trials+=1;raw,st=gen(700,cap);g=Glyph(raw);g.expand(None);f['glyf'][name]=g;f['hmtx'][name]=(1000,g.xMin);gs=groups(f,name,st)
 if any(list(gs[i])!=list(bg[i]) for i in range(10) if i not in (5,6,7)):reject('untouched');continue
 u=union(gs)
 if topo(u)!=[4,0]:reject('topology');continue
 if u.bounds!=base[700]['bounds']:reject('bounds');continue
 if u.area<base[500]['area'] or blackUnion.area<u.area:reject('vectorInk');continue
 gg=gaps(u)
 if min(gg)<12:reject('detachedGap');continue
 file=out/'scratch.ttf';f.save(file);rr=raster(file)
 lost=[k for k,v in rr.items() if base[700]['raster'][k]['top']==[4,0] and v['top']!=[4,0]]
 fresh=[];neg=[]
 for k,v in rr.items():
  oldpair=(base[700]['raster'][k]['ink']-base[500]['raster'][k]['ink'],blackRaster[k]['ink']-base[700]['raster'][k]['ink'])
  newpair=(v['ink']-base[500]['raster'][k]['ink'],blackRaster[k]['ink']-v['ink'])
  for i,(a,b) in enumerate(zip(oldpair,newpair)):
   if b<0:
    neg.append([k,i,b])
    if a>=0:fresh.append([k,i,b])
 records.append({'cap':cap,'area':u.area,'gaps':gg,'raster':rr,'lost':lost,'fresh':fresh,'negative':neg,'sourceHash':hashlib.sha256(raw).hexdigest()})
summary={'key':key,'tested':trials,'feasible':len(records),'rejected':rejected,'baseline':{w:{k:v for k,v in d.items() if k!='raster'} for w,d in base.items()},'limitedBlack':{'area':blackUnion.area,'gaps':gaps(blackUnion)}}
if records:
 best=min(records,key=lambda x:(len(x['lost']),len(x['fresh']),len(x['negative']),-sum(v['top']==[4,0] for v in x['raster'].values()),abs(x['area']-base[700]['area']),sum(x['cap'])))
 raw,st=gen(700,best['cap']);assert hashlib.sha256(raw).hexdigest()==best['sourceHash'];g=Glyph(raw);g.expand(None);f['glyf'][name]=g;f['hmtx'][name]=(1000,g.xMin);file=out/'private-candidate-700.ttf';f.save(file);assert raster(file)==best['raster']
 for n in f.getGlyphOrder():
  if n==name:continue
  assert f['hmtx'][n]==old['hmtx'][n]
  a,b=RecordingPen(),RecordingPen();f.getGlyphSet()[n].draw(a);old.getGlyphSet()[n].draw(b);assert a.value==b.value
 assert f.getBestCmap()==old.getBestCmap()
 summary['selected']={k:v for k,v in best.items() if k!='raster'}
 summary['matchCount']={m:[sum(v['top']==[4,0] for k,v in base[700]['raster'].items() if m in k),sum(v['top']==[4,0] for k,v in best['raster'].items() if m in k)] for m in ('default','unhinted','light')}
(out/'candidates.json').write_text(json.dumps(records,indent=1)+'\n')
(out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))

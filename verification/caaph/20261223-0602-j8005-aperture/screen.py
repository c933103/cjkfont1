"""J8117 Bold: reference-specific detached clearance, paired with accepted-limited Black candidate."""
from pathlib import Path
import os,json,hashlib,subprocess,struct
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph
from fontTools.pens.recordingPen import RecordingPen
import pathops,freetype,numpy as np
from scipy.ndimage import label,find_objects
from PIL import Image,ImageDraw
out=Path(__file__).parent;p=Path(os.environ['CAAPH_INPUT_DIR']);key='555A E0107';wts=(100,300,350,400,500,700,900)
roots=json.load(open(p/'root-map.json'));cal=json.load(open(p/'calibration.json'));choices=json.load(open(p/'constrained-style.json'));exp={x['weight']:x['outlines'] for x in json.load(open(p/'combined-verification.json'))};cp=int(exp[900][key]['pua'],16)
assert freetype.version()==(2,13,3)
def gen(w,cap=None):
 row=next(x for x in cal if x['family']=='Sans' and x['weight']==w);idx=next(x['path'][wts.index(w)] for x in choices['Sans']['rows'] if x['key']==key)
 cfg={'scale':row['candidates'][idx]['scale'],'densityPenalty':row['candidates'][idx]['densityPenalty'],'clearance':0,'shift':0,'oblique':0}
 if w>400:cfg.update(clearance=5.4 if w==500 else 9,oblique=0)
 if cap is not None:cfg['innerTerminalTrim']=cap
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


from itertools import product
def components_gap(u):
 areas=[pathops.simplify(c) for c in u.contours if not c.clockwise]
 assert len(areas)==2
 a,b=areas;return min(dist(pts(list(a.contours)[0]),pts(list(b.contours)[0])),dist(pts(list(b.contours)[0]),pts(list(a.contours)[0])),key=lambda x:x[0])[0]
base={}
for w in wts:
 raw,st=gen(w);assert hashlib.sha256(raw).hexdigest()==exp[w][key]['hash'],w
 path=p/f'combined-Sans-{w}.ttf'; f0=TTFont(path);name=f0.getBestCmap()[cp];u=union(groups(f0,name,st))
 base[w]={'area':u.area,'top':topo(u),'bounds':u.bounds,'raster':raster(path)}

from itertools import product
for w in (400,500,700,900):
 old=TTFont(p/f'combined-Sans-{w}.ttf');f=TTFont(p/f'combined-Sans-{w}.ttf');name=f.getBestCmap()[cp];raw,st=gen(w);bg=groups(f,name,st)
 records=[];rej={};trials=0
 def reject(r):rej[r]=rej.get(r,0)+1
 for cap in product((2,4,6,8,10,12,14,16,18,20),(2,4,6,8,10,12,14,16,18,20)):
  trials+=1;raw,st=gen(w,list(cap));g=Glyph(raw);g.expand(None);f['glyf'][name]=g;f['hmtx'][name]=(1000,g.xMin);gs=groups(f,name,st)
  if any(list(gs[i])!=list(bg[i]) for i in range(13) if i not in (5,7)):reject('untouched');continue
  u=union(gs)
  if topo(u)!=[2,2]:reject('topology');continue
  if u.bounds!=base[w]['bounds']:reject('bounds');continue
  if u.area<base[wts[wts.index(w)-1]]['area']*.93:reject('vectorInk');continue
  gap=components_gap(u)
  if gap<10:reject('componentGap');continue
  if any(overlap(gs[i],gs[12])>.01 or overlap(gs[i],gs[8])<20 for i in (5,7)):reject('pair');continue
  file=out/'scratch.ttf';f.save(file);rr=raster(file)
  lost=[k for k,v in rr.items() if base[w]['raster'][k]['top']==[2,2] and v['top']!=[2,2]]
  neg=[k for k,v in rr.items() if v['ink']<base[wts[wts.index(w)-1]]['raster'][k]['ink']]
  fresh=[k for k in neg if base[w]['raster'][k]['ink']>=base[wts[wts.index(w)-1]]['raster'][k]['ink']]
  records.append({'cap':cap,'area':u.area,'gap':gap,'raster':rr,'lost':lost,'negative':neg,'fresh':fresh,'sourceHash':hashlib.sha256(raw).hexdigest()})
 summary={'key':key,'weight':w,'tested':trials,'feasible':len(records),'rejected':rej,'baseline':{w:{k:v for k,v in d.items() if k!='raster'} for w,d in base.items()}}
 if records:
  best=min(records,key=lambda x:(len(x['lost']),len(x['fresh']),len(x['negative']),-sum(v['top']==[2,2] for v in x['raster'].values()),abs(x['area']-base[w]['area']),sum(x['cap'])))
  raw,st=gen(w,list(best['cap']));assert hashlib.sha256(raw).hexdigest()==best['sourceHash'];g=Glyph(raw);g.expand(None);f['glyf'][name]=g;f['hmtx'][name]=(1000,g.xMin);file=out/f'private-candidate-{w}.ttf';f.save(file);assert raster(file)==best['raster']
  for n in f.getGlyphOrder():
   if n==name:continue
   assert f['hmtx'][n]==old['hmtx'][n]
   a,b=RecordingPen(),RecordingPen();f.getGlyphSet()[n].draw(a);old.getGlyphSet()[n].draw(b);assert a.value==b.value
  assert f.getBestCmap()==old.getBestCmap()
  summary['selected']={k:v for k,v in best.items() if k!='raster'}
  summary['matchCount']={m:[sum(v['top']==[2,2] for k,v in base[w]['raster'].items() if m in k),sum(v['top']==[2,2] for k,v in best['raster'].items() if m in k)] for m in ('default','unhinted','light')}
 (out/f'candidates-{w}.json').write_text(json.dumps(records,indent=1)+'\n');(out/f'summary-{w}.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2),flush=True)

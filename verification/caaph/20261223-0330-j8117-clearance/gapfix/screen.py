"""J8117 exact-source two separated starts. Public metrics only."""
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
baseline={}
for w in wts:
 raw,st=gen(w);assert hashlib.sha256(raw).hexdigest()==exp[w][key]['hash'];f=TTFont(p/f'combined-Sans-{w}.ttf');name=f.getBestCmap()[cp];g=groups(f,name,st);u=union(g);baseline[w]={'area':u.area,'topology':topo(u),'bounds':u.bounds,'raster':raster(p/f'combined-Sans-{w}.ttf')}
f=TTFont(p/'combined-Sans-900.ttf');old=TTFont(p/'combined-Sans-900.ttf');raw,st=gen(900);bg=groups(f,name,st);contact=sum(overlap(bg[i],bg[j]) for i,j in [(2,6),(5,7)]);records=[];trials=0;rej={}
def reject(x):rej[x]=rej.get(x,0)+1
for d6 in (4,6):
 for d7 in (8,10):
  for d5 in (2,4,6):
   for tail in (.2,.35,.5):
    cap=[d6,d7,.25,d5,tail];trials+=1;raw,st=gen(900,cap);g=Glyph(raw);g.expand(None);f['glyf'][name]=g;f['hmtx'][name]=(1000,g.xMin);gs=groups(f,name,st)
    if any(list(gs[i])!=list(bg[i]) for i in range(10) if i not in (5,6,7)):reject('untouched');continue
    u=union(gs)
    if topo(u)!=[4,0]:reject('topology');continue
    if any(overlap(gs[i].transform(1,0,0,1,0,-10),gs[j])>.01 for i,j in [(2,6),(5,7)]):reject('gap');continue
    if u.bounds!=baseline[900]['bounds']:reject('bounds');continue
    if u.area<baseline[700]['area']-.1:reject('vector_ink');continue
    file=out/'scratch.ttf';f.save(file);rec=raster(file);lost=[k for k,v in rec.items() if baseline[900]['raster'][k]['top']==[4,0] and v['top']!=[4,0]];fresh=[k for k,v in rec.items() if v['ink']<baseline[700]['raster'][k]['ink'] and baseline[900]['raster'][k]['ink']>=baseline[700]['raster'][k]['ink']];negative=[k for k,v in rec.items() if v['ink']<baseline[700]['raster'][k]['ink']]
    records.append({'cap':cap,'raster':rec,'area':u.area,'bounds':u.bounds,'contact':sum(overlap(gs[i],gs[j]) for i,j in [(2,6),(5,7)]),'lost':lost,'fresh':fresh,'negative':negative,'sourceHash':hashlib.sha256(raw).hexdigest()})
summary={'key':key,'tested':trials,'feasible':len(records),'rejected':rej,'baseline':{w:{k:v for k,v in x.items() if k!='raster'} for w,x in baseline.items()}}
if records:
 best=min(records,key=lambda v:(len(v['fresh']),len(v['lost']),len(v['negative']),-sum(x['top']==[4,0] for x in v['raster'].values()),abs(v['area']-baseline[900]['area']),sum(v['cap']),v['cap'][0]))
 raw,st=gen(900,best['cap']);assert hashlib.sha256(raw).hexdigest()==best['sourceHash'];g=Glyph(raw);g.expand(None);f['glyf'][name]=g;f['hmtx'][name]=(1000,g.xMin);file=out/'private-candidate-900.ttf';f.save(file);assert raster(file)==best['raster']
 for n in f.getGlyphOrder():
  if n==name:continue
  assert f['hmtx'][n]==old['hmtx'][n];a,b=RecordingPen(),RecordingPen();f.getGlyphSet()[n].draw(a);old.getGlyphSet()[n].draw(b);assert a.value==b.value
 summary['selected']={k:v for k,v in best.items() if k!='raster'}
 summary['matchCount']={m:[sum(v['top']==[4,0] for k,v in baseline[900]['raster'].items() if m in k),sum(v['top']==[4,0] for k,v in best['raster'].items() if m in k)] for m in ('default','unhinted','light')}
 sheet=Image.new('L',(300,140),255);d=ImageDraw.Draw(sheet)
 for i,path in enumerate([p/'combined-Sans-700.ttf',p/'combined-Sans-900.ttf',file]):
  face=freetype.Face(str(path));face.set_pixel_sizes(0,88);face.load_char(cp,freetype.FT_LOAD_RENDER);b=face.glyph.bitmap;raw=np.array(b.buffer,dtype=np.uint8).reshape(b.rows,abs(b.pitch))[:,:b.width];sheet.paste(Image.fromarray(255-raw),(i*100+max(0,face.glyph.bitmap_left),94-face.glyph.bitmap_top));d.text((i*100+12,110),('700','900 original','900 candidate')[i],fill=90)
 sheet.save(out/'private-comparison.png')
(out/'candidates.json').write_text(json.dumps(records,indent=1)+'\n');(out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))

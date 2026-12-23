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
def gen(w,cap=None,height=None,locked=None,shift=0,wide=None):
 row=next(x for x in cal if x['family']=='Sans' and x['weight']==w);idx=next(x['path'][wts.index(w)] for x in choices['Sans']['rows'] if x['key']==key)
 cfg={'scale':row['candidates'][idx]['scale'],'densityPenalty':row['candidates'][idx]['densityPenalty'],'clearance':0,'shift':0,'oblique':0}
 if w>400:cfg.update(clearance=5.4 if w==500 else 9,oblique=0)
 if cap is not None:cfg['innerTerminalTrim']=cap
 if height is not None:cfg['innerHeightExpansion']=height
 if locked is not None:cfg['lockedOuterCaps']=locked
 if shift:cfg['outerBottomShift']=shift
 if wide is not None:cfg['innerWidthExpansion']=wide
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

def ras_extra(path):
 f=freetype.Face(str(path));m=freetype.Matrix(65536,0,0,65536);d={}
 for setid,sizes,phases in (('prior',(13,15,18,22,27,37,52,73,84,104,144),((8,24),(24,56),(56,8))),('second',(11,14,17,20,26,31,42,56,80,112,160),((4,36),(20,52),(44,12)))):
  for px in sizes:
   for i,ph in enumerate(phases):
    for mode,flag in [('default',freetype.FT_LOAD_DEFAULT),('unhinted',freetype.FT_LOAD_NO_HINTING),('light',freetype.FT_LOAD_TARGET_LIGHT)]:
     f.set_pixel_sizes(0,px);f.set_transform(m,freetype.Vector(*ph));f.load_char(cp,flag|freetype.FT_LOAD_RENDER);b=f.glyph.bitmap;raw=np.array(b.buffer,dtype=np.uint8).reshape(b.rows,abs(b.pitch))[:,:b.width];mask=np.pad(raw>127,1);_,n=label(mask);bg,_=label(~mask);h=sum(bool(s[0].start and s[1].start and s[0].stop<mask.shape[0] and s[1].stop<mask.shape[1]) for s in find_objects(bg));d[f'{setid}/{px}/{mode}/{i}']={'ink':int(raw.sum()),'top':[n,h]}
 return d


"""Source-centreline-preserving cap experiment; inputs remain private."""
from pathlib import Path
import os,json,hashlib,subprocess,struct,sys
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph
from fontTools.pens.recordingPen import RecordingPen
import pathops, freetype,numpy as np
from scipy.ndimage import label,find_objects
from PIL import Image,ImageDraw
p=Path(os.environ['CAAPH_INPUT_DIR']); prev=Path(os.environ['CAAPH_PREVIOUS_DIR']); out=Path(__file__).parent
nodepath=os.environ['CAAPH_KAGE_NODE_PATH']; wts=(100,300,350,400,500,700,900);key='7686 E0102';cp=0xe048
assert freetype.version()==(2,13,3)
root=json.load(open(p/'root-map.json'))[key];cal=json.load(open(p/'calibration.json'));choices=json.load(open(p/'constrained-style.json'))
def top(m):
 fg,n=label(m); bg,k=label(~m)
 return [n,sum(bool(sl[0].start and sl[1].start and sl[0].stop<m.shape[0] and sl[1].stop<m.shape[1]) for sl in find_objects(bg))]
def tally(g):return [sum(not c.clockwise for c in g.contours),sum(c.clockwise for c in g.contours)]
def union(gs):
 p=pathops.Path()
 for g in gs:
  p.addPath(g)
 return pathops.simplify(p)
def groups(f,name,wit):
 pp=pathops.Path(); f.getGlyphSet()[name].draw(pp.getPen())
 contours=list(pp.contours);assert len(contours)==wit['strokes'][-1]['contours'][1]
 vals=[]
 for r in wit['strokes']:
  q=pathops.Path()
  for c in contours[slice(*r['contours'])]:q.addPath(c)
  vals.append(q)
 return vals
def overlap(a,b):return pathops.op(pathops.simplify(a),pathops.simplify(b),pathops.PathOp.INTERSECTION).area
def ras(file):
 f=freetype.Face(str(file)); m=freetype.Matrix(65536,0,0,65536); z={}
 for px in (12,16,24,32,48,64,96,128):
  for i,ph in enumerate(((0,0),(16,48),(48,16))):
   for mode,flag in [('default',freetype.FT_LOAD_DEFAULT),('unhinted',freetype.FT_LOAD_NO_HINTING),('light',freetype.FT_LOAD_TARGET_LIGHT)]:
    f.set_pixel_sizes(0,px);f.set_transform(m,freetype.Vector(*ph));f.load_char(cp,flag|freetype.FT_LOAD_RENDER)
    b=f.glyph.bitmap;v=np.array(b.buffer,dtype=np.uint8).reshape(b.rows,abs(b.pitch))[:,:b.width]
    z[f'{px}/{mode}/{i}']={'ink':int(v.sum()),'top':top(np.pad(v>127,1))}
 return z
def gen(w,cap=None):
 wi=wts.index(w); row=next(x for x in cal if x['family']=='Sans' and x['weight']==w)
 opt=next(x for x in choices['Sans']['rows'] if x['key']==key)['path'][wi]; d=row['candidates'][opt]
 cfg={'scale':d['scale'],'densityPenalty':d['densityPenalty'],'clearance':0 if w<=400 else 5.4 if w==500 else 9,'shift':0,'oblique':0}
 if cap is not None:cfg['cap']=cap
 env={**os.environ,'NODE_PATH':nodepath,'CAAPH_OVERRIDES':json.dumps({root['source']:cfg})}
 r=subprocess.run(['node',str(out/'cap-engine.cjs'),'Sans',str(w)],input=(root['id']+'\n').encode()+(p/'strokes.tsv').read_bytes(),env=env,capture_output=True,check=True)
 n=struct.unpack_from('>I',r.stdout)[0];assert n==len(r.stdout)-4
 return r.stdout[4:]
def install(f,name,raw):
 g=Glyph(raw);g.expand(None);f['glyf'][name]=g;f['hmtx'][name]=(1000,g.xMin)
def dh(x):return hashlib.sha256(x).hexdigest()
baseline={};pool={};stats={}
for w in wts:
 path=p/f'combined-Sans-{w}.ttf';f=TTFont(path);name=f.getBestCmap()[cp]
 wit=json.load(open(prev/f'group-witness-{w}.json'));assert dh(gen(w))==wit['exactOutlineHash']
 bg=groups(f,name,wit);base=union(bg);br=ras(path);bc=[overlap(bg[i],bg[j]) for i,j in [(1,2),(6,7),(7,8),(5,7)]]
 baseline[w]={'cap':None,'raster':br,'area':base.area,'oldArea':base.area,'bounds':base.bounds,'lost':[],'highMatches':sum(v['top']==[3,3] for k,v in br.items() if k.startswith(('96/','128/'))),'contact':bc,'sourceHash':wit['exactOutlineHash']}
 if w in (100,300):pool[w]=[baseline[w]];continue
 # vary only extensions and tick start; branch remains identical in every trial.
 if w in (400,500):
  pool[w]=json.load(open(out/f'candidates-{w}.json'))
  stats[w]=json.load(open(out/'screen-results.json'))[str(w)]
  continue
 records=json.load(open(out/f'candidates-{w}.json'));beforeCount=len(records); tried=0; rejects={}
 def reject(s): rejects[s]=rejects.get(s,0)+1
 for u in ((2.52,2.56,2.60,2.64,2.68,2.72,2.76) if w==350 else (.45,.55,.65,.85,1.05) if w==700 else (.45,.65,.85,1.05)):
  for l in ((.65,.8,1) if w==350 else (.65,.75,.85)):
   for taper in ((0,) if w==350 else (.3,.45,.6,.7) if w==700 else (.4,.5,.6,.7)):
    for spread in ((.6,) if w==350 else (.4,.55,.7,.85)):
     t=0; cap=[u,l,t,taper,spread]; tried+=1;raw=gen(w,cap);install(f,name,raw);gs=groups(f,name,wit)
     # Untouched source contours must remain exactly equal, including the ascending branch and upper bar.
     if any(list(gs[i])!=list(bg[i]) for i in (0,2,3,4,9,10,11)) :reject('untouched_geometry');continue
     if t==0 and taper==0 and list(gs[5])!=list(bg[5]):reject('tick_geometry');continue
     a,b=union(gs[:5]),union(gs[5:]);whole=union(gs)
     if tally(whole)!=[3,3]:reject('topology');continue
     if overlap(a.transform(1,0,0,1,0,-10),b)>.001:reject('10unit_clearance');continue
     if whole.bounds!=base.bounds:reject('bounds');continue
     contact=[overlap(gs[i],gs[j]) for i,j in [(1,2),(6,7),(7,8),(5,7)]]
     if any(c<.8*v for c,v in zip(contact,bc)):reject('joint_contact');continue
     if overlap(gs[0],gs[2])>overlap(bg[0],bg[2])+.01:reject('branch_wedge');continue
     temp=out/'scratch.ttf';f.save(temp);z=ras(temp)
     lost=[k for k,v in br.items() if v['top']==[3,3] and z[k]['top']!=[3,3]]
     records.append({'cap':cap,'raster':z,'area':whole.area,'oldArea':base.area,'bounds':whole.bounds,'lost':lost,'highMatches':sum(v['top']==[3,3] for k,v in z.items() if k.startswith(('96/','128/'))),'contact':contact,'sourceHash':dh(raw)})
 pool[w]=records;stats[w]={'tried':tried,'accepted':len(records)-beforeCount,'priorPool':beforeCount,'totalPool':len(records),'rejected':rejects,'baselineContact':bc};print(w,stats[w],flush=True)
 (out/f'candidates-{w}.json').write_text(json.dumps(records,indent=1)+'\n')
(out/'screen-results.json').write_text(json.dumps(stats,indent=2)+'\n')
# joint weight optimization
def node(v):return (len(v['lost']),0,0,0,18-v['highMatches'],abs(v['area']-v['oldArea']),0 if v['cap'] is None else (3-v['cap'][0])+(1-v['cap'][1])+v['cap'][2]+(v['cap'][3] if len(v['cap'])>3 else 0))
def edge(a,b,wa,wb):
 if b['area']<a['area']-.1:return None
 fresh=neg=loss=0
 for k,v in a['raster'].items():
  d=b['raster'][k]['ink']-v['ink'];bd=baseline[wb]['raster'][k]['ink']-baseline[wa]['raster'][k]['ink']
  if d<0:neg+=1;loss-=d;fresh+=int(bd>=0)
 return None if fresh else (0,fresh,neg,loss,0,0,0)
def add(x,y):return tuple(a+b for a,b in zip(x,y))
dp=[(node(v),[i]) for i,v in enumerate(pool[wts[0]])]
for wa,wb in zip(wts,wts[1:]):
 nxt=[]
 for j,b in enumerate(pool[wb]):
  cand=[]
  for i,a in enumerate(pool[wa]):
   if dp[i] is None:continue
   z=edge(a,b,wa,wb)
   if z is not None:cand.append((add(add(dp[i][0],z),node(b)),dp[i][1]+[j]))
  nxt.append(min(cand) if cand else None)
 dp=nxt
 if not any(dp):
  print('No path through',wb,flush=True);break
else:
 best=min(v for v in dp if v is not None);sel={w:pool[w][i] for w,i in zip(wts,best[1])}
 summary={'score':best[0],'poolCounts':{w:len(v) for w,v in pool.items()},'selection':{w:{k:x for k,x in v.items() if k!='raster'} for w,v in sel.items()},'modes':{}}
 for w,v in sel.items():
  if v['cap'] is None:continue
  orig=p/f'combined-Sans-{w}.ttf';f=TTFont(orig);old=TTFont(orig);name=f.getBestCmap()[cp]
  raw=gen(w,v['cap']);assert dh(raw)==v['sourceHash'];install(f,name,raw);target=out/f'private-joint-{w}.ttf';f.save(target);assert ras(target)==v['raster']
  for n in f.getGlyphOrder():
   if n==name:continue
   assert f['hmtx'][n]==old['hmtx'][n]
   a,b=RecordingPen(),RecordingPen();f.getGlyphSet()[n].draw(a);old.getGlyphSet()[n].draw(b);assert a.value==b.value
 for mode in ('default','unhinted','light'):
  keys=[k for k in baseline[100]['raster'] if mode in k];oldrev=[];newrev=[];lost=[];fresh=[]
  for w in wts:lost += [[w,k] for k in keys if baseline[w]['raster'][k]['top']==[3,3] and sel[w]['raster'][k]['top']!=[3,3]]
  for a,b in zip(wts,wts[1:]):
   for k in keys:
    d=sel[b]['raster'][k]['ink']-sel[a]['raster'][k]['ink'];bd=baseline[b]['raster'][k]['ink']-baseline[a]['raster'][k]['ink']
    if d<0:
     newrev.append([k,a,b,d])
     if bd>=0:fresh.append([k,a,b,d])
    if bd<0:oldrev.append([k,a,b,bd])
  summary['modes'][mode]={'oldReversals':oldrev,'newReversals':newrev,'freshReversals':fresh,'lostTopology':lost,'oldMatches':sum(baseline[w]['raster'][k]['top']==[3,3] for w in wts for k in keys),'newMatches':sum(sel[w]['raster'][k]['top']==[3,3] for w in wts for k in keys)}
 (out/'joint-results.json').write_text(json.dumps(summary,indent=2)+'\n');print(summary['score'],flush=True)
 sheet=Image.new('L',(700,280),255);d=ImageDraw.Draw(sheet)
 for j,w in enumerate(wts):
  other=out/f'private-joint-{w}.ttf';orig=p/f'combined-Sans-{w}.ttf'
  for i,file in enumerate([orig,other if other.exists() else orig]):
   face=freetype.Face(str(file));face.set_pixel_sizes(0,88);face.load_char(cp,freetype.FT_LOAD_RENDER);b=face.glyph.bitmap;raw=np.array(b.buffer,dtype=np.uint8).reshape(b.rows,abs(b.pitch))[:,:b.width];im=Image.fromarray(255-raw);sheet.paste(im,(j*100+max(0,face.glyph.bitmap_left),i*130+94-face.glyph.bitmap_top));d.text((j*100+30,i*130+110),str(w),fill=90)
 sheet.save(out/'private-comparison.png')

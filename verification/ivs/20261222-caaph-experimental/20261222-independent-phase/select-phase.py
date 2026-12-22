from pathlib import Path
import numpy as np,json,sys
from scipy.ndimage import label
import freetype
p=Path('/tmp/cjkfont-caaph-qa1630');old=Path('/tmp/cjkfont-caaph-new1507');prev=Path('/tmp/cjkfont-caaph-clearance1533')
keys=sorted(json.load(open(p/'root-map.json')),key=lambda k:tuple(int(v,16)for v in k.split()))
files=[old/'selected-Sans-400.ttf',old/'selected-Sans-900.ttf',prev/'geometry-Sans-900.ttf',p/'combined-Sans-900.ttf']
faces=[freetype.Face(str(f)) for f in files]; mat=freetype.Matrix(65536,0,0,65536)
def render(face,c,px,phase):
 face.set_pixel_sizes(0,px);face.set_transform(mat,freetype.Vector(phase[0],phase[1]));face.load_char(c,freetype.FT_LOAD_NO_HINTING|freetype.FT_LOAD_RENDER)
 slot=face.glyph;bm=slot.bitmap;a=np.zeros((2*px+16,2*px+16),np.uint8)
 b=np.asarray(bm.buffer,np.uint8).reshape(bm.rows,abs(bm.pitch))[:,:bm.width];y=px+8-slot.bitmap_top;x=8+slot.bitmap_left
 assert x>=0 and y>=0 and x+bm.width<=a.shape[1] and y+bm.rows<=a.shape[0]
 a[y:y+bm.rows,x:x+bm.width]=b;return a
def regions(a):
 lbl,n=label(a<128);o=set(np.concatenate((lbl[0,:],lbl[-1,:],lbl[:,0],lbl[:,-1])));return lbl,[i for i in range(1,n+1)if i not in o]
def count(base,candidate):
 bl,bi=base;cl,ci=regions(candidate);fail=total=0
 for i in bi:
  m=bl==i;n=int(m.sum())
  if n<2:continue
  total+=1
  if max((int((m&(cl==j)).sum())for j in ci),default=0)<max(1,int(np.ceil(n*.2))):fail+=1
 return fail,total
# Fit only previous geometry families over the planned five sizes/three phases;
# the validation set uses distinct sizes and phase coordinates.
import itertools
from PIL import ImageFont
opts=[('0',old/'selected-Sans-900.ttf',old/'selected-Sans-700.ttf')]
opts.extend((str(g),prev/f'clearance-{g}-Sans-900.ttf',prev/f'clearance-{g}-Sans-700.ttf')for g in (3,5,7,9))
opts.extend((f'{g}-{s}',prev/f'respace-{g}-{s}-Sans-900.ttf',prev/f'respace-{g}-{s}-Sans-700.ttf')for g in (5,7)for s in (4,8,12))
opts.extend((f'O{g}',p/f'oblique-{g}-Sans-900.ttf',p/f'oblique-{g}-Sans-700.ttf')for g in (5,7,9))
fs=[(k,freetype.Face(str(f9)),freetype.Face(str(f7)))for k,f9,f7 in opts]
combined=json.load(open(p/'oblique-selection.json')); choice={x['key']:str(x['selected'])for x in combined}
points=list(itertools.product((20,28,40,56,80),((0,0),(16,48),(32,32))))
rows=[]
for i,key in enumerate(keys):
 c=0xe000+i
 b=[regions(render(faces[0],c,px,ph))for px,ph in points]
 original=[count(bb,render(fs[0][1],c,px,ph))[0]for bb,(px,ph)in zip(b,points)]
 cur=[count(bb,render(faces[-1],c,px,ph))[0]for bb,(px,ph)in zip(b,points)]
 baseink=int(render(fs[0][1],c,128,(0,0)).sum())
 regink=int(render(faces[0],c,128,(0,0)).sum())
 scores=[]
 for k,f9,f7 in fs:
  ix=[regink,int(render(f7,c,128,(0,0)).sum()),int(render(f9,c,128,(0,0)).sum())]
  if ix!=sorted(ix) or ix[-1]<.85*baseink:continue
  losses=[count(bb,render(f9,c,px,ph))[0]for bb,(px,ph)in zip(b,points)]
  if any(x>y for x,y in zip(losses,original)):continue
  scores.append({'choice':k,'losses':losses,'ink':ix})
 assert scores,key
 best=min(scores,key=lambda x:(sum(x['losses']),max(x['losses']),-x['ink'][-1],x['choice']!=choice[key]))
 rows.append({'key':key,'old':choice[key],'original':original,'current':cur,'selected':best,'eligible':scores})
 if i%20==19:print('processed',i+1,flush=True)
out=Path(__file__).with_name('phase-selected.json')
out.write_text(json.dumps(rows,indent=2)+'\n')
print('training',*[sum(sum(x[n])for x in rows)for n in ('original','current')],sum(sum(x['selected']['losses'])for x in rows),'changes',sum(x['old']!=x['selected']['choice']for x in rows),flush=True)
# test only after selection, on other sizes and fractional placements
test=list(itertools.product((22,26,36,44,60,72,88,104),((8,24),(40,56),(56,8))))
by={k:f9 for k,f9,_ in fs};total=[0,0,0];reg=[0,0];r=[]
for px,ph in test:
 for i,x in enumerate(rows):
  c=0xe000+i;br=regions(render(faces[0],c,px,ph))
  a,b,d=[count(br,render(f,c,px,ph))[0] for f in (faces[1],faces[-1],by[x['selected']['choice']])]
  total=[total[0]+a,total[1]+b,total[2]+d];reg=[reg[0]+int(d>a),reg[1]+int(d>b)]
  r.append({'key':x['key'],'size':px,'phase':ph,'original':a,'current':b,'selected':d})
Path(__file__).with_name('phase-holdout.json').write_text(json.dumps(r,indent=2)+'\n')
print('holdout',total,'regressions',reg,flush=True)

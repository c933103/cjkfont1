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
earlier=json.load(open('/tmp/cjkfont-caaph-phase1900/phase-selected.json')); assert [x['key'] for x in earlier]==keys
points=list(itertools.product((22,26,36,44,60,72,88,104),((8,24),(40,56),(56,8))))
# Previous held-out points are now calibration, never advertised as new validation.
by={k:f9 for k,f9,_ in fs}
rows=[]
for i,row in enumerate(earlier):
 c=0xe000+i
 br=[regions(render(faces[0],c,px,ph))for px,ph in points]
 base2=[count(b,render(faces[1],c,px,ph))[0]for b,(px,ph)in zip(br,points)]
 old2=[count(b,render(by[row['selected']['choice']],c,px,ph))[0]for b,(px,ph)in zip(br,points)]
 valid=[]
 for x in row['eligible']:
  loss=[count(b,render(by[x['choice']],c,px,ph))[0]for b,(px,ph)in zip(br,points)]
  if any(a>b for a,b in zip(loss,base2)):continue
  valid.append({**x,'losses2':loss})
 assert valid,row['key']
 best=min(valid,key=lambda x:(sum(x['losses'])+sum(x['losses2']),max(x['losses']+x['losses2']),-x['ink'][-1],x['choice']!=row['selected']['choice']))
 rows.append({'key':row['key'],'old':row['selected']['choice'],'original':row['original'],'original2':base2,'prior':row['selected']['losses'],'prior2':old2,'selected':best,'eligible':len(valid)})
 if i%20==19:print('calibrated',i+1,flush=True)
root=Path(__file__).parent
(root/'phase-selected.json').write_text(json.dumps(rows,indent=2)+'\n')
def sums(rows,key):return sum(sum(r[key])for r in rows)
print('calibration baseline/prior/new',sums(rows,'original')+sums(rows,'original2'),sums(rows,'prior')+sums(rows,'prior2'),sum(sum(r['selected']['losses'])+sum(r['selected']['losses2'])for r in rows),'changed',sum(r['old']!=r['selected']['choice']for r in rows),flush=True)
# New unseen integer sizes and 26.6 phase vectors. Compare no-hint training-aligned
# and native hinted rendering as separate outcomes, not interchangeable.
test=list(itertools.product((19,23,30,34,46,52,68,76,92,100,108),((4,12),(24,40),(60,20))))
results=[]
for px,ph in test:
 for i,r in enumerate(rows):
  c=0xe000+i;br=regions(render(faces[0],c,px,ph))
  a,b,d=[count(br,render(f,c,px,ph))[0] for f in (faces[1],by[r['old']],by[r['selected']['choice']])]
  results.append({'key':r['key'],'size':px,'phase':ph,'original':a,'prior':b,'selected':d})
(root/'phase-unseen.json').write_text(json.dumps(results,indent=2)+'\n')
print('unseen',*[sum(r[k]for r in results)for k in ('original','prior','selected')], 'regressions',*[sum(r['selected']>r[k]for r in results)for k in ('original','prior')],flush=True)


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
phases=[(0,0),(16,48),(48,16),(32,32)]
out={}
for px in (20,24,28,32,40,48,56,64,80,96,112):
 rows=[];phase_changes=0
 for i,k in enumerate(keys):
  first=None
  for phase in phases:
   a,*cs=[render(f,0xe000+i,px,phase)for f in faces]
   if first is None:first=a
   elif not np.array_equal(first,a):phase_changes+=1
   br=regions(a); nums=[count(br,c) for c in cs];assert len(set(t for _,t in nums))==1 
   rows.append({'key':k,'phase':phase,'total':nums[0][1],'original':nums[0][0],'prior':nums[1][0],'new':nums[2][0]})
 out[str(px)]={'phaseChanges':phase_changes,'rows':rows}
 print(px,'total',sum(r['total']for r in rows),'loss',*[sum(r[k]for r in rows)for k in ('original','prior','new')],'regression',sum(r['new']>r['original']for r in rows),sum(r['new']>r['prior']for r in rows),'phaseChanges',phase_changes,flush=True)
Path(__file__).with_name('phase-audit.json').write_text(json.dumps(out,indent=2)+'\n')

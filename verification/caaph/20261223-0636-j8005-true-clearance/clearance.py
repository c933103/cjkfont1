import json, hashlib
from pathlib import Path
import numpy as np,pathops
from fontTools.ttLib import TTFont
R=Path(__file__).parent;P=Path('/tmp/cjkfont-caaph-phase2000');Q=Path('/tmp/cjkfont-0602-j8005/height/locked/aperture')
def pts(c):
 a=[]
 for v,ps in c:
  if v==pathops.PathVerb.CLOSE:continue
  assert v in (pathops.PathVerb.MOVE,pathops.PathVerb.LINE),v
  a.append(ps[0])
 return np.array(a)
def nearest(a,b):
 v=np.roll(b,-1,axis=0)-b;d=a[:,None,:]-b
 t=np.clip(np.sum(d*v,axis=2)/np.maximum(1e-30,np.sum(v*v,axis=1)),0,1)
 target=b+t[:,:,None]*v;dist=np.sum((a[:,None,:]-target)**2,axis=2)
 i,j=np.unravel_index(dist.argmin(),dist.shape)
 return float(np.sqrt(dist[i,j])),a[i].tolist(),target[i,j].tolist()
def minimum(a,b):
 d1=nearest(a,b); d2=nearest(b,a)
 return min(d1,(d2[0],d2[2],d2[1]),key=lambda x:x[0])
def inside(pt,poly):
 x,y=pt;xx,yy=poly.T;nx,ny=np.roll(poly,-1,axis=0).T
 v=((yy>y)!=(ny>y));return bool(np.count_nonzero(v & (x<xx+(nx-xx)*(y-yy)/np.where(ny==yy,1,ny-yy)))%2)
def calc(p):
 f=TTFont(p); glyph=f.getBestCmap()[0xe013]; q=pathops.Path();f.getGlyphSet()[glyph].draw(q.getPen());c=list(pathops.simplify(q).contours);outer=[x for x in c if not x.clockwise]; holes=[x for x in c if x.clockwise]
 info={'topology':[len(outer),len(holes)],'sourceSHA256':hashlib.sha256(p.read_bytes()).hexdigest()}
 if len(outer)!=2 or len(holes)!=2:return info
 # larger outer encloses the inner component inside its counter; determine by inclusion, not coordinate order
 outer.sort(key=lambda x:x.area,reverse=True);a,b=outer
 ap,bp=pts(a),pts(b)
 assert inside(bp[0],ap)
 large=next(h for h in holes if inside(bp[0],pts(h)))
 small=next(h for h in holes if h is not large)
 assert inside(pts(small)[0],bp)
 lp,sp=pts(large),pts(small)
 assert all(inside(point,lp) for point in bp)
 # Holes belong to each component (outer ring and inner ring), so all four boundary crossings are considered.
 candidates=[(x,y,minimum(pp,qq)) for x,pp in [('outer exterior',ap),('outer counter',lp)] for y,qq in [('inner exterior',bp),('inner counter',sp)]]
 cut=min(candidates,key=lambda x:x[2][0])
 info.update({'oldExteriorOnlyGap':minimum(ap,bp),'actualInkBoundaryGap':cut,'pairDistances':candidates,'clearanceAtPPEM':{str(px):round(cut[2][0]*px/f['head'].unitsPerEm,4) for px in (8,10,12,16,24,32,64)},'onePixelPPEM':f['head'].unitsPerEm/cut[2][0], 'outerBounds':a.bounds,'outerCounterBounds':large.bounds,'innerBounds':b.bounds,'innerCounterBounds':small.bounds})
 return info
results={}
for w in (100,300,350,400,500,700,900):
 p=P/f'combined-Sans-{w}.ttf'; q=Q/f'private-aperture-joint-{w}.ttf' if w>=400 else p
 results[str(w)]={'baseline':calc(p),'candidate':calc(q)}
 print(w,results[str(w)]['baseline'].get('actualInkBoundaryGap'),results[str(w)]['candidate'].get('oldExteriorOnlyGap'),results[str(w)]['candidate'].get('actualInkBoundaryGap'))
(R/'clearance.json').write_text(json.dumps(results,indent=2)+'\n')

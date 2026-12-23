from pathlib import Path
import json,math,hashlib,os
import pathops,numpy as np,freetype
from fontTools.ttLib import TTFont
from scipy.ndimage import label,find_objects
P=Path('/tmp/cjkfont-caaph-phase2000');Q=Path('/tmp/cjkfont-0602-j8005/height/locked/aperture');R=Path('/tmp/cjkfont-0630-optical');O=Path(__file__).parent
assert freetype.version()==(2,13,3);cp=0xe013
def pts(c):
 a=[]
 for v,ps in c:
  if v==pathops.PathVerb.CLOSE:continue
  assert v in (pathops.PathVerb.MOVE,pathops.PathVerb.LINE)
  a.append(ps[0])
 return np.array(a)
def cut(poly,x):
 out=[]
 for (x0,y0),(x1,y1) in zip(poly,np.roll(poly,-1,axis=0)):
  if min(x0,x1)<=x<max(x0,x1):out.append(y0+(y1-y0)*(x-x0)/(x1-x0))
 return sorted(out)
def runs(a):
 return [(int(v),len(list(g))) for v,g in __import__('itertools').groupby(a)]
def topology(a):
 m=np.pad(a>127,1);_,f=label(m);b,_=label(~m);h=sum(bool(s[0].start and s[1].start and s[0].stop<m.shape[0] and s[1].stop<m.shape[1]) for s in find_objects(b));return [f,h]
def examine(path,flag):
 f=TTFont(path);g=f.getBestCmap()[cp];p=pathops.Path();f.getGlyphSet()[g].draw(p.getPen());cs=list(pathops.simplify(p).contours)
 outs=[c for c in cs if not c.clockwise];holes=[c for c in cs if c.clockwise];assert len(outs)==len(holes)==2
 outs.sort(key=lambda c:c.area,reverse=True);holes.sort(key=lambda c:c.area,reverse=True)
 outer,inner=outs;outerhole,innerhole=holes
 xi=(innerhole.bounds[0]+innerhole.bounds[2])/2
 # point x lies within every lower-frame band. Use outer counter as reference for outer rim strokes.
 ys0=cut(pts(outer),xi);ys1=cut(pts(outerhole),xi);ys2=cut(pts(inner),xi);ys3=cut(pts(innerhole),xi)
 assert len(ys1)==len(ys2)==len(ys3)==2
 below=max(y for y in ys0 if y<ys1[0]);above=min(y for y in ys0 if y>ys1[1])
 ys=[below,ys1[0],ys2[0],ys3[0],ys3[1],ys2[1],ys1[1],above]
 assert ys==sorted(ys),ys
 widths=np.diff(ys).tolist();span=ys[-1]-ys[0];rows={}
 # Raster with center column nearest the same geometric x. Restrict to lower motif extent in physical pixels.
 face=freetype.Face(str(path));thresholds=(96,127,160)
 for px in (8,9,10,11,12,13,14,15,16,17,18,20,24,32,48,64):
  n=256;stats={'successCenterline':dict.fromkeys(map(str,thresholds),0),'successTopology127':0,'jointCenterlineAndTopology127':0,'centerlineMaxRuns':0,'idealSpanPx':round(span*px/1000,4),'sevenRowCenterSpanPossibleNoHint':span*px/1000>=6,'sevenRowsPhaseRobustIdeal':span*px/1000>=7}
  for dx in range(0,64,4):
   for dy in range(0,64,4):
    face.set_pixel_sizes(0,px);face.set_transform(freetype.Matrix(65536,0,0,65536),freetype.Vector(dx,dy));face.load_char(cp,flag|freetype.FT_LOAD_RENDER)
    b=face.glyph.bitmap;a=np.array(b.buffer,dtype=np.uint8).reshape(b.rows,abs(b.pitch))[:,:b.width]
    col=round(xi*px/1000+dx/64-face.glyph.bitmap_left-.5);col=max(0,min(b.width-1,col))
    # physical top-left positions. margin 0.5px includes edge coverage, no upper body outside the actual motif.
    yc=face.glyph.bitmap_top-np.arange(b.rows)-.5
    low,high=[y*px/1000+dy/64 for y in (ys[0],ys[-1])]
    v=a[(yc>=low-.5)&(yc<=high+.5),col];valid=False
    for cutv in thresholds:
     t=(v>cutv).astype(int);q=runs(t);active=[z for z in q if z[0]==1]
     stats['successCenterline'][str(cutv)]+=len(active)>=4
     if cutv==127:valid=len(active)>=4;stats['centerlineMaxRuns']=max(stats['centerlineMaxRuns'],len(active))
    top=topology(a)==[2,2];stats['successTopology127']+=top;stats['jointCenterlineAndTopology127']+=top and valid
  rows[str(px)]=stats
 return {'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'centerX':xi,'lowerBandsAndGapsFontUnits':widths,'lowerFrameSpan':span,'minimumIdealPpemAnyCenterPhase':6000/span,'minimumIdealPpemAllCenterPhase':7000/span,'observationsPerSize':256,'rows':rows}
report={}
for w in (400,500,700,900):
 for labelname,path in [('prior',Q/f'private-aperture-joint-{w}.ttf'),('reposition',R/f'private-fit-{w}.ttf')]:
  for mode,flag in [('default',freetype.FT_LOAD_DEFAULT),('unhinted',freetype.FT_LOAD_NO_HINTING)]:
   d=examine(path,flag);report[f'{w}/{labelname}/{mode}']=d;print(w,labelname,mode,d['lowerFrameSpan'],d['lowerBandsAndGapsFontUnits'],[(size,d['rows'][size]['successCenterline']['127'],d['rows'][size]['successTopology127']) for size in ('10','12','14','16','18','20','24')],flush=True)
(O/'centerline.json').write_text(json.dumps(report,indent=2,default=lambda x:x.item() if isinstance(x,np.generic) else str(x))+'\n')

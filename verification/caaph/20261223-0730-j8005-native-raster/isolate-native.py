from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.ttProgram import Program
import freetype,numpy as np,json
O=Path(__file__).parent;cp=0xe013
def render(f,px,dx,dy,flag=0):
 f.set_pixel_sizes(0,px);f.set_transform(freetype.Matrix(65536,0,0,65536),freetype.Vector(dx,dy));f.load_char(cp,flag|freetype.FT_LOAD_RENDER)
 b=f.glyph.bitmap;a=np.array(b.buffer,dtype=np.uint8).reshape(b.rows,abs(b.pitch))[:,:b.width]
 return a,f.glyph.bitmap_top,f.glyph.bitmap_left,f.glyph.advance.x
def same(a,b):return a[1:]==b[1:] and np.array_equal(a[0],b[0])
def bands(a,px,dx,dy,lo,hi):
 a,top,left,_=a;c=round(px/2+dx/64-left-.5);c=max(0,min(a.shape[1]-1,c));yc=top-np.arange(a.shape[0])-.5
 v=a[(yc>=lo*px/1000+dy/64)&(yc<=hi*px/1000+dy/64),c]>127
 return len(v)>0 and np.count_nonzero(v&~np.r_[False,v[:-1]])>=4
result={}
for w in (400,500,700,900):
 b=O/f'private-control-{w}.ttf';h=O/f'private-hint-{w}.ttf';n=O/f'private-noop-{w}.ttf'
 f=TTFont(b);g=f['glyf'][f.getBestCmap()[cp]];p=Program();p.fromAssembly(['PUSHB[ ]','0','POP[ ]']);g.program=p;f['maxp'].maxSizeOfInstructions=len(p.getBytecode());f['maxp'].maxStackElements=max(f['maxp'].maxStackElements,8);lo=g.coordinates[104][1];hi=g.coordinates[94][1];f.save(n)
 fs=[freetype.Face(str(x)) for x in (b,n,h)];rows={}
 for px in (8,10,11,12,13,14,15,16,24,32):
  r={'baselineBands':0,'noopBands':0,'hintBands':0,'hintVsNoopChanged':0,'baselineVsNoopChanged':0,'hintVsBaselineChanged':0}
  for dx in range(0,64,4):
   for dy in range(0,64,4):
    a,i,j=[render(f,px,dx,dy) for f in fs]
    r['baselineBands']+=bands(a,px,dx,dy,lo,hi);r['noopBands']+=bands(i,px,dx,dy,lo,hi)
    r['hintBands']+=bands(j,px,dx,dy,-1000/14,6000/14) if px==14 else bands(j,px,dx,dy,lo,hi)
    r['hintVsNoopChanged']+=not same(j,i);r['baselineVsNoopChanged']+=not same(a,i);r['hintVsBaselineChanged']+=not same(a,j)
  rows[str(px)]=r
 result[str(w)]=rows
 print(w,rows['14'],flush=True)
(O/'isolate-native.json').write_text(json.dumps(result,indent=2,default=int)+'\n')

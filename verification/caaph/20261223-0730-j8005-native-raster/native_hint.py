from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.ttProgram import Program
import numpy as np, freetype,json,hashlib
from scipy.ndimage import label,find_objects
from PIL import Image,ImageDraw
O=Path(__file__).parent;B=Path('/tmp/cjkfont-0630-optical');cp=0xe013
def top(a):
 m=np.pad(a>127,1);_,nf=label(m);bg,_=label(~m);nh=sum(bool(s[0].start and s[1].start and s[0].stop<m.shape[0] and s[1].stop<m.shape[1]) for s in find_objects(bg));return [nf,nh]
def render(path,px,flag=0,dx=0,dy=0):
 f=freetype.Face(str(path));f.set_pixel_sizes(0,px);f.set_transform(freetype.Matrix(65536,0,0,65536),freetype.Vector(dx,dy));f.load_char(cp,flag|freetype.FT_LOAD_RENDER)
 b=f.glyph.bitmap;a=np.array(b.buffer,dtype=np.uint8).reshape(b.rows,abs(b.pitch))[:,:b.width]
 return a,f.glyph.bitmap_top,f.glyph.bitmap_left,f.glyph.advance.x
def metrics(pos):
 a,top_y,l,_=pos
 # center of em cell. Rows below motif upper bound, sample only seven ideal rows.
 col=a.shape[1]//2
 low=top_y-7;high=top_y+1
 return top(a)
results={};images=[]
for w in (400,500,700,900):
 f=TTFont(O/f'private-control-{w}.ttf');gname=f.getBestCmap()[cp];g=f['glyf'][gname];coords=np.array(g.coordinates)
 assert len(coords)==106 and list(g.endPtsOfContours)==[21,43,65,69,73,77,81,85,89,93,97,101,105]
 prog=['MPPEM[ ]','PUSHB[ ]','14','EQ[ ]','IF[ ]','SVTCA[0]']
 # SCFS defines a point exactly on a grid edge in y. Keep upper outline intact; connector bottom touches outer rim.
 # Outer side ends, crossbars and inner square assigned to their respective bands.
 y={70:6,73:6,74:4,75:1,76:1,77:4,78:4,79:4,80:3,81:3,82:4,83:1,84:1,85:4,86:2,87:2,88:1,89:1,
    90:6,91:-1,92:-1,93:6,94:6,95:6,96:5,97:5,98:6,99:-1,100:-1,101:6,102:0,103:0,104:-1,105:-1}
 for i,v in y.items():prog+=['PUSHW[ ]',str(i),str(v*64),'SCFS[ ]']
 prog+=['SVTCA[1]']
 # Outer frame has widths 1px; x inner has at least one-pixel side margin. 14px square advance unchanged.
 x={74:6,75:6,76:5,77:5,78:5,79:9,80:9,81:5,82:9,83:9,84:8,85:8,86:5,87:9,88:9,89:5,
    90:3,91:3,92:2,93:2,94:2,95:12,96:12,97:2,98:12,99:12,100:11,101:11,102:2,103:12,104:12,105:2}
 for i,v in x.items():prog+=['PUSHW[ ]',str(i),str(v*64),'SCFS[ ]']
 prog+=['EIF[ ]']
 g.program=Program();g.program.fromAssembly(prog);f['maxp'].maxSizeOfInstructions=len(g.program.getBytecode());f['maxp'].maxStackElements=max(f['maxp'].maxStackElements,8)
 out=O/f'private-hint-{w}.ttf';f.save(out)
 baseline=O/f'private-control-{w}.ttf';b=render(baseline,14);a=render(out,14);print(w,'baseline',b[0].shape,metrics(b),'hint',a[0].shape,metrics(a),'same',b[0].shape==a[0].shape and np.array_equal(b[0],a[0]),flush=True)
 report={}
 for px in (8,10,12,13,14,15,16,24):
  stats=dict(baselineTopology=0,hintedTopology=0,unchangedNOHINT=0,changed=0,phases=256)
  for dx in range(0,64,4):
   for dy in range(0,64,4):
    b=render(baseline,px,0,dx,dy);a=render(out,px,0,dx,dy)
    bs=render(baseline,px,freetype.FT_LOAD_NO_HINTING,dx,dy);as_=render(out,px,freetype.FT_LOAD_NO_HINTING,dx,dy)
    stats['baselineTopology']+=metrics(b)==[2,2];stats['hintedTopology']+=metrics(a)==[2,2]
    stats['unchangedNOHINT']+=np.array_equal(bs[0],as_[0]) and bs[1:]==as_[1:]
    stats['changed']+=not (np.array_equal(b[0],a[0]) and b[1:]==a[1:])
  report[str(px)]=stats
 results[w]={'source_sha256':hashlib.sha256(baseline.read_bytes()).hexdigest(),'candidate_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'rows':report}
 for px in (12,14,16):images.append((w,px,render(baseline,px)[0],render(out,px)[0]))
(O/'hint-results.json').write_text(json.dumps(results,indent=2)+'\n')
im=Image.new('L',(780,500),255);d=ImageDraw.Draw(im)
for idx,(w,px,b,a) in enumerate(images):
 x=(idx%6)*130; y=(idx//6)*250;d.text((x+4,y+3),f'{w} {px}px',fill=0);d.text((x+4,y+18),'outline',fill=0);d.text((x+4,y+120),'native hint',fill=0)
 for yy,arr in [(34,b),(135,a)]:
  scale=5;v=Image.fromarray(255-arr).resize((arr.shape[1]*scale,arr.shape[0]*scale),Image.Resampling.NEAREST);im.paste(v,(x+4,y+yy))
im.save(O/'private-native-hint.png')

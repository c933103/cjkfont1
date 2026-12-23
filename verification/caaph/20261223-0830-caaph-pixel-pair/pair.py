from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.ttLib.scaleUpem import scale_upem
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables.ttProgram import Program
import pathops, numpy as np, freetype, json,hashlib
from scipy.ndimage import label,find_objects,generate_binary_structure
from PIL import Image, ImageDraw
O=Path(__file__).parent; src=Path('/tmp/cjkfont-0730-bitmap/private-control-400.ttf')
import os
N=int(os.environ.get('PPEM','12'))
# Both source variants share nested lower form. Three rows preserve top closure/opening;
# two rows preserve stem and separate crossbar; seven rows preserve nested lower motif.
# Each x list is independently editable as authored black pixels.
bottom=[range(2,10),[2,9],[2,4,5,6,7,9],[2,4,7,9],[2,4,5,6,7,9],[2,9],range(2,10)]
if N==12:
    m=[[3,4,5,6,7,8],[3,8],range(3,9),[5],range(1,11)]+bottom
    ja=[[4,7],[3,8],range(2,10),[5],range(1,11)]+bottom
    jb=[[4,5,7],[3,4,7,8],range(2,10),[5],range(1,11)]+bottom
    jc=[[4,7],[3,4,7,8],range(2,10),[5],range(1,11)]+bottom
    # Preserves the gap between two horizontal bars at the expense of diagonal slope.
    jd=[[3,8],range(2,10),[5],range(1,11),[5]]+bottom
    pairs=[('M8005',m),('J8005-diagonal-thin',ja),('J8005-diagonal-stair',jb),('J8005-diagonal-mixed',jc),('J8005-separated-bars',jd)]
elif N==13:
    # Reference-faithful topology/control at a non-target ppem: 3 + 1 + 1 + 1 + 7 rows.
    m=[range(3,10),[3,9],range(3,10),[6],range(1,12),[6]]+bottom
    ja=[[4,8],[3,4,8,9],range(2,11),[6],range(1,12),[6]]+bottom
    pairs=[('M8005',m),('J8005-separated-13px-control',ja)]
else:raise ValueError(N)
patterns={k:[''.join('#' if x in xs else '.' for x in range(N)) for xs in p] for k,p in pairs}
assert all(len(p)==N and all(len(row)==N for row in p) for p in patterns.values())
def arr(p):return np.array([[255*(c=='#') for c in row] for row in p],np.uint8)
def topology(a, conn):
 m=np.pad(a>127,1);bg,_=label(~m,structure=generate_binary_structure(2,3-conn))
 return [label(m,structure=generate_binary_structure(2,conn))[1],sum(bool(s[0].start and s[1].start and s[0].stop<m.shape[0] and s[1].stop<m.shape[1]) for s in find_objects(bg))]
def outline(f,g,p):
 path=pathops.Path();pen=path.getPen();origin=round(.88*N)*100
 for y,row in enumerate(p):
  for x,c in enumerate(row):
   if c!='#':continue
   x0=x*100;x1=x0+100;y1=origin-y*100;y0=y1-100
   pen.moveTo((x0,y0));pen.lineTo((x0,y1));pen.lineTo((x1,y1));pen.lineTo((x1,y0));pen.closePath()
 p=TTGlyphPen(None);pathops.simplify(path).draw(p);gly=p.glyph();h=Program();h.fromAssembly(['PUSHB[ ]','0','POP[ ]']);gly.program=h
 f['glyf'][g]=gly;f['hmtx'][g]=(N*100,min(x for x,y in gly.coordinates));f['maxp'].maxSizeOfInstructions=max(f['maxp'].maxSizeOfInstructions,len(h.getBytecode()));f['maxp'].maxStackElements=max(f['maxp'].maxStackElements,2)
report={};im=Image.new('RGB',(180*len(patterns),220),'white');d=ImageDraw.Draw(im)
for i,(name,grid) in enumerate(patterns.items()):
 a=arr(grid)
 d.text((i*180+3,4),name,fill='black');im.paste(Image.fromarray(255-a).resize((144,144),Image.Resampling.NEAREST),(i*180+3,24));im.paste(Image.fromarray(255-a),(i*180+3,180))
 if name=='M8005':continue
 f=TTFont(src);scale_upem(f,N*100);cm=f.getBestCmap();gM=cm[0xe012];gJ=cm[0xe013];assert gM!=gJ
 outline(f,gM,patterns['M8005']);outline(f,gJ,grid)
 uv=next(t for t in f['cmap'].tables if t.format==14);uv.uvsDict[0xe0106]=[(0x555a,gM)]
 for rec in f['name'].names:
  if rec.nameID in (1,4,6,16):rec.string=f'{name}-{N}ppem-Pair-Test'.encode(rec.getEncoding())
 out=O/f'private-{name}-{N}.ttf';f.save(out)
 face=freetype.Face(str(out));face.set_pixel_sizes(0,N)
 result={}
 for alias,key in [(0xe012,'M8005'),(0xe013,name)]:
  face.load_char(alias,freetype.FT_LOAD_RENDER);b=face.glyph.bitmap
  bits=np.array(b.buffer,np.uint8).reshape(b.rows,abs(b.pitch))[:,:b.width];full=np.zeros((N,N),np.uint8);x=face.glyph.bitmap_left;y=round(.88*N)-face.glyph.bitmap_top;full[y:y+b.rows,x:x+b.width]=bits
  assert np.array_equal(full,arr(patterns[key])),(alias,key,full)
  result[key]={'exactAlpha':True,'topology4Ink8Background':topology(full,1),'topology8Ink4Background':topology(full,2),'top3':patterns[key][:3],'inkPixels':int((full>0).sum())}
 report[name]={'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'raster':result,'explicitVariationMappings':{hex(0xe0106):gM,hex(0xe0107):gJ},'testOnly':True}
(O/f'patterns-{N}.json').write_text(json.dumps(patterns,indent=2)+'\n');(O/f'native-{N}.json').write_text(json.dumps(report,indent=2)+'\n');im.save(O/f'private-pair-preview-{N}.png');print(json.dumps(report,indent=2))

from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.ttLib.scaleUpem import scale_upem
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables.ttProgram import Program
import pathops,numpy as np,freetype,json,hashlib
from scipy.ndimage import label,find_objects
from PIL import Image,ImageDraw
O=Path(__file__).parent;src=Path('/tmp/cjkfont-0730-bitmap/private-control-400.ttf')
# Test-only pixel variants, not a claim of accepted glyph drawings.
# 8 and 10 have known fidelity loss, deliberately retained as negative controls.
patterns={
8:["..#..#..",".######.","...#....",".######.",".#....#.",".#.##.#.",".#....#.",".######."],
10:["..#...#...",".########.","....#.....",".########.",".#......#.",".#.####.#.",".#.#..#.#.",".#.####.#.",".#......#.",".########."],
12:["...#...#....","..########..","......#.....",".##########.",".....#......","..########..","..#......#..","..#.####.#..","..#.#..#.#..","..#.####.#..","..#......#..","..########.."]}
def topology(a):
 m=np.pad(a>127,1);_,nf=label(m);bg,_=label(~m);nh=sum(bool(s[0].start and s[1].start and s[0].stop<m.shape[0] and s[1].stop<m.shape[1]) for s in find_objects(bg));return [nf,nh]
def pixels(p):return np.array([[255 if c=='#' else 0 for c in row] for row in p],dtype=np.uint8)
report={}
im=Image.new('L',(450,150),255);d=ImageDraw.Draw(im)
for i,(size,grid) in enumerate(patterns.items()):
 f=TTFont(src);upem=size*100;scale_upem(f,upem);g=f.getBestCmap()[0xe013];origin=round(.88*size)*100
 path=pathops.Path();pen=path.getPen()
 a=pixels(grid)
 for y,row in enumerate(grid):
  for x,c in enumerate(row):
   if c!='#':continue
   x0=x*100;x1=x0+100;y1=origin-y*100;y0=y1-100
   pen.moveTo((x0,y0));pen.lineTo((x0,y1));pen.lineTo((x1,y1));pen.lineTo((x1,y0));pen.closePath()
 gpen=TTGlyphPen(None);pathops.simplify(path).draw(gpen);glyph=gpen.glyph()
 h=Program();h.fromAssembly(['PUSHB[ ]','0','POP[ ]']);glyph.program=h
 f['glyf'][g]=glyph;f['hmtx'][g]=(upem,min(x for x,y in glyph.coordinates));f['maxp'].maxSizeOfInstructions=max(f['maxp'].maxSizeOfInstructions,len(h.getBytecode()));f['maxp'].maxStackElements=max(f['maxp'].maxStackElements,2)
 for rec in f['name'].names:
  if rec.nameID in (1,4,6,16):rec.string=f'J8005-Pixel-{size}-Test'.encode(rec.getEncoding())
 out=O/f'private-grid-{size}.ttf';f.save(out)
 face=freetype.Face(str(out));face.set_pixel_sizes(0,size);face.load_char(0xe013,freetype.FT_LOAD_RENDER)
 b=face.glyph.bitmap;bits=np.array(b.buffer,dtype=np.uint8).reshape(b.rows,abs(b.pitch))[:,:b.width]
 full=np.zeros((size,size),dtype=np.uint8);x=face.glyph.bitmap_left;y=round(.88*size)-face.glyph.bitmap_top;full[y:y+b.rows,x:x+b.width]=bits
 exact=bool(np.array_equal(full,a));assert exact,(size,full,a)
 report[str(size)]={'grid':grid,'expectedTopology':topology(a),'nativeExact':exact,'bitmapTop':face.glyph.bitmap_top,'bitmapLeft':face.glyph.bitmap_left,'glyphSha256':hashlib.sha256(out.read_bytes()).hexdigest(),'candidateStatus':'12ppem optical candidate only' if size==12 else 'rejected form: missing inner counter' if size==8 else 'rejected form: upper crossbar omitted'}
 d.text((i*150,0),f'{size}px grid outline',fill=0);im.paste(Image.fromarray(255-full).resize((size*8,size*8),Image.Resampling.NEAREST),(i*150+4,25))
(O/'native.json').write_text(json.dumps(report,indent=2)+'\n');im.save(O/'private-grid-preview.png');print(json.dumps(report,indent=2))

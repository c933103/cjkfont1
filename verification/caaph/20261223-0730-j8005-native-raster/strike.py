from pathlib import Path
from fontTools.ttLib import TTFont,newTable
from fontTools.ttLib.tables import E_B_D_T_ as D,E_B_L_C_ as L
from fontTools.misc import sstruct
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable
import numpy as np, freetype, json, hashlib
from scipy.ndimage import label,find_objects
from PIL import Image,ImageDraw
O=Path(__file__).parent;B=Path('/tmp/cjkfont-0630-optical')
# Only two exact-size hand-designed black/white diagnostic strikes.
# Identity stays in the source outline; production selection and weight-specific tuning not implied.
designs={
12:["...#...#....","..########..","......#.....",".##########.",".....#......","..########..","..#......#..","..#.####.#..","..#.#..#.#..","..#.####.#..","..#......#..","..########.."],
14:["....#....#....","...##....##...","..##########..","........#.....",".############.",".......#......",".......#......","..##########..","..#........#..","..#..####..#..","..#..#..#..#..","..#..####..#..","..#........#..","..##########.."]}
cp=0xe013; vs=0xe0107
def bitmap(pattern):return np.array([[255 if c=='#' else 0 for c in line] for line in pattern],dtype=np.uint8)
def top(a):
 m=np.pad(a>127,1);_,nf=label(m);bg,_=label(~m);nh=sum(bool(s[0].start and s[1].start and s[0].stop<m.shape[0] and s[1].stop<m.shape[1]) for s in find_objects(bg));return [nf,nh]
def bands(a):
 q=a[-7:,a.shape[1]//2]>127;return int(np.count_nonzero(q&~np.r_[False,q[:-1]]))
def draw(path,px,char,flag=0):
 fi=freetype.Face(str(path));fi.set_pixel_sizes(0,px);fi.load_glyph(char(fi),flag|freetype.FT_LOAD_RENDER)
 b=fi.glyph.bitmap;arr=np.array(b.buffer,dtype=np.uint8).reshape(b.rows,abs(b.pitch))[:,:b.width]
 if b.pixel_mode==freetype.FT_PIXEL_MODE_MONO:
  arr=np.unpackbits(np.array(b.buffer,dtype=np.uint8).reshape(b.rows,abs(b.pitch)),axis=1)[:,:b.width]*255
 return arr,{'format':fi.glyph.format,'pixel_mode':b.pixel_mode,'advance':fi.glyph.advance.x,'top':fi.glyph.bitmap_top,'left':fi.glyph.bitmap_left}
def add(font,g):
 e=font['EBDT']=newTable('EBDT');e.version=2.;e.strikeData=[]
 l=font['EBLC']=newTable('EBLC');l.version=2.;l.strikes=[]
 for px,rows in designs.items():
  a=bitmap(rows);assert a.shape==(px,px);assert top(a)==[2,2],(px,top(a));assert bands(a)==4
  strike=L.Strike();t=strike.bitmapSizeTable
  t.colorRef=0;t.ppemX=t.ppemY=px;t.bitDepth=1;t.flags=1
  for axis in ['hori','vert']:
   m=L.SbitLineMetrics()
   for field in sstruct.getformat(L.sbitLineMetricsFormat)[1]:setattr(m,field,0)
   m.ascender=round(.88*px);m.descender=-round(.12*px);m.widthMax=px;m.caretSlopeNumerator=1
   setattr(t,axis,m)
  sub=L.eblc_index_sub_table_1(None,None);sub.indexFormat=1;sub.imageFormat=1;sub.names=[g]
  strike.indexSubTables=[sub];l.strikes.append(strike)
  b=D.ebdt_bitmap_format_1(None,None);b.metrics=D.SmallGlyphMetrics();b.metrics.height=px;b.metrics.width=px
  b.metrics.BearingX=0;b.metrics.BearingY=round(.88*px);b.metrics.Advance=px
  b.imageData=np.packbits(a>127,axis=1).tobytes();e.strikeData.append({g:b})
report={};imgs=[]
for w in (400,500,700,900):
 src=B/f'private-fit-{w}.ttf';font=TTFont(src);g=font.getBestCmap()[cp];add(font,g)
 # Test-only cmap14 and base mapping, so exact registered selector can exercise native lookup.
 # Do not propose altering real font's ordinary or IVD maps.
 for t in font['cmap'].tables:t.cmap[0x555a]=font.getBestCmap()[0xe012]
 uv=CmapSubtable.newSubtable(14);uv.platformID=0;uv.platEncID=5;uv.language=0;uv.cmap={};uv.uvsDict={vs:[(0x555a,g)]};font['cmap'].tables.append(uv)
 out=O/f'private-strike-{w}.ttf';font.save(out)
 reread=TTFont(out);assert reread['cmap'].tables[-1].format==14 or any(t.format==14 for t in reread['cmap'].tables)
 row={}
 for px in (8,10,11,12,13,14,16,24):
  selector=lambda face:face.get_char_index(cp)
  a,info=draw(out,px,selector)
  b,bi=draw(src,px,selector)
  c,ci=draw(out,px,selector,freetype.FT_LOAD_NO_BITMAP)
  assert np.array_equal(b,c),(w,px,b.shape,c.shape)
  used=px in designs
  if used:
   expected=bitmap(designs[px]);assert np.array_equal(a,expected),(w,px,a,expected)
  else:assert np.array_equal(a,b),(w,px)
  row[str(px)]={'strikeUsed':used,'baselineTopology':top(b),'candidateTopology':top(a),'candidateLowerCenterlineBands':bands(a),'advance':info['advance'],'exactNoBitmapOutline':True,'renderFormat':info['format'],'pixelMode':info['pixel_mode']}
  if w==400:imgs.append((px,b,a))
 report[str(w)]={'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'candidate_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'rows':row}
# private comparisons actual FT output, 8x pixel magnification
im=Image.new('L',(900,300),255);d=ImageDraw.Draw(im)
for i,(px,b,a) in enumerate(imgs):
 x=i*110;d.text((x+4,3),f'{px}px',fill=0);d.text((x+4,18),'outline',fill=0);d.text((x+4,140),'strike/on',fill=0)
 for yy,arr in [(34,b),(157,a)]:
  scale=4;v=Image.fromarray(255-arr).resize((arr.shape[1]*scale,arr.shape[0]*scale),Image.Resampling.NEAREST);im.paste(v,(x+4,yy))
im.save(O/'private-comparison.png');(O/'results.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=1))

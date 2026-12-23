"""Proof-only: component topology, not production glyph change."""
from pathlib import Path
from fontTools.ttLib import TTFont
import pathops, freetype, json, sys, hashlib
from PIL import Image
import numpy as np
from scipy.ndimage import label, find_objects
import fitz
p=Path(sys.argv[1]);out=Path(sys.argv[2]);pdf=Path(sys.argv[3]);key='7686 E0102';wts=(100,300,350,400,500,700,900);cp=0xe000+72
assert freetype.version()==(2,13,3)
# Reference identifies J8087 by both chart labels; threshold topology robust.
doc=fitz.open(pdf); matches=[]
for pg in doc:
 for w in pg.get_text('words'):
  if w[4]=='J8087':
   near=[q for q in pg.get_text('words') if q[4]=='E0102' and abs(q[0]-w[0])<3 and abs(q[1]-(w[1]-12))<3]
   if near:matches.append((pg,near[0]))
assert len(matches)==1;pg,q=matches[0];mid=(q[0]+q[2])/2;y=q[1];rect=fitz.Rect(mid-20,y-30,mid+20,y-1); pix=pg.get_pixmap(matrix=fitz.Matrix(8,8),clip=rect,colorspace=fitz.csGRAY,alpha=False); im=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width)
def topology(m):
 fg,n=label(m); bg,k=label(~m);holes=[]
 for i,s in enumerate(find_objects(bg),1):
  if s[0].start==0 or s[1].start==0 or s[0].stop==m.shape[0] or s[1].stop==m.shape[1]:continue
  holes.append(int((bg==i).sum()))
 return [n,len(holes)]
ref={t:topology(im<t) for t in (64,128,192)};assert list(ref.values())==[[3,3]]*3

def counts(s):
 c=list(s.contours);return [sum(not a.clockwise for a in c),sum(a.clockwise for a in c)]
def union(a,b):return pathops.op(a,b,pathops.PathOp.UNION)
def inter(a,b):return pathops.op(a,b,pathops.PathOp.INTERSECTION).area
def translates(a,n):return a.transform(1,0,0,1,0,n)
results={}; files={}
for w in wts:
 f=TTFont(p/f'combined-Sans-{w}.ttf');name=f.getBestCmap()[cp];path=pathops.Path();f.getGlyphSet()[name].draw(path.getPen());cs=list(path.contours);wit=json.loads((out/f'group-witness-{w}.json').read_text());cut=wit['strokes'][4]['contours'][1];assert len(cs)==wit['strokes'][-1]['contours'][1];
 a,b=pathops.Path(),pathops.Path()
 for c in cs[:cut]:a.addPath(c)
 for c in cs[cut:]:b.addPath(c)
 a=pathops.simplify(a);b=pathops.simplify(b);orig=union(a,b);old=counts(orig);gap=10 # fixed design margin in font units, not raster-fitted
 # Keep only a bounded vertical separation of complete components; preserve every
 # internal stroke. Require orthogonal vertical tolerance (not Euclidean distance).
 if old==[3,3] and inter(a,b)<.001 and inter(translates(a,-gap),b)<.001:n=0
 else:
  n=next((n for n in range(gap, int(880-a.bounds[3])+1) if inter(translates(a,n-gap),b)<.001 and counts(union(translates(a,n-gap),b))==[3,3] and counts(union(translates(a,n),b))==[3,3]),None)
 if n is None:results[w]={'oldTopology':old,'oldIntersection':inter(a,b),'feasible':False};continue
 # Shift points in upper components only; retain font coordinates, advance, and other glyphs.
 g=f['glyf'][name];coords,ends,flags=g.getCoordinates(f['glyf']); upperLast=ends[cut-1];oldcoords=list(coords);advance=f['hmtx'][name];
 for j in range(upperLast+1):coords[j]=(coords[j][0],coords[j][1]+n)
 g.recalcBounds(f['glyf']);assert g.yMax<=880 and f['hmtx'][name]==advance and all(coords[j]==oldcoords[j] for j in range(upperLast+1,len(coords)))
 file=out/f'private-gap-{w}.ttf';f.save(file);files[w]=file
 ff=TTFont(file);z=pathops.Path();ff.getGlyphSet()[name].draw(z.getPen());zz=pathops.simplify(z);assert counts(zz)==[3,3];
 results[w]={'oldTopology':old,'newTopology':counts(zz),'oldIntersection':inter(a,b),'shiftFontUnits':n,'guardMargin':gap,'oldArea':orig.area,'newArea':zz.area,'upperBounds':list(a.bounds),'newBounds':list(zz.bounds),'advanceLsb':list(advance),'feasible':True,'upperContourEnd':cut,'amountAreaLostToOverlap':a.area+b.area-orig.area}

ft={('old',w):freetype.Face(str(p/f'combined-Sans-{w}.ttf')) for w in wts};ft.update({('gap',w):freetype.Face(str(f)) for w,f in files.items()});mat=freetype.Matrix(65536,0,0,65536)
measure=[]
if len(files)==len(wts):
 for px in (12,16,24,32,48,64,96,128):
  for ph in ((0,0),(16,48),(48,16)):
   for mode,flag in [('default',freetype.FT_LOAD_DEFAULT),('unhinted',freetype.FT_LOAD_NO_HINTING),('light',freetype.FT_LOAD_TARGET_LIGHT)]:
    vals={}
    for v in ('old','gap'):
     inks=[];tops=[]
     for w in wts:
      f=ft[v,w]; f.set_pixel_sizes(0,px);f.set_transform(mat,freetype.Vector(*ph));f.load_char(cp,flag|freetype.FT_LOAD_RENDER);b=f.glyph.bitmap;raw=np.array(b.buffer,dtype=np.uint8).reshape(b.rows,abs(b.pitch))[:,:b.width];inks.append(int(raw.sum()));tops.append(topology(np.pad(raw>127,1)))
     vals[v]={'inks':inks,'descendingPairs':sum(b<a for a,b in zip(inks,inks[1:])),'topologyAt128':tops}
    measure.append({'px':px,'phase':ph,'mode':mode,**vals})
summary={m:{v:sum(q[v]['descendingPairs'] for q in measure if q['mode']==m) for v in ('old','gap')} for m in ('default','unhinted','light')}
report={'reference':{'pdfSHA256':hashlib.sha256(pdf.read_bytes()).hexdigest(),'page':pg.number+1,'label':'J8087','selector':'E0102','clip':list(rect),'thresholdTopologies':ref},'components':results,'rasterReversals':summary,'raster':measure,'result':'experimental single-glyph discriminator, not a production correction'};(out/'component-gap.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k!='raster'},indent=2))

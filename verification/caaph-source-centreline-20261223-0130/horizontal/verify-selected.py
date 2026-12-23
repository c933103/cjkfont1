import os
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen
import freetype,pathops,numpy as np,json
from scipy.ndimage import label,find_objects
from PIL import Image, ImageDraw
p=Path(os.environ['CAAPH_INPUT_DIR']);out=Path(__file__).parent; cp=0xe048; wts=(100,300,350,400,500,700,900)
assert freetype.version()==(2,13,3)
def record(f,g):
 pen=RecordingPen();f.getGlyphSet()[g].draw(pen);return pen.value
def top(m):
 fg,n=label(m); bg,k=label(~m)
 return [n,sum(sl[0].start>0 and sl[1].start>0 and sl[0].stop<m.shape[0] and sl[1].stop<m.shape[1] for sl in find_objects(bg))]
def raster(file):
 f=freetype.Face(str(file));m=freetype.Matrix(65536,0,0,65536);rec={}
 for px in (12,16,24,32,48,64,96,128):
  for i,ph in enumerate(((0,0),(16,48),(48,16))):
   for mode,flag in [('default',freetype.FT_LOAD_DEFAULT),('unhinted',freetype.FT_LOAD_NO_HINTING),('light',freetype.FT_LOAD_TARGET_LIGHT)]:
    f.set_pixel_sizes(0,px);f.set_transform(m,freetype.Vector(*ph));f.load_char(cp,flag|freetype.FT_LOAD_RENDER);b=f.glyph.bitmap;raw=np.array(b.buffer,dtype=np.uint8).reshape(b.rows,abs(b.pitch))[:,:b.width];rec[f'{px}/{mode}/{i}']={'ink':int(raw.sum()),'top':top(np.pad(raw>127,1))}
 return rec
oldrows={};newrows={};chosen={}; detail={}
for w in wts:
 src=p/f'combined-Sans-{w}.ttf';old=TTFont(src);name=old.getBestCmap()[cp];oldrows[w]=raster(src)
 target=out/f'private-source-{w}.ttf'
 if not target.exists():chosen[w]=src;newrows[w]=oldrows[w];continue
 cand=TTFont(target);g=cand['glyf'][name];g.recalcBounds(cand['glyf']);oldm=old['hmtx'][name]
 cand['hmtx'][name]=(oldm[0],g.xMin)
 correct=out/f'private-metrics-{w}.ttf';cand.save(correct);chosen[w]=correct
 c=TTFont(correct);assert c.getBestCmap()==old.getBestCmap()
 assert all(c['hmtx'][n]==old['hmtx'][n] and record(c,n)==record(old,n) for n in c.getGlyphOrder() if n!=name)
 assert c['hmtx'][name][0]==oldm[0] and c['hmtx'][name][1]==c['glyf'][name].xMin
 pp=pathops.Path();c.getGlyphSet()[name].draw(pp.getPen());q=pathops.simplify(pp)
 detail[w]={'oldHmtx':list(oldm),'newHmtx':list(c['hmtx'][name]),'unchangedOthers':len(c.getGlyphOrder())-1,'topology':[sum(not x.clockwise for x in q.contours),sum(x.clockwise for x in q.contours)],'area':q.area}
 assert detail[w]['topology']==[3,3]
 newrows[w]=raster(correct)
summary={}
for mode in ('default','unhinted','light'):
 keys=[k for k in oldrows[100] if mode in k];rev=[];oldrev=[]
 for k in keys:
  for a,b in zip(wts,wts[1:]):
   delta=newrows[b][k]['ink']-newrows[a][k]['ink'];old=oldrows[b][k]['ink']-oldrows[a][k]['ink']
   if delta<0:rev.append([k,a,b,delta])
   if old<0:oldrev.append([k,a,b,old])
 lost=[[w,k] for w in wts for k in keys if oldrows[w][k]['top']==[3,3] and newrows[w][k]['top']!=[3,3]]
 summary[mode]={'oldReversals':oldrev,'newReversals':rev,'lostTopology':lost,'newMatches':sum(newrows[w][k]['top']==[3,3] for w in wts for k in keys),'oldMatches':sum(oldrows[w][k]['top']==[3,3] for w in wts for k in keys)}
print(json.dumps({'details':detail,'summary':summary},indent=2))
sheet=Image.new('L',(700,280),255);d=ImageDraw.Draw(sheet)
for j,w in enumerate(wts):
 for i,file in enumerate([p/f'combined-Sans-{w}.ttf',chosen[w]]):
  face=freetype.Face(str(file));face.set_pixel_sizes(0,88);face.load_char(cp,freetype.FT_LOAD_RENDER);b=face.glyph.bitmap;raw=np.array(b.buffer,dtype=np.uint8).reshape(b.rows,abs(b.pitch))[:,:b.width];im=Image.fromarray(255-raw);sheet.paste(im,(j*100+max(0,face.glyph.bitmap_left),i*130+94-face.glyph.bitmap_top));d.text((j*100+30,i*130+110),str(w),fill=90)
sheet.save(out/'private-metrics-comparison.png')

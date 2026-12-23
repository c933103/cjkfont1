from pathlib import Path
import os,json,freetype,numpy as np
from PIL import Image,ImageDraw
p=Path(os.environ['CAAPH_INPUT_DIR']);root=Path(__file__).parent
d=json.load(open(p/'combined-verification.json'));cp=int(next(x['outlines'] for x in d if x['weight']==900)['555A E0107']['pua'],16)
r=json.load(open(root/'endpoint-grid-limits.json'));rows=[]
for w,v in r.items():
 for name,old,new in v['failures']:
  grid,px,mode,i=name.split('/');px=int(px);i=int(i)
  phases={'prior':((8,24),(24,56),(56,8)),'second':((4,36),(20,52),(44,12))}
  ph=phases[grid][i];flag={'default':freetype.FT_LOAD_DEFAULT,'unhinted':freetype.FT_LOAD_NO_HINTING,'light':freetype.FT_LOAD_TARGET_LIGHT}[mode]
  glyph=[]
  for fpath in (p/f'combined-Sans-{w}.ttf',root/f'private-augmented-{w}.ttf'):
   face=freetype.Face(str(fpath));face.set_pixel_sizes(0,px);face.set_transform(freetype.Matrix(65536,0,0,65536),freetype.Vector(*ph));face.load_char(cp,flag|freetype.FT_LOAD_RENDER)
   slot=face.glyph;b=slot.bitmap;raw=np.array(b.buffer,dtype=np.uint8).reshape(b.rows,abs(b.pitch))[:,:b.width];left=slot.bitmap_left;top=slot.bitmap_top
   canvas=np.zeros((24,24),np.uint8);xx=3+left;yy=18-top;canvas[yy:yy+raw.shape[0],xx:xx+raw.shape[1]]=raw
   glyph.append(canvas)
  rows.append((f'{w} {px}px {mode} {grid}/{i}',*glyph))
img=Image.new('RGB',(820,len(rows)*175+35),'white');draw=ImageDraw.Draw(img);draw.text((12,4),'J8005 — original / candidate, antialiased and thresholded (>127)',fill='black')
for i,(name,a,b) in enumerate(rows):
 y=i*175+35;draw.text((8,y+6),name,fill='black')
 for j,c in enumerate((a,b,(a>127)*255,(b>127)*255)):
  px=Image.fromarray((255-c).astype(np.uint8),'L').resize((144,144),Image.Resampling.NEAREST).convert('RGB');img.paste(px,(190+j*155,y+18))
img.save(root/'private-loss-contact.png')

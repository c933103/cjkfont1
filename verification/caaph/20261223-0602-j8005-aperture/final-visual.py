from pathlib import Path
import os,json,freetype,numpy as np
from PIL import Image,ImageDraw
p=Path(os.environ['CAAPH_INPUT_DIR']);root=Path(__file__).parent;final=root/'height/locked/aperture'
d=json.load(open(p/'combined-verification.json'));cp=int(next(x['outlines'] for x in d if x['weight']==900)['555A E0107']['pua'],16)
rows=[]
for w in (400,500,700,900):
 for size in (11,14,17,32,64):
  a=[]
  for path in (p/f'combined-Sans-{w}.ttf',final/f'private-aperture-joint-{w}.ttf'):
   f=freetype.Face(str(path));f.set_pixel_sizes(0,size);f.set_transform(freetype.Matrix(65536,0,0,65536),freetype.Vector(10,22))
   f.load_char(cp,freetype.FT_LOAD_DEFAULT|freetype.FT_LOAD_RENDER);b=f.glyph.bitmap;raw=np.array(b.buffer,dtype=np.uint8).reshape(b.rows,abs(b.pitch))[:,:b.width];c=np.zeros((size+20,size+20),np.uint8);x=8+f.glyph.bitmap_left;y=8+size-f.glyph.bitmap_top;c[y:y+raw.shape[0],x:x+raw.shape[1]]=raw
   a.append(c)
  rows.append((w,size,a))
img=Image.new('RGB',(1080,4*230+40),'white');draw=ImageDraw.Draw(img);draw.text((12,6),'J8005 same-size default antialiasing — baseline left, aperture candidate right',fill='black')
for w,size,a in rows:
 j=(400,500,700,900).index(w);i=(11,14,17,32,64).index(size);x=i*215;y=j*230+36;draw.text((x+5,y),f'{w} / {size}px',fill='black')
 for offset,z in zip((5,108),a):
  cell=Image.fromarray(255-z).resize((100,100),Image.Resampling.NEAREST).convert('RGB');img.paste(cell,(x+offset,y+22))
img.save(root/'private-final-contact.png')

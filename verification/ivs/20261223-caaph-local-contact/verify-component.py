from pathlib import Path
from fontTools.ttLib import TTFont
import json,sys
import numpy as np
from PIL import Image, ImageDraw
import freetype
p=Path('/tmp/cjkfont-caaph-phase2000');oldgap=Path('/tmp/cjkfont-2330-geometry');loc=Path('component-local');cp=0xe000+72;weights=(100,300,350,400,500,700,900);rec={}
im=Image.new('L',(7*135,3*150),255);draw=ImageDraw.Draw(im)
for i,w in enumerate(weights):
 old=p/f'combined-Sans-{w}.ttf';new=loc/f'private-local-{w}.ttf';new=new if new.exists() else old
 a,b=TTFont(old),TTFont(new);name=a.getBestCmap()[cp];assert a.getBestCmap()==b.getBestCmap() and a['hmtx'].metrics==b['hmtx'].metrics
 unaffected=0
 for glyph in a.getGlyphOrder():
  if glyph==name:continue
  ag,bg=a['glyf'][glyph],b['glyf'][glyph]
  aa,ae,af=ag.getCoordinates(a['glyf']);bb,be,bf=bg.getCoordinates(b['glyf'])
  assert list(aa)==list(bb) and list(ae)==list(be) and list(af)==list(bf),(w,glyph)
  unaffected+=1
 rec[w]={'unaffected':unaffected,'cmapSame':True,'hmtxSame':True,'modified':new!=old}
 for j,file in enumerate((old,oldgap/f'private-gap-{w}.ttf',new)):
  f=freetype.Face(str(file));f.set_pixel_sizes(0,96);f.load_char(cp,freetype.FT_LOAD_RENDER|freetype.FT_LOAD_NO_HINTING);bt=f.glyph.bitmap;arr=np.array(bt.buffer,dtype=np.uint8).reshape(bt.rows,abs(bt.pitch))[:,:bt.width];pic=Image.fromarray(255-arr);im.paste(pic,(i*135+12,j*150+110-f.glyph.bitmap_top));draw.text((i*135+12,j*150+118),str(w),fill=0)
im.save('private-component-comparison.png')
Path('component-verification.json').write_text(json.dumps(rec,indent=2)+'\n');print(json.dumps(rec))

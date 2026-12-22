from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json
p=Path(__file__).parent;r=Path('/tmp/cjkfont-caaph-clearance1533');old=Path('/tmp/cjkfont-caaph-new1507')
keys=sorted(json.load(open(p/'root-map.json')),key=lambda k:tuple(int(x,16)for x in k.split()))
chosen=json.load(open(p/'selected-geometry.json')); changed=[x for x in chosen if x['variant']!=0]
rows=4;cols=5; cellw=315;cellh=205
paths=[old/'selected-Sans-400.ttf',old/'selected-Sans-900.ttf',r/'geometry-Sans-900.ttf',p/'geometry-Sans-900.ttf']
for start in range(0,len(changed),rows*cols):
 im=Image.new('RGB',(cols*cellw,rows*cellh),'white');d=ImageDraw.Draw(im)
 for j,z in enumerate(changed[start:start+rows*cols]):
  x=(j%cols)*cellw;y=j//cols*cellh;k=z['key'];c=0xe000+keys.index(k)
  d.text((x+5,y+4),k+'  '+str(z['variant']),fill='black')
  for a,t in enumerate(('Regular','old Black','prior','robust')):d.text((x+4+a*77,y+22),t,fill='black')
  for a,f in enumerate(paths):
   for n,px in enumerate((64,24)):
    ft=ImageFont.truetype(str(f),px)
    tile=Image.new('L',(px*2,px*2),255);ImageDraw.Draw(tile).text((px,px),chr(c),font=ft,fill=0,anchor='mm')
    if px==24:tile=tile.resize((128,128),Image.Resampling.NEAREST)
    tile=tile.crop((26,26,102,102));im.paste(tile,(x+a*77,y+38+n*79))
  d.line((x,y+cellh-2,x+cellw,y+cellh-2),fill='#bbbbbb')
 im.save(p/f'review-{start//(rows*cols)+1}.png')

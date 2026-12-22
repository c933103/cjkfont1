import json, pathlib
from ctypes import string_at
from PIL import Image, ImageDraw, ImageFont
import freetype as ft
import uharfbuzz as hb
root=pathlib.Path('/tmp/cjkfont-mj-alts1212')
x=json.load((root/'alternates.json').open())
rows=[r for r in x['rows'] if r['shared_best'] and all(r['styles'][k]['best_other'] and r['styles'][k]['delta']>=.02 for k in ('Serif','Sans'))]
src=pathlib.Path('/tmp/cjkfont-seriffull1026')
paths={'IPA':pathlib.Path('/tmp/cjkfont-mj0530/ipamjm.ttf'),'Serif':src/'Serif/OTC/NotoSerifCJK-Regular.ttc','Sans':src/'Sans/OTC/NotoSansCJK-Regular.ttc'}
faces={}; fonts={}
for k,p in paths.items():
 f=ft.Face(str(p),index=0);f.set_pixel_sizes(0,160);faces[k]=f;fonts[k]=hb.Font(hb.Face(hb.Blob(p.read_bytes()),0))
def glyph(k,g):
 f=faces[k];f.load_glyph(g,ft.FT_LOAD_NO_HINTING|ft.FT_LOAD_RENDER);bm=f.glyph.bitmap
 img=Image.frombytes('L',(bm.pitch,bm.rows),string_at(bm._FT_Bitmap.buffer,bm.rows*bm.pitch)).crop((0,0,bm.width,bm.rows))
 return img
W,H=1020, len(rows)*190+42
im=Image.new('RGB',(W,H),'white');d=ImageDraw.Draw(im)
label=ImageFont.truetype('DejaVuSans.ttf',14); small=ImageFont.truetype('DejaVuSans.ttf',12)
for j,t in enumerate(['ID','IPAmj reference','Serif current','Serif alternate','Sans current','Sans alternate']):
 d.text((j*170+5,5),t,font=label,fill='black')
for i,r in enumerate(rows):
 b,s=int(r['base'],16),int(r['selector'],16);y=42+i*190
 d.text((8,y+20),f"U+{r['base']} {r['selector']}\n{r['MJ']}\n{r['donor']} -> {','.join(r['shared_best'])}\n{r['external_agreement']}",font=label,fill='black',spacing=5)
 g=[('IPA',fonts['IPA'].get_variation_glyph(b,s))]
 for k in ('Serif','Sans'):
  g += [(k,r['styles'][k]['current_gid']),(k,r['styles'][k]['scores'][0]['gid'])]
 for j,(k,gid) in enumerate(g,1):
  a=glyph(k,gid); im.paste((0,0,0),(j*170+(170-a.width)//2,y+(160-a.height)//2),a)
  if j>1:
   z=r['styles'][k]; score=z['score'] if j in (2,4) else z['scores'][0]['score']
   d.text((j*170+8,y+164),f"gid {gid} score {score:.3f}",font=small,fill='black')
 d.line((0,y+188,W,y+188),fill='#cccccc')
im.save(root/'top8-comparison.png')
print([(r['base'],r['selector'],r['donor'],r['shared_best'],r['styles']['Serif']['delta'],r['styles']['Sans']['delta'],r['external_agreement']) for r in rows])

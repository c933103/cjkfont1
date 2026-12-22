"""Test every experimental CAAPH selector on both actual candidate collections."""
import sys,json
from pathlib import Path
from hashlib import sha256
from ctypes import string_at
from fontTools.pens.recordingPen import RecordingPen
import uharfbuzz as hb
import freetype as ft
import numpy as np

family=sys.argv[1];root=Path('/workspace/scratch/bbca2890f602/cjkfont-caaph-integration1514')/family
prior=Path('/workspace/scratch/bbca2890f602/cjkfont-caaph-v4-outputs1135')/f'{family}-Regular'
p=Path('/tmp/cjkfont-caaph-new1507')
keys=sorted(json.load(open(p/'root-map.json')),key=lambda k:tuple(int(x,16) for x in k.split()))
langs=('ja','ko','zh-Hans','zh-Hant','zh-HK','und');dirs=('ltr','ttb')
preview=ft.Face(str(p/f'preview-{family}-400.ttf'))
def faces(path):
 b=hb.Blob.from_file_path(str(path));return [hb.Font(hb.Face(b,i)) for i in range(hb.Face(b).count)]
def geom(f,g):
 pen=RecordingPen();f.draw_glyph_with_pen(g,pen)
 return (f.get_glyph_h_advance(g),f.get_glyph_v_advance(g),f.get_glyph_v_origin(g),pen.value)
def shape(f,codepoints,lang,dr):
 b=hb.Buffer();b.add_codepoints(codepoints);b.script,b.language,b.direction='hani',lang,dr
 hb.shape(f,b);return [x.codepoint for x in b.glyph_infos]
def mask(face,g,px):
 face.set_pixel_sizes(0,px);face.load_glyph(g,ft.FT_LOAD_NO_HINTING|ft.FT_LOAD_RENDER);bm=face.glyph.bitmap
 m=np.frombuffer(string_at(bm._FT_Bitmap.buffer,bm.rows*bm.pitch),dtype=np.uint8).reshape(bm.rows,bm.pitch)[:,:bm.width]>127
 out=np.zeros((2*px,2*px),dtype=bool)
 y=px-face.glyph.bitmap_top;x=px//2+face.glyph.bitmap_left
 out[y:y+m.shape[0],x:x+m.shape[1]]=m
 return out
types={t:(root/f'CJKFont1{t}{family}-Regular.ttc',prior/f'CJKFont1{t}{family}-Regular.ttc')for t in ('Unicode','Han')}
new={t:faces(n) for t,(n,o) in types.items()};old={t:faces(o) for t,(n,o) in types.items()}
e=len(new['Unicode'])//2
out=[];shape_count=0;old_count=0;seenbases=set()
for i,key in enumerate(keys):
 c,v=map(lambda x:int(x,16),key.split());owners=[]
 for t,fonts in new.items():
  for j,f in enumerate(fonts):
   if c not in f.face.unicodes:continue
   gid=f.get_variation_glyph(c,v);assert gid and gid!=f.get_nominal_glyph(c),(key,t,j,gid)
   assert geom(f,gid)[:3]==(1000,-1000,(500,880)),(key,t,j)
   for lang in langs:
    for dr in dirs:
     assert shape(f,[c,v],lang,dr)==[gid],(key,t,j,lang,dr)
     shape_count+=1
   prev=old[t][j]
   if (c,t,j) not in seenbases:
    seenbases.add((c,t,j))
    assert geom(f,f.get_nominal_glyph(c))==geom(prev,prev.get_nominal_glyph(c)),(key,t,j,'nominal')
    old_count+=1
    for pv in prev.face.variation_selectors:
     pg=prev.get_variation_glyph(c,pv)
     if pg:
      assert geom(f,f.get_variation_glyph(c,pv))==geom(prev,pg),(key,t,j,pv)
      old_count+=1
   owners.append((t,j,gid))
 assert len(owners)==e and len({t for t,j,g in owners})==1,(key,owners)
 pg=preview.get_char_index(0xe000+i);assert pg
 # Shared tables already independently checked by verify.py; compare one representative owner.
 t,j,gid=owners[0];face=ft.Face(str(types[t][0]),index=j);scores={}
 for px in (192,384):
  a=mask(preview,pg,px);b=mask(face,gid,px)
  dice=2*np.count_nonzero(a&b)/(np.count_nonzero(a)+np.count_nonzero(b));scores[str(px)]=float(dice)
  if t=='Han': assert dice==1,(key,scores)
 out.append({'key':key,'owner':t,'faces':len(owners),'dice':scores})
print(json.dumps({'family':family,'newPairs':len(out),'editions':e,'shaping':shape_count,'unchangedOutlineMetricChecks':old_count,'minCoreDice':min(min(r['dice'].values())for r in out if r['owner']=='Unicode'),'minExtendedDice':min(min(r['dice'].values())for r in out if r['owner']=='Han'),'perPair':out},indent=2))

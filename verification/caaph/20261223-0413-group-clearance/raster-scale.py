import json,os,numpy as np,freetype
from pathlib import Path
from scipy.ndimage import label,find_objects
p=Path(os.environ['CAAPH_INPUT_DIR']);root=Path(__file__).parent;exp=next(x['outlines'] for x in json.load(open(p/'combined-verification.json')) if x['weight']==900)
assert freetype.version()==(2,13,3)
spec={'70CE E0101':{700:root/'private-candidate-700.ttf',900:Path(os.environ['CAAPH_PREVIOUS_DIR'])/'gapfix/private-candidate-900.ttf'},'502A E0102':{900:root/'j8067-mouth-fine/private-candidate-900.ttf'}}
out={}
for key,variants in spec.items():
 cp=int(exp[key]['pua'],16);z={}
 for w,candidate in variants.items():
  vv={}
  for stage,path in [('baseline',p/f'combined-Sans-{w}.ttf'),('candidate',candidate)]:
   f=freetype.Face(str(path));d={}
   for px in (24,32,48,64,96,128,144,192,256,512,1024):
    f.set_pixel_sizes(0,px);f.load_char(cp,freetype.FT_LOAD_NO_HINTING|freetype.FT_LOAD_RENDER);b=f.glyph.bitmap;raw=np.array(b.buffer,dtype=np.uint8).reshape(b.rows,abs(b.pitch))[:,:b.width];mask=np.pad(raw>127,1);_,n=label(mask);bg,_=label(~mask);h=sum(bool(s[0].start and s[1].start and s[0].stop<mask.shape[0] and s[1].stop<mask.shape[1]) for s in find_objects(bg));d[px]=[n,h]
   vv[stage]=d
  z[w]=vv
 out[key]=z
(root/'raster-scale.json').write_text(json.dumps(out,indent=2)+'\n')
for k,x in out.items():
 print(k,[(w,v['candidate']) for w,v in x.items()])

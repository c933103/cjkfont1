from pathlib import Path
import json,os,numpy as np,freetype
from scipy.ndimage import label,find_objects
p=Path(os.environ['CAAPH_INPUT_DIR']);key='70CE E0101';exp=next(x['outlines'] for x in json.load(open(p/'combined-verification.json')) if x['weight']==900);cp=int(exp[key]['pua'],16)
assert freetype.version()==(2,13,3)
out={}
for path in [p/'combined-Sans-500.ttf',p/'combined-Sans-700.ttf',p/'combined-Sans-900.ttf',Path('private-candidate-900.ttf'),Path('taper/private-candidate-900.ttf'),Path('gapfix/private-candidate-900.ttf')]:
 f=freetype.Face(str(path));z={}
 for px in (32,48,64,96,128,144,192,256,512,1024):
  f.set_pixel_sizes(0,px);f.load_char(cp,freetype.FT_LOAD_NO_HINTING|freetype.FT_LOAD_RENDER);b=f.glyph.bitmap;raw=np.array(b.buffer,dtype=np.uint8).reshape(b.rows,abs(b.pitch))[:,:b.width];mask=np.pad(raw>127,1);_,n=label(mask);bg,_=label(~mask);h=sum(bool(s[0].start and s[1].start and s[0].stop<mask.shape[0] and s[1].stop<mask.shape[1]) for s in find_objects(bg));z[px]=[n,h]
 out[str(path) if not path.is_absolute() else path.name]=z
print(json.dumps(out,indent=2)); Path('raster-scale.json').write_text(json.dumps(out,indent=2)+'\n')

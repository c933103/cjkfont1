"""Independent held-out sizes and subpixel phases, no refitting."""
from pathlib import Path
import json,os,numpy as np,freetype
from scipy.ndimage import label,find_objects
from PIL import Image
p=Path(os.environ['CAAPH_INPUT_DIR']);root=Path(__file__).parent;out=Path(__file__).parent
data=json.load(open(p/'combined-verification.json'));exp=next(x['outlines'] for x in data if x['weight']==900)
assert freetype.version()==(2,13,3)
wts=(100,300,350,400,500,700,900); sizes=(13,15,18,22,27,37,52,73,84,104,144); phases=((8,24),(24,56),(56,8))
def raster(f,cp,px,ph,flag):
 f.set_pixel_sizes(0,px);f.set_transform(freetype.Matrix(65536,0,0,65536),freetype.Vector(*ph));f.load_char(cp,flag|freetype.FT_LOAD_RENDER);b=f.glyph.bitmap;raw=np.array(b.buffer,dtype=np.uint8).reshape(b.rows,abs(b.pitch))[:,:b.width];mask=np.pad(raw>127,1);_,n=label(mask);bg,_=label(~mask);h=sum(bool(s[0].start and s[1].start and s[0].stop<mask.shape[0] and s[1].stop<mask.shape[1]) for s in find_objects(bg));return [int(raw.sum()),[n,h]]

key='502A E0102';expected=[2,2];cp=int(exp[key]['pua'],16)
baseline={w:freetype.Face(str(p/f'combined-Sans-{w}.ttf')) for w in wts}
bold=baseline[700];black=freetype.Face(str(root.parent/'j8067/private-candidate-900.ttf'))
onlyBlack={**baseline,900:black};both={**onlyBlack,900:freetype.Face(str(root/'private-candidate-900.ttf'))}
report={}
for mode,flag in [('default',freetype.FT_LOAD_DEFAULT),('unhinted',freetype.FT_LOAD_NO_HINTING),('light',freetype.FT_LOAD_TARGET_LIGHT)]:
 matches=[0,0,0];blackMatches=[0,0];lossAll=[];lossBlack=[];newNegAll=[];newNegBlack=[];revs=[0,0,0]
 for px in sizes:
  for ph in phases:
   a=[[raster(fs[w],cp,px,ph,flag) for w in wts] for fs in (baseline,onlyBlack,both)]
   for i,v in enumerate(a):matches[i]+=sum(k[1]==expected for k in v)
   for i,q in enumerate((a[0],a[2])):blackMatches[i]+=q[-1][1]==expected
   for w,x,y,z in zip(wts,*a):
    if x[1]==expected and z[1]!=expected:lossAll.append([px,ph,w])
    if y[1]==expected and z[1]!=expected:lossBlack.append([px,ph,w])
   for i,(wa,wb) in enumerate(zip(wts,wts[1:])):
    ds=[v[i+1][0]-v[i][0] for v in a]
    for j,d in enumerate(ds):revs[j]+=d<0
    if ds[2]<0:
     if ds[0]>=0:newNegAll.append([px,ph,wa,wb,ds[2]])
     if ds[1]>=0:newNegBlack.append([px,ph,wa,wb,ds[2]])
 report[mode]={'matchesBaselineTerminalOnlyRefined':matches,'blackMatches':blackMatches,'lossVsBaseline':lossAll,'lossVsTerminalOnly':lossBlack,'newNegativeVsBaseline':newNegAll,'newNegativeVsTerminalOnly':newNegBlack,'reversalsBaselineTerminalOnlyRefined':revs}
(out/'heldout.json').write_text(json.dumps({'sizes':sizes,'phases':phases,'report':report},indent=2)+'\n');print(json.dumps(report,indent=2))

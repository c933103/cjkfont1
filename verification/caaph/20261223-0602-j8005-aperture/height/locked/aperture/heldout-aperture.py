from pathlib import Path
import json,os,numpy as np,freetype
from scipy.ndimage import label,find_objects
p=Path(os.environ['CAAPH_INPUT_DIR']);root=Path(__file__).parent
data=json.load(open(p/'combined-verification.json'));exp=next(x['outlines'] for x in data if x['weight']==900)
assert freetype.version()==(2,13,3)
wts=(100,300,350,400,500,700,900)
def ras(f,cp,px,ph,flag):
 f.set_pixel_sizes(0,px);f.set_transform(freetype.Matrix(65536,0,0,65536),freetype.Vector(*ph));f.load_char(cp,flag|freetype.FT_LOAD_RENDER);b=f.glyph.bitmap;raw=np.array(b.buffer,dtype=np.uint8).reshape(b.rows,abs(b.pitch))[:,:b.width];mask=np.pad(raw>127,1);_,n=label(mask);bg,_=label(~mask);h=sum(bool(s[0].start and s[1].start and s[0].stop<mask.shape[0] and s[1].stop<mask.shape[1]) for s in find_objects(bg));return [int(raw.sum()),[n,h]]
key='555A E0107';cp=int(exp[key]['pua'],16)
baseline={w:freetype.Face(str(p/f'combined-Sans-{w}.ttf')) for w in wts}
joint={**baseline,**{w:freetype.Face(str(root/f'private-aperture-joint-{w}.ttf')) for w in (400,500,700,900)}}
sets={'thirdPriorHoldout':((10,19,21,25,29,39,44,68,92,120,156),((2,14),(30,50),(50,30))), 'fourthPriorHoldout':((9,10,11,17,23,33,46,62,88,136,176),((6,18),(34,42),(54,62))), 'fifthIndependent':((10,12,14,16,19,28,35,49,66,100,152),((10,22),(38,10),(58,46)))}
report={}
for dataset,(sizes,phases) in sets.items():
 report[dataset]={}
 for mode,flag in [('default',freetype.FT_LOAD_DEFAULT),('unhinted',freetype.FT_LOAD_NO_HINTING),('light',freetype.FT_LOAD_TARGET_LIGHT)]:
  matches=[0,0];loss=[];fresh=[];revs=[0,0]
  for px in sizes:
   for ph in phases:
    a=[[ras(fs[w],cp,px,ph,flag) for w in wts] for fs in (baseline,joint)]
    for i,v in enumerate(a):matches[i]+=sum(k[1]==[2,2] for k in v)
    for w,x,y in zip(wts,*a):
     if x[1]==[2,2] and y[1]!=[2,2]:loss.append([px,ph,w])
    for i,(wa,wb) in enumerate(zip(wts,wts[1:])):
     ds=[v[i+1][0]-v[i][0] for v in a]
     for j,d in enumerate(ds):revs[j]+=d<0
     if ds[1]<0<=ds[0]:fresh.append([px,ph,wa,wb,ds[1]])
  report[dataset][mode]={'matchesBaselineJoint':matches,'lossVsBaseline':loss,'newNegativeVsBaseline':fresh,'reversalsBaselineJoint':revs,'maxPossible':len(sizes)*len(phases)*len(wts)}
(root/'heldout-aperture.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))

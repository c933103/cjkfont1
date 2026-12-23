"""Independent held-out sizes and subpixel phases, no refitting."""
from pathlib import Path
import json,os,numpy as np,freetype
from scipy.ndimage import label,find_objects
from PIL import Image
p=Path(os.environ['CAAPH_INPUT_DIR']);root=Path(__file__).parent.parent;out=Path(__file__).parent
data=json.load(open(p/'combined-verification.json'));exp=next(x['outlines'] for x in data if x['weight']==900)
assert freetype.version()==(2,13,3)
wts=(100,300,350,400,500,700,900); sizes=(13,15,18,22,27,37,52,73,84,104,144); phases=((8,24),(24,56),(56,8))
def raster(f,cp,px,ph,flag):
 f.set_pixel_sizes(0,px);f.set_transform(freetype.Matrix(65536,0,0,65536),freetype.Vector(*ph));f.load_char(cp,flag|freetype.FT_LOAD_RENDER);b=f.glyph.bitmap;raw=np.array(b.buffer,dtype=np.uint8).reshape(b.rows,abs(b.pitch))[:,:b.width];mask=np.pad(raw>127,1);_,n=label(mask);bg,_=label(~mask);h=sum(bool(s[0].start and s[1].start and s[0].stop<mask.shape[0] and s[1].stop<mask.shape[1]) for s in find_objects(bg));return [int(raw.sum()),[n,h]]
report={}
for key,expected,variant in [('7686 E0102',[3,3],'terminal'),('5E73 E0105',[2,0],'simple')]:
 cp=int(exp[key]['pua'],16);faces0={w:freetype.Face(str(p/f'combined-Sans-{w}.ttf')) for w in wts}
 if variant=='terminal': files={w:root/variant/f'private-joint-{w}.ttf' for w in wts}
 else:files={900:root/variant/'private-candidate-900.ttf'}
 faces1={w:freetype.Face(str(files[w])) if w in files and files[w].exists() else faces0[w] for w in wts}
 result={}
 for mode,flag in [('default',freetype.FT_LOAD_DEFAULT),('unhinted',freetype.FT_LOAD_NO_HINTING),('light',freetype.FT_LOAD_TARGET_LIGHT)]:
  losses=[];fresh=[];oldrev=[];newrev=[];bm=nm=0
  for px in sizes:
   for ph in phases:
    a=[raster(faces0[w],cp,px,ph,flag) for w in wts];b=[raster(faces1[w],cp,px,ph,flag) for w in wts]
    bm+=sum(v[1]==expected for v in a);nm+=sum(v[1]==expected for v in b)
    losses.extend([[px,ph,w] for w,x,y in zip(wts,a,b) if x[1]==expected and y[1]!=expected])
    for i,(wa,wb) in enumerate(zip(wts,wts[1:])):
     old=a[i+1][0]-a[i][0];new=b[i+1][0]-b[i][0]
     if old<0:oldrev.append([px,ph,wa,wb,old])
     if new<0:
      newrev.append([px,ph,wa,wb,new])
      if old>=0:fresh.append([px,ph,wa,wb,new])
  result[mode]={'baselineMatches':bm,'candidateMatches':nm,'lost':losses,'fresh':fresh,'oldReversals':oldrev,'newReversals':newrev}
 report[key]=result
(out/'heldout-raster.json').write_text(json.dumps({'sizes':sizes,'phases':phases,'modesByKey':report},indent=2)+'\n')
for k,d in report.items():
 print(k,{m:[v['baselineMatches'],v['candidateMatches'],len(v['lost']),len(v['fresh']),len(v['oldReversals']),len(v['newReversals'])] for m,v in d.items()})

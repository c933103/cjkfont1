from pathlib import Path
import json,numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import label
import uharfbuzz as hb
p=Path(__file__).parent
r=json.load(open(p/'root-map.json')); keys=sorted(r,key=lambda k:tuple(int(x,16) for x in k.split()))
base=Path('/tmp/cjkfont-caaph-v4-review1135/tree')
outputs=Path('/workspace/scratch/bbca2890f602/cjkfont-caaph-v4-outputs1135')
weights={'Sans':{100:'Thin',300:'Light',350:'DemiLight',400:'Regular',500:'Medium',700:'Bold',900:'Black'},'Serif':{200:'ExtraLight',300:'Light',400:'Regular',500:'Medium',600:'SemiBold',700:'Bold',900:'Black'}}
def render(font,c,px):
 im=Image.new('L',(px*2,px*2));d=ImageDraw.Draw(im);d.text((px,px),chr(c),font=font,fill=255,anchor='mm')
 return np.asarray(im)
def holes(a):
 # Report full white components surrounded by glyph ink, not outer whitespace.
 binary=a>=128;lbl,n=label(~binary);edge=set(np.concatenate((lbl[0,:],lbl[-1,:],lbl[:,0],lbl[:,-1])))
 return n-len(edge-{0})
result=[]
for fam,ws in weights.items():
 for axis,w in ws.items():
  path=base/fam/'OTC'/f'Noto{fam}CJK-{w}.ttc'
  src=hb.Font(hb.Face(hb.Blob.from_file_path(str(path)),2))
  preview=p/f'preview-{fam}-{axis}.ttf'
  f={px:ImageFont.truetype(str(preview),px) for px in (32,64,128)}
  reference={px:ImageFont.truetype(str(path),px,index=2) for px in (32,64,128)}
  ext=outputs/f'{fam}-{w}'/f'CJKFont1Han{fam}-{w}.ttc'
  extblob=hb.Blob.from_file_path(str(ext));n=hb.Face(extblob).count
  faces=[2,2+n//2];efonts={i:hb.Font(hb.Face(extblob,i)) for i in faces}
  ef={(i,px):ImageFont.truetype(str(ext),px,index=i) for i in faces for px in (32,64,128)}
  rows=[]
  for i,k in enumerate(keys):
   c=int(k.split()[0],16);regular=src.get_nominal_glyph(c)
   refs=reference if regular else {px:ef[next(i for i,fnt in efonts.items() if fnt.get_nominal_glyph(c)),px] for px in (32,64,128)}
   candidate=render(f[128],0xE000+i,128); nominal=render(refs[128],c,128)
   ratio=float(candidate.sum()/nominal.sum())
   rows.append({'key':k,'source':'Noto SC' if regular else 'existing KAGE extension SC','inkRatio':ratio,'holes32':holes(render(f[32],0xE000+i,32)),'holes64':holes(render(f[64],0xE000+i,64)),'nominalHoles32':holes(render(refs[32],c,32))})
  result.append({'family':fam,'weight':axis,'rows':rows})
  ratios=[x['inkRatio'] for x in rows if x['source']=='Noto SC']
  print(fam,axis,'Noto ratio p10/median/p90',np.quantile(ratios,[.1,.5,.9]).round(3),'above 1.4',sum(x>1.4 for x in ratios),'below .7',sum(x<.7 for x in ratios),flush=True)
(p/'style-metrics.json').write_text(json.dumps(result,indent=2)+'\n')
for fam in weights:
 reg=next(x['rows'] for x in result if x['family']==fam and x['weight']==400);blk=next(x['rows'] for x in result if x['family']==fam and x['weight']==900)
 collapse=[(x['key'],x['holes32'],y['holes32']) for x,y in zip(reg,blk) if x['holes32']>y['holes32']]
 print(fam,'32px enclosed counter loss',len(collapse),collapse,flush=True)

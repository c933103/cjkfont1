"""Private preview calibration against nominal Noto glyph mass, not identity."""
from pathlib import Path
from struct import unpack_from
import os,subprocess,json,hashlib
from fontTools.fontBuilder import FontBuilder
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph
from fontTools.pens.ttGlyphPen import TTGlyphPen
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import label
import numpy as np
import uharfbuzz as hb
p=Path(__file__).parent
tree=Path('/tmp/cjkfont-caaph-v4-review1135/tree')
old_metrics=json.load(open(p/'style-metrics.json'))
r=json.load(open(p/'root-map.json'))
keys=sorted(r,key=lambda k:tuple(int(v,16) for v in k.split()))
ids=[r[k]['id'] for k in keys]
data=(' '.join(ids)+'\n').encode()+(p/'strokes.tsv').read_bytes()
weights={'Sans':{100:'Thin',300:'Light',350:'DemiLight',400:'Regular',500:'Medium',700:'Bold',900:'Black'},'Serif':{200:'ExtraLight',300:'Light',400:'Regular',500:'Medium',600:'SemiBold',700:'Bold',900:'Black'}}
def render(font,c,px):
 im=Image.new('L',(px*2,px*2));d=ImageDraw.Draw(im);d.text((px,px),chr(c),font=font,fill=255,anchor='mm');return np.asarray(im)
def holes(a):
 lbl,n=label(a<128);edge=set(np.concatenate((lbl[0,:],lbl[-1,:],lbl[:,0],lbl[:,-1])));return n-len(edge-{0})
def build(family,w,scale,dense,fontfile):
 env=os.environ.copy();env['NODE_PATH']=str(tree/'work/glyphs/extended/node_modules');env['CAAPH_SCALE']=str(scale);env['CAAPH_DENSE']=str(dense)
 raw=subprocess.check_output(['node',str(p/'strokes-calibration.cjs'),family,str(w)],input=data,env=env)
 off=0;glyphs={'.notdef':TTGlyphPen(None).glyph()};metrics={'.notdef':(1000,0)};names=['.notdef'];cm={}
 for i,k in enumerate(keys):
  n=unpack_from('>I',raw,off)[0];off+=4;b=raw[off:off+n];off+=n
  contours,x,y,xx,yy=unpack_from('>hhhhh',b)
  assert contours>0 and 0<=x<xx<=1000 and -120<=y<yy<=880,(k,family,w,contours,x,y,xx,yy)
  name='v%03d'%i;names.append(name);glyphs[name]=Glyph(b);glyphs[name].expand(None);metrics[name]=(1000,x);cm[0xE000+i]=name
 assert off==len(raw)
 fb=FontBuilder(1000,isTTF=True);fb.setupGlyphOrder(names);fb.setupCharacterMap(cm);fb.setupGlyf(glyphs);fb.setupHorizontalMetrics(metrics);fb.setupHorizontalHeader(ascent=880,descent=-120)
 fb.setupNameTable({'familyName':f'CAAPH calibration {family}','styleName':str(w),'uniqueFontIdentifier':f'CAAPH-PREVIEW-{family}-{w}','fullName':f'CAAPH Calibration {family} {w}','psName':f'CAAPHCalibration-{family}-{w}'})
 fb.setupOS2(sTypoAscender=880,sTypoDescender=-120,usWinAscent=880,usWinDescent=120,usWeightClass=w);fb.setupPost();fb.setupMaxp();fb.save(fontfile)
def measure(fam,axis,w,fontfile,old):
 path=tree/fam/'OTC'/f'Noto{fam}CJK-{w}.ttc'
 b=hb.Blob.from_file_path(str(path));src=hb.Font(hb.Face(b,2))
 f128=ImageFont.truetype(str(fontfile),128);f32=ImageFont.truetype(str(fontfile),32);f64=ImageFont.truetype(str(fontfile),64);ref=ImageFont.truetype(str(path),128,index=2)
 vals=[];loss32=[];loss64=[];details=[]
 for i,k in enumerate(keys):
  c=int(k.split()[0],16)
  h32=holes(render(f32,0xE000+i,32));h64=holes(render(f64,0xE000+i,64))
  if h32<old[i]['holes32']:loss32.append(k)
  if h64<old[i]['holes64']:loss64.append(k)
  rr=None
  if src.get_nominal_glyph(c):
   rr=float(render(f128,0xE000+i,128).sum()/render(ref,c,128).sum());vals.append(rr)
  details.append({'key':k,'inkRatio':rr,'holes32':h32,'holes64':h64})
 return {'median':float(np.median(vals)),'p10':float(np.quantile(vals,.1)),'p90':float(np.quantile(vals,.9)),'counterLoss32':loss32,'counterLoss64':loss64,'detail':details}
results=[]
for fam,ws in weights.items():
 for axis,w in ws.items():
  prior=next(x['rows'] for x in old_metrics if x['family']==fam and x['weight']==axis)
  median=float(np.median([x['inkRatio'] for x in prior if x['source']=='Noto SC']))
  # A nominal-coverage proxy for style only; evaluate two density penalties to avoid filling counters.
  candidates=[(1,0),(round(min(1.50,1/median),3),0),(round(min(1.55,1/median+0.06),3),0.008),(round(min(1.65,1/median+0.13),3),0.015)]
  rows=[]
  for j,(scale,dense) in enumerate(candidates):
   fontfile=p/f'cal-{fam}-{axis}-{j}.ttf'
   build(fam,axis,scale,dense,fontfile)
   metrics=measure(fam,axis,w,fontfile,prior);rows.append({'scale':scale,'densityPenalty':dense,'font':fontfile.name,'sha256':hashlib.sha256(fontfile.read_bytes()).hexdigest(),**metrics})
   print(fam,axis,j,scale,dense,'median',round(metrics['median'],3),'loss32',len(metrics['counterLoss32']),'loss64',len(metrics['counterLoss64']),flush=True)
  results.append({'family':fam,'weight':axis,'candidates':rows})
(p/'calibration.json').write_text(json.dumps(results,indent=2)+'\n')

from pathlib import Path
import os,sys,json,hashlib,subprocess,struct
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph
import pathops,freetype,numpy as np
from scipy.ndimage import label,find_objects
from PIL import Image,ImageDraw
out=Path(__file__).parent
# Reuse source definitions only; never execute screen's main loop.
prefix=(out/'screen.py').read_text().split('results={};chosen={};oldrows={}')[0]
exec(compile(prefix,str(out/'screen.py'),'exec'))
out=Path(__file__).parent
def row(w):
 f=TTFont(p/f'combined-Sans-{w}.ttf'); name=f.getBestCmap()[cp]
 cut=json.load(open(prev/f'group-witness-{w}.json'))['strokes'][4]['contours'][1]
 _,_,g=geom(f,name,cut)
 return {'raster':raster(p/f'combined-Sans-{w}.ttf'),'area':g.area,'oldArea':g.area,'lift':0,'tick':0,'bar':0,'lost':[],'highMatches':18}
baseline={w:row(w) for w in wts}
pool={}
for w in wts:
 c=out/f'candidates-{w}.json';pool[w]=json.load(open(c)) if c.exists() else [baseline[w]]
 assert pool[w]
def node(v):
 return (len(v['lost']),0,0,0,18-v['highMatches'],0,abs(v['area']-v['oldArea']),v['lift']+v['tick']+v['bar'])
def edge(a,b,wa,wb):
 if b['area']<a['area']-.1:return None
 neg=0;fresh=0;loss=0
 for k in a['raster']:
  d=b['raster'][k]['ink']-a['raster'][k]['ink']
  if d<0:
   neg+=1;loss-=d
   if baseline[wb]['raster'][k]['ink']>=baseline[wa]['raster'][k]['ink']:fresh+=1
 return (0,fresh,neg,loss,0,max(0,a['lift']-b['lift']),0,0)
def add(a,b):return tuple(x+y for x,y in zip(a,b))
dp=[(node(v),[i]) for i,v in enumerate(pool[wts[0]])]
for wa,wb in zip(wts,wts[1:]):
 nxt=[]
 for j,b in enumerate(pool[wb]):
  opts=[]
  for i,a in enumerate(pool[wa]):
   if dp[i] is None:continue
   e=edge(a,b,wa,wb)
   if e is not None:opts.append((add(add(dp[i][0],e),node(b)),dp[i][1]+[j]))
  nxt.append(min(opts) if opts else None)
 dp=nxt
best=min(v for v in dp if v is not None)
selected={w:pool[w][i] for w,i in zip(wts,best[1])}
summary={'score':best[0],'poolCounts':{w:len(v) for w,v in pool.items()},'selection':{w:{k:v for k,v in r.items() if k!='raster'} for w,r in selected.items()},'modes':{}}
for w,v in selected.items():
 if not (v['lift'] or v['tick'] or v['bar']):continue
 f=TTFont(p/f'combined-Sans-{w}.ttf');name=f.getBestCmap()[cp];wi=wts.index(w)
 row0=next(x for x in cal if x['family']=='Sans' and x['weight']==w)
 option=next(x for x in choices['Sans']['rows'] if x['key']==key)['path'][wi];data=row0['candidates'][option]
 o={'scale':data['scale'],'densityPenalty':data['densityPenalty'],'clearance':0 if w<=400 else 5.4 if w==500 else 9,'shift':0,'oblique':0,'endpoint':[v['lift'],v['tick'],v['bar']]}
 env={**os.environ,'NODE_PATH':os.environ['CAAPH_KAGE_NODE_PATH'],'CAAPH_OVERRIDES':json.dumps({root['source']:o})}
 raw=subprocess.check_output(['node',str(out/'source-endpoint.cjs'),'Sans',str(w)],input=(root['id']+'\n').encode()+(p/'strokes.tsv').read_bytes(),env=env)[4:]
 assert hashlib.sha256(raw).hexdigest()==v['sourceHash']
 g=Glyph(raw);g.expand(None);f['glyf'][name]=g;f['hmtx'][name]=(1000,g.xMin);target=out/f'private-joint-{w}.ttf';f.save(target)
 assert raster(target)==v['raster']
 for n in f.getGlyphOrder():
  if n==name:continue
  old=TTFont(p/f'combined-Sans-{w}.ttf')
  assert f['hmtx'][n]==old['hmtx'][n]
  from fontTools.pens.recordingPen import RecordingPen
  a=RecordingPen();b=RecordingPen();f.getGlyphSet()[n].draw(a);old.getGlyphSet()[n].draw(b);assert a.value==b.value
for mode in ('default','unhinted','light'):
 keys=[k for k in baseline[100]['raster'] if mode in k]; rev=[];oldrev=[];lost=[]
 for w in wts:
  lost += [[w,k] for k in keys if baseline[w]['raster'][k]['top']==[3,3] and selected[w]['raster'][k]['top']!=[3,3]]
 for a,b in zip(wts,wts[1:]):
  for k in keys:
   x=selected[b]['raster'][k]['ink']-selected[a]['raster'][k]['ink'];old=baseline[b]['raster'][k]['ink']-baseline[a]['raster'][k]['ink']
   if x<0:rev.append([k,a,b,x])
   if old<0:oldrev.append([k,a,b,old])
 summary['modes'][mode]={'oldReversals':oldrev,'newReversals':rev,'lostTopology':lost,'newMatches':sum(selected[w]['raster'][k]['top']==[3,3] for w in wts for k in keys),'oldMatches':sum(baseline[w]['raster'][k]['top']==[3,3] for w in wts for k in keys)}
(out/'joint-results.json').write_text(json.dumps(summary,indent=2)+'\n')
sheet=Image.new('L',(700,280),255);d=ImageDraw.Draw(sheet)
for j,w in enumerate(wts):
 other=out/f'private-joint-{w}.ttf'
 orig=p/f'combined-Sans-{w}.ttf'
 for i,file in enumerate([orig,other if other.exists() else orig]):
   face=freetype.Face(str(file));face.set_pixel_sizes(0,88);face.load_char(cp,freetype.FT_LOAD_RENDER);b=face.glyph.bitmap;raw=np.array(b.buffer,dtype=np.uint8).reshape(b.rows,abs(b.pitch))[:,:b.width];im=Image.fromarray(255-raw);sheet.paste(im,(j*100+max(0,face.glyph.bitmap_left),i*130+94-face.glyph.bitmap_top));d.text((j*100+30,i*130+110),str(w),fill=90)
sheet.save(out/'private-joint-comparison.png')
print(summary['score'],summary['poolCounts'])
print({mode:(len(v['oldReversals']),len(v['newReversals']),len(v['lostTopology']),v['oldMatches'],v['newMatches']) for mode,v in summary['modes'].items()})

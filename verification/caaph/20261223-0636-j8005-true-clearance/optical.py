from pathlib import Path
import json, hashlib, os, itertools
import numpy as np, freetype
from scipy.ndimage import label,find_objects
from fontTools.ttLib import TTFont
P=Path('/tmp/cjkfont-caaph-phase2000');Q=Path('/tmp/cjkfont-0602-j8005/height/locked/aperture'); R=Path(__file__).parent
weights=(100,300,350,400,500,700,900);cp=0xe013; alias=0x555a
assert freetype.version()==(2,13,3)
files={};faces={};meta={}
for w in weights:
 for group,p in [('base',P/f'combined-Sans-{w}.ttf'),('corrected',Q/f'private-aperture-joint-{w}.ttf' if w>=400 else P/f'combined-Sans-{w}.ttf')]:
  files[w,group,'pua']=p
  f=TTFont(p);name=f.getBestCmap()[cp];assert all(not len(f['glyf'][n].program.getBytecode()) for n in [name]);assert alias not in f.getBestCmap()
  for t in f['cmap'].tables:
   if t.isUnicode():t.cmap[alias]=name
  out=R/f'test-only-{group}-{w}.ttf';f.save(out); g=TTFont(out);assert g.getBestCmap()[alias]==g.getBestCmap()[cp]==name;assert f['glyf'][name].compile(f['glyf'])==g['glyf'][name].compile(g['glyf'])
  files[w,group,'cjk']=out
for k,p in files.items():faces[k]=freetype.Face(str(p));meta[str(k)]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
mode={'native':freetype.FT_LOAD_DEFAULT,'unhinted':freetype.FT_LOAD_NO_HINTING,'auto':freetype.FT_LOAD_FORCE_AUTOHINT,'auto-light':freetype.FT_LOAD_FORCE_AUTOHINT|freetype.FT_LOAD_TARGET_LIGHT}
thresholds=(96,127,160)
def raster(face,char,size,phase,flag):
 face.set_pixel_sizes(0,size);face.set_transform(freetype.Matrix(65536,0,0,65536),freetype.Vector(*phase));face.load_char(char,flag|freetype.FT_LOAD_RENDER);b=face.glyph.bitmap
 a=np.array(b.buffer,dtype=np.uint8).reshape(b.rows,abs(b.pitch))[:,:b.width]
 t=[]
 for cut in thresholds:
  m=np.pad(a>cut,1);_,n=label(m); bg,_=label(~m);h=sum(bool(s[0].start and s[1].start and s[0].stop<m.shape[0] and s[1].stop<m.shape[1]) for s in find_objects(bg));t.append([n,h])
 return int(a.sum()),t
sizes=(8,9,10,11,12,13,14,15,16,17,18,20,22,24,28,32); phases=tuple(itertools.product((5,21,37,53),(7,23,39,55))); report={};details={}
for script in ('pua','cjk'):
 char=cp if script=='pua' else alias
 for mn,flag in mode.items():
  count=np.zeros((2,3),int);loss=np.zeros((2,3),int);revs=[0,0];newrev=0; changed=0;bySize={}
  for px in sizes:
   bs=np.zeros((2,3),int); ls=np.zeros(3,int);nr=0
   for phase in phases:
    vals=[[raster(faces[w,g,script],char,px,phase,flag) for w in weights] for g in ('base','corrected')]
    for j in range(3):
     a,b=[[v[1][j]==[2,2] for v in vs] for vs in vals];bs[:,j]+=sum(a),sum(b); ls[j]+=sum(x and not y for x,y in zip(a,b));loss[0,j]+=sum(x and not y for x,y in zip(a,b));loss[1,j]+=sum(y and not x for x,y in zip(a,b))
    for i in range(len(weights)-1):
     d=[vs[i+1][0]-vs[i][0] for vs in vals];revs[0]+=d[0]<0;revs[1]+=d[1]<0;newrev+=d[0]>=0>d[1];nr+=d[0]>=0>d[1]
    changed+=sum(a!=b for a,b in zip(*vals))
   count+=bs;bySize[str(px)]={'match':bs.tolist(),'loss':ls.tolist(),'newInkReversal':nr}
  result={'matches':count.tolist(),'lossGain':loss.tolist(),'weightReversals':revs,'newInkReversals':newrev,'differentGlyphRasters':changed,'possiblePerThreshold':len(sizes)*len(phases)*len(weights),'perSize':bySize};report[f'{script}/{mn}']=result;print(script,mn,{k:v for k,v in result.items() if k!='perSize'},flush=True)
(R/'optical.json').write_text(json.dumps({'freetype':freetype.version(),'thresholds':thresholds,'sizes':sizes,'phases':phases,'files':meta,'results':report},indent=2)+'\n')

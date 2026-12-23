from pathlib import Path
import hashlib,json,itertools
import numpy as np,freetype
from PIL import Image,ImageDraw
from scipy.ndimage import label,find_objects
R=Path(__file__).parent;P=Path('/tmp/cjkfont-caaph-phase2000');Q=Path('/tmp/cjkfont-0602-j8005/height/locked/aperture');ws=(100,300,350,400,500,700,900)
assert freetype.version()==(2,13,3)
faces={}
for w in ws:
 p=P/f'combined-Sans-{w}.ttf';a=Q/f'private-aperture-joint-{w}.ttf' if w>=400 else p;b=R/f'private-fit-{w}.ttf' if w>=400 else p
 faces[w]=[freetype.Face(str(x)) for x in (p,a,b)]
def raw(f,px,phase,flag):
 f.set_pixel_sizes(0,px);f.set_transform(freetype.Matrix(65536,0,0,65536),freetype.Vector(*phase));f.load_char(0xe013,flag|freetype.FT_LOAD_RENDER);b=f.glyph.bitmap
 return np.array(b.buffer,dtype=np.uint8).reshape(b.rows,abs(b.pitch))[:,:b.width]
def stat(a):
 vals=[]
 for cut in (96,127,160):
  m=np.pad(a>cut,1);_,n=label(m);bg,_=label(~m);h=sum(bool(s[0].start and s[1].start and s[0].stop<m.shape[0] and s[1].stop<m.shape[1]) for s in find_objects(bg));vals.append([n,h]==[2,2])
 return int(a.sum()),vals
modes={'default':freetype.FT_LOAD_DEFAULT,'unhinted':freetype.FT_LOAD_NO_HINTING,'light':freetype.FT_LOAD_TARGET_LIGHT}
sets={'prior':((8,9,10,11,12,13,14,15,16,17,18,20,22,24,28,32),tuple(itertools.product((5,21,37,53),(7,23,39,55)))),'sixth-independent':((9,11,13,15,18,21,25,27,31,36,48,64),tuple(itertools.product((3,19,35,51),(9,25,41,57))))}
report={}
for name,(sizes,phases) in sets.items():
 for mn,flag in modes.items():
  matches=np.zeros((3,3),int); losses=np.zeros((2,3),int);gains=np.zeros((2,3),int);revs=np.zeros(3,int);newrevs=np.zeros(2,int);bySize={}
  for px in sizes:
   m=np.zeros((3,3),int);l=np.zeros((2,3),int);n=np.zeros(2,int)
   for ph in phases:
    v=[[stat(raw(faces[w][i],px,ph,flag)) for w in ws] for i in range(3)]
    for j in range(3):
     a,b,c=[[z[1][j] for z in vs] for vs in v];m[:,j]+=sum(a),sum(b),sum(c)
     for i,old in enumerate((a,b)):
      l[i,j]+=sum(x and not y for x,y in zip(old,c));gains[i,j]+=sum(y and not x for x,y in zip(old,c))
    for pos in range(len(ws)-1):
     ds=[z[pos+1][0]-z[pos][0] for z in v];revs+=np.array(ds)<0
     for i in range(2):n[i]+=ds[i]>=0>ds[2]
   matches+=m;losses+=l;newrevs+=n;bySize[str(px)]={'matches':m.tolist(),'lossesVsBasePrior':l.tolist(),'newReversalsVsBasePrior':n.tolist()}
  q={'matches':matches.tolist(),'lossesVsBasePrior':losses.tolist(),'gainsVsBasePrior':gains.tolist(),'reversals':revs.tolist(),'newReversalsVsBasePrior':newrevs.tolist(),'possible':len(sizes)*len(phases)*len(ws),'bySize':bySize};print(name,mn,{k:v for k,v in q.items() if k!='bySize'},flush=True);report[name+'/'+mn]=q
(R/'verify-fit.json').write_text(json.dumps(report,indent=2)+'\n')
# Same anti-aliased glyphs in source, prior, corrected. Crop chart independently from official file.
scale=4; canvas=Image.new('RGB',(3*4*102,4*113),'white');d=ImageDraw.Draw(canvas)
for ri,px in enumerate((10,14,24,48)):
 for wi,w in enumerate((400,500,700,900)):
  for i,face in enumerate(faces[w]):
   a=raw(face,px,(0,0),freetype.FT_LOAD_DEFAULT);img=Image.fromarray(255-a).resize((a.shape[1]*2,a.shape[0]*2),Image.Resampling.NEAREST).convert('RGB')
   tx=(wi*3+i)*102;ty=ri*113;d.text((tx+2,ty+2),f'{w} {px}px '+('base','prior','fit')[i],fill='black');canvas.paste(img,(tx+(102-img.width)//2,ty+16))
canvas.save(R/'private-fit-contact.png')

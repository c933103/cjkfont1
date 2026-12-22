"""Private chart comparison only. Do not distribute chart images or fonts."""
import fitz,json,io
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
p=Path(__file__).parent
r=json.load(open(p/'root-map.json'))
keys=sorted(r,key=lambda k:tuple(int(v,16) for v in k.split()))
labels={}
for line in Path('/tmp/cjkfont-mj0830/IVD_Sequences.txt').read_text().splitlines():
 if '; CAAPH;' in line:
  s,_,name=[x.strip() for x in line.split(';')];labels[' '.join(s.split())]=name
doc=fitz.open('/tmp/cjkfont-mj0830/caaph.pdf')
sans=ImageFont.truetype(str(p/'preview-Sans-400.ttf'),105)
serif=ImageFont.truetype(str(p/'preview-Serif-400.ttf'),105)
small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',14)
cols,rows,w,h=3,8,360,143
def centered(im,at,box):
 x,y=at;W,H=box
 import PIL.ImageChops
 bb=PIL.ImageChops.difference(im,Image.new('RGB',im.size,'white')).getbbox()
 if bb: im=im.crop(bb)
 scale=min(W/im.width,H/im.height);im=im.resize((max(1,round(im.width*scale)),max(1,round(im.height*scale))),Image.Resampling.LANCZOS)
 sheet.paste(im,(x+(W-im.width)//2,y+(H-im.height)//2))
for page_start in range(0,len(keys),cols*rows):
 sheet=Image.new('RGB',(cols*w,rows*h),'white');d=ImageDraw.Draw(sheet)
 for n,key in enumerate(keys[page_start:page_start+cols*rows],page_start):
  c,v=key.split(); label=labels[key]; found=[]
  for page in doc:
   ws=page.get_text('words')
   for q in ws:
    if q[4]!=label:continue
    near=[k for k in ws if k[4]==v and abs(k[0]-q[0])<3 and abs(k[1]-(q[1]-12))<3]
    if near:found.append((page,near[0]))
  assert len(found)==1,(key,label,found)
  page,s=found[0];mid=(s[0]+s[2])/2;y=s[1]
  pm=page.get_pixmap(matrix=fitz.Matrix(4,4),clip=fitz.Rect(mid-20,y-30,mid+20,y-1),alpha=False)
  ci=Image.open(io.BytesIO(pm.tobytes('png'))).convert('RGB')
  k=n-page_start; X=k%cols*w;Y=k//cols*h
  d.rectangle((X,Y,X+w-1,Y+h-1),outline='#b5b5b5')
  d.text((X+5,Y+4),f'{n+1:03d} {key} {label}',font=small,fill='black')
  centered(ci,(X+3,Y+25),(104,96))
  for off,font,label2 in [(121,serif,'KAGE Serif'),(238,sans,'KAGE Sans')]:
   im=Image.new('RGB',(140,145),'white');dr=ImageDraw.Draw(im)
   dr.text((70,72),chr(0xE000+n),font=font,anchor='mm',fill='black')
   import PIL.ImageChops
   bb=PIL.ImageChops.difference(im,Image.new('RGB',im.size,'white')).getbbox()
   if bb: im=im.crop(bb)
   centered(im,(X+off,Y+25),(104,96));d.text((X+off,Y+123),label2,font=small,fill='#333')
  d.text((X+6,Y+123),'Official chart',font=small,fill='#333')
 sheet.save(p/f'internal-sheet-{page_start//(cols*rows)+1}.png')

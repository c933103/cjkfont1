from pathlib import Path
import numpy as np,json,freetype,itertools
p=Path(__file__).parent;last=Path('/tmp/cjkfont-caaph-phase1900')
rows=json.load(open(p/'phase-selected.json'))
weights=(100,300,350,400,500,700,900)
phases=((0,0),(16,48),(48,16))
sizes=(12,16,24,32,48,64,96,128)
faces=[[freetype.Face(str(root/f'combined-Sans-{w}.ttf'))for w in weights]for root in (last,p)]
mat=freetype.Matrix(65536,0,0,65536)
records=[]
for hintname,flag in [('unhinted',freetype.FT_LOAD_NO_HINTING),('native_default',freetype.FT_LOAD_DEFAULT)]:
 for px,ph in itertools.product(sizes,phases):
  for fs in faces:
   for f in fs:f.set_pixel_sizes(0,px);f.set_transform(mat,freetype.Vector(*ph))
  for i,r in enumerate(rows):
   ink=[]
   for fs in faces:
    a=[]
    for f in fs:
     f.load_char(0xe000+i,flag|freetype.FT_LOAD_RENDER);a.append(sum(f.glyph.bitmap.buffer))
    ink.append(a)
   count=[sum(b<a for a,b in zip(xs,xs[1:])) for xs in ink]
   records.append({'mode':hintname,'px':px,'phase':ph,'key':r['key'],'prior_ink':ink[0],'new_ink':ink[1],'prior_descents':count[0],'new_descents':count[1]})
 print(hintname,'rows',sum(r['mode']==hintname for r in records),'old/new descending pairs',*[sum(r[f'{k}_descents'] for r in records if r['mode']==hintname) for k in ('prior','new')], 'new worse',sum(r['mode']==hintname and r['new_descents']>r['prior_descents'] for r in records),flush=True)
(p/'weight-sweep.json').write_text(json.dumps(records,indent=2)+'\n')

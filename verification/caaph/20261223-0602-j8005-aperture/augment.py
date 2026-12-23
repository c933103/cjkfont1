"""Broader training over both now-observed holdout grids, no new holdout fitting."""
from pathlib import Path
source=Path(__file__).parent/'screen.py'
exec(compile(source.read_text().split('base={}')[0],str(source),'exec'))
def ras_extra(path):
 f=freetype.Face(str(path));m=freetype.Matrix(65536,0,0,65536);d={}
 for setid,sizes,phases in (('prior',(13,15,18,22,27,37,52,73,84,104,144),((8,24),(24,56),(56,8))),('second',(11,14,17,20,26,31,42,56,80,112,160),((4,36),(20,52),(44,12)))):
  for px in sizes:
   for i,ph in enumerate(phases):
    for mode,flag in [('default',freetype.FT_LOAD_DEFAULT),('unhinted',freetype.FT_LOAD_NO_HINTING),('light',freetype.FT_LOAD_TARGET_LIGHT)]:
     f.set_pixel_sizes(0,px);f.set_transform(m,freetype.Vector(*ph));f.load_char(cp,flag|freetype.FT_LOAD_RENDER);b=f.glyph.bitmap;raw=np.array(b.buffer,dtype=np.uint8).reshape(b.rows,abs(b.pitch))[:,:b.width];mask=np.pad(raw>127,1);_,n=label(mask);bg,_=label(~mask);h=sum(bool(s[0].start and s[1].start and s[0].stop<mask.shape[0] and s[1].stop<mask.shape[1]) for s in find_objects(bg));d[f'{setid}/{px}/{mode}/{i}']={'ink':int(raw.sum()),'top':[n,h]}
 return d
for w in (350,400,500,700,900):
 path=p/f'combined-Sans-{w}.ttf'; base=ras_extra(path)
 (out/f'extra-base-{w}.json').write_text(json.dumps(base,separators=(',',':'))+'\n')
 if w==350:continue
 records=json.load(open(out/f'candidates-{w}.json'));f=TTFont(path);n=f.getBestCmap()[cp]
 for c in records:
  raw,st=gen(w,c['cap']);assert hashlib.sha256(raw).hexdigest()==c['sourceHash']
  g=Glyph(raw);g.expand(None);f['glyf'][n]=g;f['hmtx'][n]=(1000,g.xMin);fn=out/'augment-scratch.ttf';f.save(fn)
  c['raster'].update(ras_extra(fn))
 (out/f'augmented-{w}.json').write_text(json.dumps(records,separators=(',',':'))+'\n')
 print(w,len(records),flush=True)

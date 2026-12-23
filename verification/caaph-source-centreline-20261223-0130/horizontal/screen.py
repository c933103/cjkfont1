from pathlib import Path
import os,sys,json,hashlib,subprocess,struct,math
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph
import pathops, freetype, numpy as np
from scipy.ndimage import label,find_objects
from PIL import Image, ImageDraw
p=Path(os.environ['CAAPH_INPUT_DIR']);out=Path(__file__).parent
prev=Path(os.environ['CAAPH_PREVIOUS_DIR']); wts=(100,300,350,400,500,700,900); key='7686 E0102'; cp=0xe048
assert freetype.version()==(2,13,3)
root=json.load(open(p/'root-map.json'))[key]; cal=json.load(open(p/'calibration.json')); choices=json.load(open(p/'constrained-style.json')); prevgeom=json.load(open(prev/'component-gap.json'))
def top(m):
 fg,n=label(m); bg,k=label(~m);holes=0
 for sl in find_objects(bg):
  if sl[0].start and sl[1].start and sl[0].stop<m.shape[0] and sl[1].stop<m.shape[1]:holes+=1
 return [n,holes]
def tally(p):
 return [sum(not c.clockwise for c in p.contours),sum(c.clockwise for c in p.contours)]
def geom(f,name,cut):
 pp=pathops.Path();f.getGlyphSet()[name].draw(pp.getPen());a,b=pathops.Path(),pathops.Path()
 for c in list(pp.contours)[:cut]:a.addPath(c)
 for c in list(pp.contours)[cut:]:b.addPath(c)
 a,b=pathops.simplify(a),pathops.simplify(b)
 return a,b,pathops.op(a,b,pathops.PathOp.UNION)
def raster(file,sizes=(12,16,24,32,48,64,96,128)):
 f=freetype.Face(str(file));m=freetype.Matrix(65536,0,0,65536);rec={}
 for px in sizes:
  for i,ph in enumerate(((0,0),(16,48),(48,16))):
   for mode,flag in [('default',freetype.FT_LOAD_DEFAULT),('unhinted',freetype.FT_LOAD_NO_HINTING),('light',freetype.FT_LOAD_TARGET_LIGHT)]:
    f.set_pixel_sizes(0,px);f.set_transform(m,freetype.Vector(*ph));f.load_char(cp,flag|freetype.FT_LOAD_RENDER);b=f.glyph.bitmap;raw=np.array(b.buffer,dtype=np.uint8).reshape(b.rows,abs(b.pitch))[:,:b.width]
    rec[f'{px}/{mode}/{i}']={'ink':int(raw.sum()),'top':top(np.pad(raw>127,1))}
 return rec
results={};chosen={};oldrows={}
for wi,w in enumerate(wts):
 orig=p/f'combined-Sans-{w}.ttf';f=TTFont(orig); name=f.getBestCmap()[cp]; oldrows[w]=raster(orig); row=next(x for x in cal if x['family']=='Sans' and x['weight']==w); option=next(x for x in choices['Sans']['rows'] if x['key']==key)['path'][wi];data=row['candidates'][option];opts={'scale':data['scale'],'densityPenalty':data['densityPenalty'],'clearance':0 if w<=400 else 5.4 if w==500 else 9,'shift':0,'oblique':0}
 wit=json.loads((prev/f'group-witness-{w}.json').read_text());cut=wit['strokes'][4]['contours'][1]; a,b,base=geom(f,name,cut)
 basehash=wit['exactOutlineHash']
 def gen(up,down,left=0,inset=0):
  o={**opts}
  if up or down or left or inset:o['sourceBoundary']=[up,down,left,inset]
  env=os.environ.copy();env['NODE_PATH']=os.environ['CAAPH_KAGE_NODE_PATH'];env['CAAPH_OVERRIDES']=json.dumps({root['source']:o})
  raw=subprocess.check_output(['node',str(out/'source-boundary.cjs'),'Sans',str(w)],input=(root['id']+'\n').encode()+(p/'strokes.tsv').read_bytes(),env=env);n=struct.unpack_from('>I',raw)[0];assert n==len(raw)-4;return raw[4:]
 assert hashlib.sha256(gen(0,0)).hexdigest()==basehash
 need=prevgeom['components'][str(w)]['shiftFontUnits']
 if not need:chosen[w]=orig;results[w]={'candidates':0,'selected':'unchanged'};continue
 # screen source stroke shared alignment, preserve top/bottom positions.
 # shift magnitude based on measured minimum clearance, not raster fit alone.
 best=None;records=[]; tried=0
 for left,inset,up,down in [(left,inset,up,down) for left in (4,8,12,16) for inset in (0,4,8) for up,down in ((0,0),(4,0),(4,4),(8,4),(8,8))]:
   if left>12 and w<700:continue
   tried+=1
   raw=gen(up,down,left,inset);g=Glyph(raw);g.expand(None);f['glyf'][name]=g
   aa,bb,union=geom(f,name,cut)
   if tally(union)!=[3,3] or pathops.op(aa.transform(1,0,0,1,0,-10),bb,pathops.PathOp.INTERSECTION).area>.001:continue
   if abs(aa.bounds[3]-a.bounds[3])>2 or abs(bb.bounds[1]-b.bounds[1])>2:continue
   if union.bounds[3]>880 or union.bounds[1]<-120 or union.bounds[0]<0 or union.bounds[2]>1000:continue
   temp=out/'scratch.ttf';f.save(temp);rr=raster(temp,(12,16,24,96,128))
   lost=[k for k,v in rr.items() if oldrows[w][k]['top']==[3,3] and v['top']!=[3,3]]
   high=sum(rr[k]['top']==[3,3] for k in rr if k.startswith(('96/','128/')))
   rec={'up':up,'down':down,'left':left,'inset':inset,'lost':lost,'highMatches':high,'area':union.area,'oldArea':base.area,'topBounds':[a.bounds[3],aa.bounds[3]],'bottomBounds':[b.bounds[1],bb.bounds[1]],'sourceHash':hashlib.sha256(raw).hexdigest()}
   score=(len(lost),18-high,abs(union.area-base.area),max(up,down,left,inset),up+down+left+inset)
   records.append(rec)
   if best is None or score<best[0]:
    best=(score,rec);target=out/f'private-source-{w}.ttf';target.write_bytes(temp.read_bytes());chosen[w]=target
 results[w]={'tried':tried,'candidates':len(records),'selected':best[1] if best else None}
 print(w,results[w],flush=True)
(out/'results.json').write_text(json.dumps(results,indent=2)+'\n')
if len(chosen)==len(wts):
 allrows={w:raster(chosen[w]) for w in wts}; summary={}
 for mode in ('default','unhinted','light'):
  keys=[k for k in allrows[100] if mode in k]; rev=[]; oldrev=[]
  for k in keys:
   for a,b in zip(wts,wts[1:]):
    delta=allrows[b][k]['ink']-allrows[a][k]['ink'];old=oldrows[b][k]['ink']-oldrows[a][k]['ink']
    if delta<0:rev.append([k,a,b,delta])
    if old<0:oldrev.append([k,a,b,old])
  lost=[[w,k] for w in wts for k in keys if oldrows[w][k]['top']==[3,3] and allrows[w][k]['top']!=[3,3]]
  summary[mode]={'oldReversals':oldrev,'newReversals':rev,'lostTopology':lost,'newMatches':sum(allrows[w][k]['top']==[3,3] for w in wts for k in keys),'oldMatches':sum(oldrows[w][k]['top']==[3,3] for w in wts for k in keys)}
 (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
 print({k:(len(v['oldReversals']),len(v['newReversals']),len(v['lostTopology']),v['oldMatches'],v['newMatches']) for k,v in summary.items()},flush=True)
 sheet=Image.new('L',(700,280),255);d=ImageDraw.Draw(sheet)
 for j,w in enumerate(wts):
  for i,file in enumerate([p/f'combined-Sans-{w}.ttf',chosen[w]]):
   face=freetype.Face(str(file));face.set_pixel_sizes(0,88);face.load_char(cp,freetype.FT_LOAD_RENDER);b=face.glyph.bitmap;raw=np.array(b.buffer,dtype=np.uint8).reshape(b.rows,abs(b.pitch))[:,:b.width];im=Image.fromarray(255-raw);sheet.paste(im,(j*100+max(0,face.glyph.bitmap_left),i*130+94-face.glyph.bitmap_top));d.text((j*100+30,i*130+110),str(w),fill=90)
 sheet.save(out/'private-source-comparison.png')

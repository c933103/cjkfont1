"""Proof-only local-boundary screen. Geometry-derived candidate set; raster acceptance not a production optimization."""
from pathlib import Path
from fontTools.ttLib import TTFont
import pathops, freetype, json, sys, hashlib, math
import numpy as np
from scipy.ndimage import label,find_objects
from PIL import Image
p=Path(sys.argv[1]);previous=Path(sys.argv[2]);out=Path(sys.argv[3]);cp=0xe000+72
wts=(100,300,350,400,500,700,900);assert freetype.version()==(2,13,3)
def top(m):
 fg,n=label(m);bg,k=label(~m);holes=0
 for i,sl in enumerate(find_objects(bg),1):
  if sl[0].start and sl[1].start and sl[0].stop<m.shape[0] and sl[1].stop<m.shape[1]:holes+=1
 return [n,holes]
def path(f,name,cut):
 pp=pathops.Path();f.getGlyphSet()[name].draw(pp.getPen());a,b=pathops.Path(),pathops.Path()
 for c in list(pp.contours)[:cut]:a.addPath(c)
 for c in list(pp.contours)[cut:]:b.addPath(c)
 return pathops.simplify(a),pathops.simplify(b)
def tally(pp):
 cs=list(pp.contours);return [sum(not x.clockwise for x in cs),sum(x.clockwise for x in cs)]
def union(a,b):return pathops.op(a,b,pathops.PathOp.UNION)
def intersection(a,b):return pathops.op(a,b,pathops.PathOp.INTERSECTION).area
def shift(pp,y):return pp.transform(1,0,0,1,0,y)
def raster(file,sizes=(12,16,24,96,128)):
 f=freetype.Face(str(file));m=freetype.Matrix(65536,0,0,65536);rec={}
 for px in sizes:
  for i,ph in enumerate(((0,0),(16,48),(48,16))):
   for mode,flag in [('default',freetype.FT_LOAD_DEFAULT),('unhinted',freetype.FT_LOAD_NO_HINTING),('light',freetype.FT_LOAD_TARGET_LIGHT)]:
    f.set_pixel_sizes(0,px);f.set_transform(m,freetype.Vector(*ph));f.load_char(cp,flag|freetype.FT_LOAD_RENDER);b=f.glyph.bitmap;raw=np.array(b.buffer,dtype=np.uint8).reshape(b.rows,abs(b.pitch))[:,:b.width]
    rec[f'{px}/{mode}/{i}']={'ink':int(raw.sum()),'top':top(np.pad(raw>127,1))}
 return rec
truth=[3,3];report={};chosen={}
for w in wts:
 orig=p/f'combined-Sans-{w}.ttf';f=TTFont(orig);name=f.getBestCmap()[cp];g=f['glyf'][name];coords,ends,flags=g.getCoordinates(f['glyf']);old=list(coords)
 wit=json.loads((previous/f'group-witness-{w}.json').read_text());cut=wit['strokes'][4]['contours'][1];upperLast=ends[cut-1];a,b=path(f,name,cut);stroke1start=ends[wit['strokes'][1]['contours'][0]-1]+1;stroke2end=ends[wit['strokes'][2]['contours'][1]-1];lower5start=ends[wit['strokes'][5]['contours'][0]-1]+1;lower5end=ends[wit['strokes'][5]['contours'][1]-1];bounds=[list(a.bounds),list(b.bounds)];oldr=raster(orig);oldtop=tally(union(a,b));oldarea=union(a,b).area
 need=json.loads((previous/'component-gap.json').read_text())['components'][str(w)]['shiftFontUnits']; candidates=[]
 if not need:
  chosen[w]=orig;report[w]={'oldTopology':oldtop,'oldRaster':oldr,'chosen':'unchanged','candidates':[]};continue
 # Local monotone vertical deformation only; keep top and bottom endpoints, x, advance,
 # unaffected contours outside a finite band. Independent geometry constraints.
 for band in (120,180,240,300,360,420):
  for upper_share in (.75,1):
   for amount in (need,math.ceil(need*1.25),math.ceil(need*1.5),math.ceil(need*2),math.ceil(need*2.5)):
    up=round(amount*upper_share);down=amount-up
    if max(up,down)>=band*.70:continue
    coords,_,_=g.getCoordinates(f['glyf'])
    for j,(x,y) in enumerate(old):
     if stroke1start<=j<=stroke2end:
      delta=up*max(0.0,1-(y-a.bounds[1])/band)
     elif lower5start<=j<=lower5end:
      delta=-down
     else:delta=0
     coords[j]=(x,y+round(delta))
    g.recalcBounds(f['glyf']);aa,bb=path(f,name,cut)
    if tally(union(aa,bb))!=truth or intersection(shift(aa,-10),bb)>.001 or tally(union(shift(aa,-10),bb))!=truth:continue
    pp=out/'scratch.ttf';f.save(pp);rr=raster(pp)
    lost=[k for k in oldr if oldr[k]['top']==truth and rr[k]['top']!=truth]
    gains=[k for k in oldr if oldr[k]['top']!=truth and rr[k]['top']==truth]
    high=sum(rr[k]['top']==truth for k in rr if k.startswith(('96/','128/')))
    dev=sum(abs(y-yy) for (_,y),(_,yy) in zip(old,coords));maxdev=max(abs(y-yy) for (_,y),(_,yy) in zip(old,coords))
    record={'band':band,'amount':amount,'upper':up,'lower':down,'lost':lost,'gains':gains,'highMatches':high,'totalPointMove':dev,'maxPointMove':maxdev,'oldArea':oldarea,'area':union(aa,bb).area,'bounds':list(union(aa,bb).bounds),'raster':rr}
    candidates.append(record)
    score=(len(lost),18-high,abs(record['area']-oldarea),-len(gains),dev,maxdev)
    best=min((tuple(c['score']) for c in candidates if 'score' in c),default=None)
    record['score']=score
    if best is None or score<best:
     target=out/f'private-local-{w}.ttf';target.write_bytes(pp.read_bytes());chosen[w]=target
  # reset coordinates before unrelated loop; all points set from old for each candidate
 coords,_,_=g.getCoordinates(f['glyf'])
 for i,xy in enumerate(old):coords[i]=xy
 g.recalcBounds(f['glyf'])
 best=min(candidates,key=lambda r:tuple(r['score'])) if candidates else None
 report[w]={'oldTopology':oldtop,'oldRaster':oldr,'chosen':({k:v for k,v in best.items() if k!='raster'} if best else None),'candidates':candidates}
 print(w,'candidates',len(candidates),'chosen',report[w]['chosen'],flush=True)
(out/'local-screen.json').write_text(json.dumps(report,indent=2)+'\n')
if len(chosen)==len(wts):
 allrows={w:raster(chosen[w],(12,16,24,32,48,64,96,128)) for w in wts};oldrows={w:raster(p/f'combined-Sans-{w}.ttf',(12,16,24,32,48,64,96,128)) for w in wts}
 result={}
 for mode in ('default','unhinted','light'):
  rows=[k for k in allrows[100] if mode in k];rev=[]
  for k in rows:
   for a,b in zip(wts,wts[1:]):
    d=allrows[b][k]['ink']-allrows[a][k]['ink']
    if d<0:rev.append([k,a,b,d])
  oldlost=[[w,k,oldrows[w][k]['top'],allrows[w][k]['top']] for w in wts for k in rows if oldrows[w][k]['top']==truth and allrows[w][k]['top']!=truth]
  result[mode]={'reversals':rev,'worstLoss':min([q[3] for q in rev],default=0),'lostTopology':oldlost,'oldMatches':sum(oldrows[w][k]['top']==truth for w in wts for k in rows),'newMatches':sum(allrows[w][k]['top']==truth for w in wts for k in rows)}
 (out/'full-screen.json').write_text(json.dumps(result,indent=2)+'\n');print('summary',json.dumps(result))

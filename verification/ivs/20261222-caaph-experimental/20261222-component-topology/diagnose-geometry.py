from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.ttLib.removeOverlaps import removeOverlaps
from fontTools.pens.areaPen import AreaPen
import pathops, freetype, numpy as np, json, hashlib, sys
from PIL import Image, ImageDraw
p=Path(sys.argv[1]); out=Path(sys.argv[2]); out.mkdir(parents=True,exist_ok=True)
rows=json.loads((p/'phase-selected.json').read_text()); targets={'7686 E0102','8A18 E0104','753B E0106'}; idx={r['key']:i for i,r in enumerate(rows) if r['key'] in targets}; assert len(idx)==3
weights=(700,900); phases=((0,0),(16,48),(48,16)); scales=(1,8,16); sizes=(12,16,32)
assert freetype.version()==(2,13,3)
paths={w:p/f'combined-Sans-{w}.ttf' for w in weights}; originals={w:TTFont(f) for w,f in paths.items()}; paths2={w:out/f'private-resolved-{w}.ttf' for w in weights}
for w in weights:
 f=TTFont(paths[w]); names=[f.getBestCmap()[0xe000+i] for i in idx.values()]; removeOverlaps(f,names);f.save(paths2[w])
resolved={w:TTFont(f) for w,f in paths2.items()}

def geom(f,name):
 gs=f.getGlyphSet(); p=pathops.Path(); gs[name].draw(p.getPen()); assert p.fillType==pathops.FillType.WINDING
 s=pathops.simplify(p); ap=AreaPen(gs);gs[name].draw(ap)
 def contours(q):return [{'area':c.area,'clockwise':c.clockwise,'bounds':list(c.bounds)} for c in q.contours]
 return p,s,{'signedContourArea':abs(ap.value),'nonzeroArea':s.area,'rawContours':len(list(p.contours)),'resolvedContours':contours(s),'metrics':list(f['hmtx'][name]),'bounds':list(s.bounds)}
def xor(a,b):return pathops.op(a,b,pathops.PathOp.XOR).area
geo={};fills={}
for key,i in idx.items():
 geo[key]={};fills[key]={}
 for w in weights:
  name=originals[w].getBestCmap()[0xe000+i];name2=resolved[w].getBestCmap()[0xe000+i]
  a,b,d=geom(originals[w],name);c,e,d2=geom(resolved[w],name2); assert d['metrics'][0]==d2['metrics'][0]
  geo[key][w]={'original':d,'roundedOverlapResolved':d2,'resolutionSymmetricDiffArea':xor(b,e)};fills[key][w]=b
 geo[key]['weightDelta']={'nonzeroAreaDelta':fills[key][900].area-fills[key][700].area,'symmetricDifferenceArea':xor(fills[key][700],fills[key][900]),'addedArea':pathops.op(fills[key][900],fills[key][700],pathops.PathOp.DIFFERENCE).area,'removedArea':pathops.op(fills[key][700],fills[key][900],pathops.PathOp.DIFFERENCE).area}

# The fixed origin is x=2 em, baseline y=2 em; all output covers the same
# 4 em square. Scale the same 26.6 offset at high ppem. Average exact integer
# pixel sums back into the ordinary pixel grid, without rounding them early.
faces={('original',w):freetype.Face(str(paths[w])) for w in weights};faces.update({('resolved',w):freetype.Face(str(paths2[w])) for w in weights})
identity=freetype.Matrix(65536,0,0,65536)
def raster(face,cp,px,ph,scale,flag):
 pp=px*scale; face.set_pixel_sizes(0,pp);face.set_transform(identity,freetype.Vector(ph[0]*scale,ph[1]*scale));face.load_char(cp,flag|freetype.FT_LOAD_RENDER)
 g=face.glyph;b=g.bitmap; raw=np.asarray(b.buffer,dtype=np.uint8).reshape(b.rows,abs(b.pitch))[:,:b.width]; assert b.pitch>=0
 c=np.zeros((4*pp,4*pp),dtype=np.uint8);x=2*pp+g.bitmap_left;y=2*pp-g.bitmap_top;assert x>=0 and y>=0 and x+b.width<=4*pp and y+b.rows<=4*pp
 c[y:y+b.rows,x:x+b.width]=raw
 z=c.reshape(4*px,scale,4*px,scale).sum(axis=(1,3),dtype=np.int64);return z,{'rawInk':int(c.sum()),'averagedInk':float(z.sum()/scale**2),'bitmapSHA256':hashlib.sha256(c.tobytes()).hexdigest(),'x':x,'y':y,'width':b.width,'height':b.rows,'advance26_6':g.advance.x}
raw_rows=[];prior=json.loads((p/'weight-sweep.json').read_text()); old={(r['key'],r['px'],tuple(r['phase']),r['mode']):r['new_ink'] for r in prior}
for key,i in idx.items():
 for px in sizes:
  for ph in phases:
   for mode,flag in [('unhinted',freetype.FT_LOAD_NO_HINTING),('default',freetype.FT_LOAD_DEFAULT),('light',freetype.FT_LOAD_TARGET_LIGHT)]:
    for scale in scales if mode=='unhinted' else (1,):
     modevals={}; arrays={}
     for variant in ('original','resolved') if mode=='unhinted' else ('original',):
      stores={w:raster(faces[variant,w],0xe000+i,px,ph,scale,flag) for w in weights};vals={w:r for w,(z,r) in stores.items()};arrays[variant]={w:z for w,(z,r) in stores.items()}
      modevals[variant]={'samples':vals,'deltaInk':vals[900]['averagedInk']-vals[700]['averagedInk'],'deltaFraction':(vals[900]['averagedInk']/vals[700]['averagedInk']-1)}
      if variant=='original' and scale==1 and mode in ('unhinted','default'):
       wanted=old[key,px,ph, 'unhinted' if mode=='unhinted' else 'native_default']; assert [vals[w]['rawInk'] for w in weights]==wanted[-2:],(key,px,ph,mode,wanted,vals)
     row={'key':key,'px':px,'phase':ph,'mode':mode,'scale':scale,**modevals}
     if 'resolved' in arrays:row['originalResolvedL1']={w:float(np.abs(arrays['original'][w]-arrays['resolved'][w]).sum()/scale**2) for w in weights}
     raw_rows.append(row)
result={'sourceSHA256':{w:hashlib.sha256(paths[w].read_bytes()).hexdigest() for w in weights},'freetype':freetype.version(),'pathops':pathops.__version__,'geometry':geo,'raster':raw_rows,'privateFontsAreDiagnosticOnly':True}
(out/'geometry.json').write_text(json.dumps(result,indent=2)+'\n')
for key in idx:
 print(key,geo[key]['weightDelta']);print('raw counters',[(w,len(geo[key][w]['original']['resolvedContours']),[c['area'] for c in geo[key][w]['original']['resolvedContours'] if c['clockwise']],geo[key][w]['resolutionSymmetricDiffArea']) for w in weights]);
 for r in raw_rows:
  if r['key']==key and (r['px'] in (12,16) and r['mode']=='unhinted' or r['mode']=='light' and r['px'] in (12,32)):
   print(r['px'],r['phase'],r['mode'],r['scale'],r['original']['deltaInk'],r.get('resolved',{}).get('deltaInk'),r.get('originalResolvedL1'))

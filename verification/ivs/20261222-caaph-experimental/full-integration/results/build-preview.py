"""Private drawing-address preview, not an IVS or production font."""
from pathlib import Path
from struct import unpack_from
import subprocess,json,hashlib
from fontTools.fontBuilder import FontBuilder
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph
from fontTools.pens.ttGlyphPen import TTGlyphPen
import uharfbuzz as hb
p=Path(__file__).parent
engine=Path('/tmp/cjkfont-caaph-v4-review1135/tree/work/glyphs/extended/strokes.cjs')
r=json.load(open(p/'root-map.json'))
keys=sorted(r,key=lambda k:tuple(int(v,16) for v in k.split()))
ids=[r[k]['id'] for k in keys]
data=(' '.join(ids)+'\n').encode()+(p/'strokes.tsv').read_bytes()
families={'Sans':[100,300,350,400,500,700,900],'Serif':[200,300,400,500,600,700,900]}
report=[]
for family,weights in families.items():
 for w in weights:
  raw=subprocess.check_output(['node',str(engine),family,str(w)],input=data)
  off=0; glyphs={'.notdef':TTGlyphPen(None).glyph()}; metrics={'.notdef':(1000,0)}; names=['.notdef']; cm={}; outlines={}
  for i,k in enumerate(keys):
   n=unpack_from('>I',raw,off)[0];off+=4; b=raw[off:off+n];off+=n
   contours,x,y,xx,yy=unpack_from('>hhhhh',b)
   assert contours>0 and 0<=x<xx<=1000 and -120<=y<yy<=880,(k,family,w,contours,x,y,xx,yy)
   name='v%03d'%i;names.append(name);glyphs[name]=Glyph(b);glyphs[name].expand(None);metrics[name]=(1000,x);cm[0xE000+i]=name
   outlines[k]={'pua':hex(0xE000+i),'id':ids[i],'bounds':[x,y,xx,yy],'contours':contours,'hash':hashlib.sha256(b).hexdigest()}
  assert off==len(raw)
  fb=FontBuilder(1000,isTTF=True);fb.setupGlyphOrder(names);fb.setupCharacterMap(cm);fb.setupGlyf(glyphs);fb.setupHorizontalMetrics(metrics);fb.setupHorizontalHeader(ascent=880,descent=-120)
  fb.setupNameTable({'familyName':f'CAAPH private preview {family}','styleName':str(w),'uniqueFontIdentifier':f'CAAPH-PREVIEW-{family}-{w}','fullName':f'CAAPH Private Preview {family} {w}','psName':f'CAAPHPreview-{family}-{w}'})
  fb.setupOS2(sTypoAscender=880,sTypoDescender=-120,usWinAscent=880,usWinDescent=120,usWeightClass=w);fb.setupPost();fb.setupMaxp();fontfile=p/f'preview-{family}-{w}.ttf';fb.save(fontfile)
  with TTFont(fontfile) as f: assert f.getBestCmap()==cm
  font=hb.Font(hb.Face(hb.Blob.from_file_path(str(fontfile))))
  for i,k in enumerate(keys):
   buf=hb.Buffer();buf.add_codepoints([0xE000+i]);buf.guess_segment_properties();hb.shape(font,buf)
   assert len(buf.glyph_infos)==1 and buf.glyph_infos[0].codepoint==i+1,(k,family,w)
  report.append({'family':family,'weight':w,'glyphs':len(keys),'sha256':hashlib.sha256(fontfile.read_bytes()).hexdigest(),'outlines':outlines})
  print(family,w,len(keys),report[-1]['sha256'],flush=True)
(p/'preview-verification.json').write_text(json.dumps(report,indent=2)+'\n')

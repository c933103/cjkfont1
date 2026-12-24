import struct,json,pathlib,hashlib
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable
from fontTools.ttLib.tables.DefaultTable import DefaultTable
D=pathlib.Path('.'); grids=json.loads((D/'patterns-12.json').read_text())
names=['.notdef','M','J','sentinel']
def patterns(s):
 # 8/10 transport patterns deliberately use synthetic nearest-neighbor sampling; not authored glyphs.
 base=[grids['M8005'],grids['J8005-separated-bars']]
 pair=[[''.join(g[min(11,int((y+.5)*12/s))][min(11,int((x+.5)*12/s))] for x in range(s)) for y in range(s)] for g in base]
 return [['.'*s]*s,*pair,['.'*r+'#'+'.'*(s-r-1) for r in range(s)]]
P={s:dict(zip(names,patterns(s))) for s in [8,10,12]};(D/'patterns.json').write_text(json.dumps(P,indent=2))
def rect(x0,y0,x1,y1):
 p=TTGlyphPen(None);p.moveTo((x0,y0));p.lineTo((x0,y1));p.lineTo((x1,y1));p.lineTo((x1,y0));p.closePath();return p.glyph()
fb=FontBuilder(1200,isTTF=True);fb.setupGlyphOrder(names);fb.setupCharacterMap({0x555A:'M',0xe012:'M',0xe013:'J',0xe014:'sentinel'});fb.setupGlyf({n:rect(0,0,500,500) if n!='.notdef' else TTGlyphPen(None).glyph() for n in names});fb.setupHorizontalMetrics({n:(1200,0) for n in names});fb.setupHorizontalHeader(ascent=1000,descent=-200);fb.setupOS2(sTypoAscender=1000,sTypoDescender=-200,usWinAscent=1000,usWinDescent=200);fb.setupNameTable({'familyName':'Multi Strike Diagnostic','styleName':'Regular'});fb.setupPost();fb.setupMaxp()
cmap=CmapSubtable.newSubtable(14);cmap.platformID=0;cmap.platEncID=5;cmap.language=0;cmap.cmap={};cmap.uvsDict={0xE0106:[(0x555A,'M')],0xE0107:[(0x555A,'J')]};fb.font['cmap'].tables.append(cmap);fb.save('outline.ttf')
def make(depth):
 f=TTFont('outline.ttf');v=0x00030000;payload=b'';sizes=b'';tables=b''
 for s in [8,10,12]:
  ascent=round(s*5/6);offsets=[0];strike=b'';rb=(s+7)//8
  for n in names:
   img=b''
   for row in P[s][n]:
    if depth==1: img+=int(''.join('1' if v=='#' else '0' for v in row)+'0'*(rb*8-s),2).to_bytes(rb,'big')
    else: img+=bytes([255 if v=='#' else 0 for v in row])
   strike+=struct.pack('>BBbbB',s,s,0,ascent,s)+img;offsets.append(len(strike))
  metric=struct.pack('>bbBbbbbbbbbb',ascent,ascent-s,s,0,0,0,0,0,0,0,0,0)
  it=struct.pack('>HHI',0,3,8)+struct.pack('>HHI',1,1,4+len(payload))+struct.pack('>5I',*offsets)
  sizes+=struct.pack('>4I',8+48*3+len(tables),len(it),1,0)+metric+metric+struct.pack('>2H4B',0,3,s,s,depth,1)
  tables+=it;payload+=strike
 for tag,data in [('CBLC',struct.pack('>2I',v,3)+sizes+tables),('CBDT',struct.pack('>I',v)+payload)]:
  t=DefaultTable(tag);t.data=data;f[tag]=t
 name=f'multi{depth}';f.save(name+'.ttf');f=TTFont(name+'.ttf');assert [i.bitmapSizeTable.ppemX for i in f['CBLC'].strikes]==[8,10,12]
 for i in range(3):
  for n in names: f['CBDT'].strikeData[i][n].ensureDecompiled()
 f.flavor='woff2';f.save(name+'.woff2');g=TTFont(name+'.woff2');assert g.getTableData('CBDT')==f.getTableData('CBDT');assert g.getTableData('CBLC')==f.getTableData('CBLC')
for d in [1,8]: make(d)

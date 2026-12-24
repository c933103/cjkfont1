import struct,json,copy,pathlib
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable
from fontTools.ttLib.tables.DefaultTable import DefaultTable
D=pathlib.Path('.'); grids=json.loads((D/'patterns-12.json').read_text())
names=['.notdef','M','J','sentinel']
patterns=[['............']*12,grids['M8005'],grids['J8005-separated-bars'],['#...........' if r==0 else '.'*r+'#'+'.'*(11-r) for r in range(12)]]
def rect(x0,y0,x1,y1):
 p=TTGlyphPen(None);p.moveTo((x0,y0));p.lineTo((x0,y1));p.lineTo((x1,y1));p.lineTo((x1,y0));p.closePath();return p.glyph()
fb=FontBuilder(1200,isTTF=True);fb.setupGlyphOrder(names);fb.setupCharacterMap({0x555A:'M',0xe012:'M',0xe013:'J',0xe014:'sentinel'})
fb.setupGlyf({n:rect(0,0,500,500) if n!='.notdef' else TTGlyphPen(None).glyph() for n in names});fb.setupHorizontalMetrics({n:(1200,0) for n in names});fb.setupHorizontalHeader(ascent=1000,descent=-200);fb.setupOS2(sTypoAscender=1000,sTypoDescender=-200,usWinAscent=1000,usWinDescent=200);fb.setupNameTable({'familyName':'Diagnostic Bitmap Control','styleName':'Regular'});fb.setupPost();fb.setupMaxp()
cmap=CmapSubtable.newSubtable(14);cmap.platformID=0;cmap.platEncID=5;cmap.language=0;cmap.cmap={};cmap.uvsDict={0xE0106:[(0x555A,'M')],0xE0107:[(0x555A,'J')]};fb.font['cmap'].tables.append(cmap)
fb.save('outline.ttf')
def bitmap(depth):
 payload=[];offsets=[0]
 for rows in patterns:
  img=b''
  for row in rows:
   if depth==1:img+=int(''.join('1' if v=='#' else '0' for v in row)+'0000',2).to_bytes(2,'big')
   else:img+=bytes([255 if v=='#' else 0 for v in row])
  glyph=struct.pack('>BBbbB',12,12,0,10,12)+img
  payload.append(glyph);offsets.append(offsets[-1]+len(glyph))
 return b''.join(payload),offsets
def make(depth,color):
 f=TTFont('outline.ttf');v=0x00030000 if color else 0x00020000
 payload,offs=bitmap(depth)
 # index table offset = 8 + 48; entry 8; subtable header 8 + five offsets.
 metric=struct.pack('>bbBbbbbbbbbb',10,-2,12,0,0,0,0,0,0,0,0,0)
 assert len(metric)==12
 it=struct.pack('>HHI',0,3,8)+struct.pack('>HHI',1,1,4)+struct.pack('>5I',*offs)
 size=struct.pack('>4I',56,len(it),1,0)+metric+metric+struct.pack('>2H4B',0,3,12,12,depth,1)
 assert len(size)==48
 for tag,data in [('CBLC' if color else 'EBLC',struct.pack('>2I',v,1)+size+it),('CBDT' if color else 'EBDT',struct.pack('>I',v)+payload)]:
  t=DefaultTable(tag);t.data=data;f[tag]=t
 filename=('cbdt' if color else 'ebdt')+str(depth)+'.ttf';f.save(filename)
 t=TTFont(filename);cl=t['CBLC' if color else 'EBLC'];dt=t['CBDT' if color else 'EBDT'];assert cl.strikes[0].bitmapSizeTable.bitDepth==depth;assert cl.strikes[0].bitmapSizeTable.ppemX==12
 for n in names:dt.strikeData[0][n].ensureDecompiled()
for d in [1,8]:
 for color in [False,True]:make(d,color)
(D/'synthetic-patterns.json').write_text(json.dumps(dict(zip(names,patterns)),indent=2))

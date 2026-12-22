from pathlib import Path
import json, numpy as np,freetype
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen
root=Path(__file__).parent; old=Path('/tmp/cjkfont-caaph-new1507');prev=Path('/tmp/cjkfont-caaph-clearance1533');p=Path('/tmp/cjkfont-caaph-qa1630')
rows=json.load(open(root/'phase-selected.json'))
weights=(100,300,350,400,500,700,900)
def draw(f,n):
 x=RecordingPen();f.getGlyphSet()[n].draw(x);return x.value
def source(c):
 if c=='0':return old/'selected-Sans-900.ttf'
 if c.startswith('O'):return p/f'oblique-{c[1:]}-Sans-900.ttf'
 return prev/f'{"respace" if "-" in c else "clearance"}-{c}-Sans-900.ttf'
with TTFont(root/'combined-Sans-900.ttf')as f:
 for i,r in enumerate(rows):
  n=f'v{i:03}'
  with TTFont(source(r['selected']['choice']))as g:
   assert draw(f,n)==draw(g,n),(r['key'],r['selected']['choice'])
print('exact held-out candidate outlines',len(rows))
for w in weights[:4]:
 with TTFont(root/f'combined-Sans-{w}.ttf')as f,TTFont(old/f'selected-Sans-{w}.ttf')as g:
  for i,r in enumerate(rows):
   n=f'v{i:03}';assert draw(f,n)==draw(g,n),(r['key'],w)
print('unchanged low-weight shapes',len(rows)*4)
fs=[freetype.Face(str(root/f'combined-Sans-{w}.ttf'))for w in weights]
for f in fs:f.set_pixel_sizes(0,128)
bad=[]
for i,r in enumerate(rows):
 inks=[]
 for f in fs:
  f.load_char(0xe000+i,freetype.FT_LOAD_NO_HINTING|freetype.FT_LOAD_RENDER);inks.append(sum(f.glyph.bitmap.buffer))
 if inks!=sorted(inks):bad.append((r['key'],inks))
print('nonmonotone',len(bad),bad)

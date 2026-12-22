from pathlib import Path
import collections, hashlib, itertools, json, sys
import freetype
from fontTools.ttLib import TTFont
from fontTools.pens.areaPen import AreaPen
p=Path(sys.argv[1])
out=Path(sys.argv[2])
rows=json.loads((p/'phase-selected.json').read_text())
weights=(100,300,350,400,500,700,900)
phases=((0,0),(16,48),(48,16)); sizes=(12,16,24,32,48,64,96,128)
paths=[p/f'combined-Sans-{w}.ttf' for w in weights]
faces=[freetype.Face(str(f)) for f in paths]
ttfs=[TTFont(f) for f in paths]
modes={'default':freetype.FT_LOAD_DEFAULT,'force_auto':freetype.FT_LOAD_FORCE_AUTOHINT,
       'no_auto':freetype.FT_LOAD_NO_AUTOHINT,'no_hint':freetype.FT_LOAD_NO_HINTING,
       'light':freetype.FT_LOAD_TARGET_LIGHT}
mat=freetype.Matrix(65536,0,0,65536)
prior=json.loads((p/'weight-sweep.json').read_text())
old={(r['key'],r['px'],tuple(r['phase']),r['mode']):r['new_ink'] for r in prior}
def snapshot(face,cp,flag):
    face.load_char(cp,flag|freetype.FT_LOAD_RENDER)
    b=face.glyph.bitmap
    raw=bytes(b.buffer)
    return sum(raw), (b.width,b.rows,b.pitch,face.glyph.bitmap_left,face.glyph.bitmap_top,hashlib.sha256(raw).hexdigest())
rates=collections.Counter();diff=collections.Counter(); regress=[];area=[]
for i,r in enumerate(rows):
    signs=[];programs=[]
    for f in ttfs:
        name=f.getBestCmap()[0xe000+i]
        gs=f.getGlyphSet();pen=AreaPen(gs);gs[name].draw(pen)
        signs.append(abs(pen.value))
        g=f['glyf'][name]
        programs.append(len(g.program.getBytecode()) if hasattr(g,'program') else 0)
    area.append({'key':r['key'],'absoluteSignedArea':signs,'glyphProgramBytes':programs,
                 'descendingPairs':sum(b<a for a,b in zip(signs,signs[1:]))})
for px,phase in itertools.product(sizes,phases):
    for f in faces:
        f.set_pixel_sizes(0,px);f.set_transform(mat,freetype.Vector(*phase))
    for i,r in enumerate(rows):
        ink={};bitmaps={}
        for mode,flag in modes.items():
            vals=[snapshot(f,0xe000+i,flag) for f in faces]
            ink[mode]=[a for a,b in vals];bitmaps[mode]=[b for a,b in vals]
            desc=[{'lighter':weights[j],'heavier':weights[j+1],'deltaInk':b-a}
                  for j,(a,b) in enumerate(zip(ink[mode],ink[mode][1:])) if b<a]
            rates[mode]+=len(desc)
            if desc:
                regress.append({'key':r['key'],'px':px,'phase':phase,'mode':mode,'pairs':desc,'ink':ink[mode]})
        for a,b in [('default','force_auto'),('no_auto','no_hint'),('default','no_auto'),('light','default')]:
            diff[f'{a}_vs_{b}']+=sum(x!=y for x,y in zip(bitmaps[a],bitmaps[b]))
        for mode,orig in [('default','native_default'),('no_hint','unhinted')]:
            diff[f'{mode}_ink_vs_prior']+=sum(a!=b for a,b in zip(ink[mode],old[(r['key'],px,phase,orig)]))
d={'freetypeVersion':freetype.version(),'weights':weights,'samplesPerMode':len(rows)*len(sizes)*len(phases),
    'bitmapComparisonsPerPair':len(rows)*len(sizes)*len(phases)*len(weights),
    'descendingPairs':dict(rates),'bitmapDifferences':dict(diff),'vectorAreaPairs':sum(r['descendingPairs'] for r in area),
    'areaMethod':'absolute signed contour area, not union or independent glyph identity',
    'globalHintPrograms':[{'weight':w,'hasFpgm':'fpgm' in f,'hasPrep':'prep' in f,'hasCvt':'cvt ' in f} for w,f in zip(weights,ttfs)],
    'glyphHintPrograms':sum(sum(r['glyphProgramBytes']) for r in area),'area':area,'regressions':regress}
(out/'diagnosis.json').write_text(json.dumps(d,indent=2)+'\n')
print(json.dumps({k:v for k,v in d.items() if k not in ('area','regressions')},indent=2))

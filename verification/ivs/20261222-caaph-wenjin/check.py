import json, hashlib, collections, pathlib
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen
files={int(p.stem.split('P')[1].split('-')[0]):TTFont(p) for p in pathlib.Path('.').glob('*.otf')}
pairs=json.load(open('pairs.json'))
assert len(pairs)==198
def outline(f,g):
 gs=f.getGlyphSet(); pen=DecomposingRecordingPen(gs);gs[g].draw(pen)
 return hashlib.sha256(repr(pen.value).encode()).hexdigest()
rows=[]
for c,v in sorted(pairs):
 f=files[c>>16]; forms=dict((k,n) for t in f['cmap'].tables if t.format==14 for k,n in t.uvsDict.get(v,[]))
 if c not in forms: rows.append(dict(base=hex(c),selector=hex(v),missing=True));continue
 g=forms[c] or f.getBestCmap().get(c)
 rows.append(dict(base=hex(c),selector=hex(v),name=g,default=not forms[c],outline_sha256=outline(f,g)))
out={'rows':rows,'mapped':sum('missing' not in x for x in rows), 'default':sum(x.get('default',False) for x in rows)}
groups=collections.defaultdict(list)
for row in rows: groups[row['base']].append(row)
out['outline_collisions']=[{'base':b,'mapped':len([r for r in a if 'missing' not in r]),'distinct':len(set(r['outline_sha256'] for r in a if 'missing' not in r)), 'rows':a} for b,a in groups.items() if len(set(r['outline_sha256'] for r in a if 'missing' not in r))!=len(a)]
f=files[0];gs=f.getGlyphSet();c=0x732e; nominal=f.getBestCmap()[c]
items=[('nominal',nominal)]; items.extend((r['selector'],r['name']) for r in groups[hex(c)] if 'name' in r)
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="990" height="235" viewBox="0 0 990 235"><rect width="990" height="235" fill="white"/>']
for i,(label,g) in enumerate(items):
 pen=SVGPathPen(gs);gs[g].draw(pen);bp=BoundsPen(gs);gs[g].draw(bp); x,y,X,Y=bp.bounds
 scale=143/max(X-x,Y-y); sx=14+i*165+(143-(X-x)*scale)/2-x*scale; sy=18+(143-(Y-y)*scale)/2+Y*scale
 svg.append(f'<path d="{pen.getCommands()}" transform="translate({sx} {sy}) scale({scale} {-scale})" fill="black"/>')
 svg.append(f'<text x="{12+i*165}" y="190" font-family="DejaVu Sans" font-size="16">{label}</text>')
svg.append('</svg>')
pathlib.Path('samples.svg').write_text(''.join(svg))
out['selected']={'nominal':nominal,'nominal_outline':outline(f,nominal),'explicit':groups[hex(c)]}
pathlib.Path('result.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({k:v for k,v in out.items() if k!='rows'},indent=2))

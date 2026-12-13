"""CJKFont1 interlinear punctuation experiment, encoding revision 1."""
from pathlib import Path
from math import pi, sin, cos
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables as ot
from fontTools.otlLib.builder import buildLookup, buildSingleSubstSubtable
from fontTools.pens.t2CharStringPen import T2CharStringPen
import argparse

FIRST = 0x103D68
CODES = range(FIRST, FIRST + 8)
REGIONS = {'HK': 4, 'TC': 3, 'SC': 2}
# Offset 0/1/2/3 = initial/medial/final/isolated. The next four are wavy.
START, END = 1, 2
ALLOWED = [START, 0, END, START | END] * 2
KEYS = [(i, ALLOWED[i]) for i in range(8)]
KEYS += [(i, trim) for i in range(8) for trim in range(4)
         if trim & ~ALLOWED[i] == 0 and trim != ALLOWED[i]]
INSET = 70  # font units per adjoining end, within CLReq's 1/8 em

def check_codes(occupied, source):
    hits = sorted(set(CODES).intersection(occupied))
    if hits:
        raise ValueError(f'{source} already uses ' + ', '.join(f'U+{c:X}' for c in hits))

def annotate(text, title=False):
    """One mark after each ideograph and any immediately attached VS."""
    units = []
    for ch in text:
        cp = ord(ch)
        if 0xfe00 <= cp <= 0xfe0f or 0xe0100 <= cp <= 0xe01ef:
            if not units or len(units[-1]) != 1:
                raise ValueError('unexpected variation selector')
            units[-1] += ch
        elif (0x3400 <= cp <= 0x4dbf or 0x4e00 <= cp <= 0x9fff or
              0xf900 <= cp <= 0xfaff or 0x20000 <= cp <= 0x2fa1f or
              0x30000 <= cp <= 0x3347f or cp in (0x3005, 0x3007)):
            units.append(ch)
        else:
            raise ValueError('expected full-em Han text')
    if not units:
        raise ValueError('empty name or title')
    offset = FIRST + (4 if title else 0)
    positions = [3] if len(units) == 1 else [0] + [1]*(len(units)-2) + [2]
    return ''.join(ch + chr(offset + pos) for ch, pos in zip(units, positions))

def prepare(source, index, path):
    """Retain the entire cmap and all reachable layout variants before adding CIDs."""
    t = TTFont(source, fontNumber=index, recalcTimestamp=False, recalcBBoxes=False)
    for sub in t['cmap'].tables:
        check_codes(sub.cmap, source)
    op = subset.Options()
    op.layout_features = op.name_IDs = op.name_languages = ['*']
    op.notdef_outline = op.hinting = True
    op.drop_tables = []
    sub = subset.Subsetter(options=op)
    selectors = {vs for c in t['cmap'].tables if c.format == 14 for vs in c.uvsDict}
    sub.populate(unicodes=set(t.getBestCmap()) | selectors)
    sub.subset(t)
    t.recalcBBoxes = False
    t.save(path)

def draw(vertical, wave, trim, private, subrs, serif):
    pen = T2CharStringPen(-getattr(private, 'nominalWidthX', 0), None)
    # Anchor the horizontal glyph one cell back. In vertical text the pen is
    # centred on the column, one cell below the preceding character.
    def point(x, y):
        return (y - 380, -120 - x) if vertical else (x, y)
    lo = -1000 + (INSET if trim & START else 0)
    hi = -(INSET if trim & END else 0)
    radius = (14 if serif else 17) if wave else (17 if serif else 21)
    omega = 4*pi/1000
    def edge(x, sign):
        slope = 32*omega*cos(omega*x) if wave else 0
        y = -194 + (32*sin(omega*x) if wave else 0) + sign*radius
        return y, slope
    pen.moveTo(point(lo, edge(lo, 1)[0]))
    for a, b, sign in [(lo, hi, 1), (hi, lo, -1)]:
        if sign == -1:
            pen.lineTo(point(a, edge(a, sign)[0]))
        if not wave:
            pen.lineTo(point(b, edge(b, sign)[0]))
            continue
        # Cubic Hermite pieces, fixed 2 cycles per em even at trimmed ends.
        step = (b-a)/16
        for j in range(16):
            x, xx = a + j*step, a + (j+1)*step
            y, m = edge(x, sign)
            yy, mm = edge(xx, sign)
            pen.curveTo(point(x+step/3, y+m*step/3),
                        point(xx-step/3, yy-mm*step/3), point(xx, yy))
    pen.closePath()
    return pen.getCharString(private, subrs)

def install_rules(t, names, bases):
    table = t['GSUB'].table
    def add(sub):
        idx = len(table.LookupList.Lookup)
        table.LookupList.Lookup.append(buildLookup([sub], table='GSUB', extension=True))
        table.LookupList.LookupCount = idx + 1
        return idx
    def cov(glyphs):
        obj = ot.Coverage()
        obj.glyphs = sorted(set(glyphs), key=t.getGlyphID)
        return obj
    def trim_rule(bit, neighbours):
        replacements = {names[i, m, False]: names[i, m | bit, False]
                        for i, m in KEYS if ALLOWED[i] & bit and not m & bit}
        sub = ot.ChainContextSubst()
        sub.Format = 3
        # First coverage in BacktrackCoverage is the closest glyph.
        context = [cov(bases), cov(names[i, m, False] for i, m in KEYS if ALLOWED[i] & neighbours)]
        sub.BacktrackCoverage = context if bit == START else []
        sub.LookAheadCoverage = context if bit == END else []
        sub.InputCoverage = [cov(replacements)]
        rec = ot.SubstLookupRecord()
        rec.SequenceIndex = 0
        rec.LookupListIndex = add(buildSingleSubstSubtable(replacements))
        sub.SubstLookupRecord = [rec]
        return add(sub)
    # The default must work even when a layout engine shapes each marker alone.
    # ss01 is for callers that keep the WHOLE text in a single shaping run.
    reset = add(buildSingleSubstSubtable({names[i, m, False]: names[i, 0, False]
                                          for i, m in KEYS if m}))
    rules = [reset, trim_rule(START, END), trim_rule(END, START)]
    vert = add(buildSingleSubstSubtable({names[i,m,False]: names[i,m,True] for i,m in KEYS}))
    records = table.FeatureList.FeatureRecord
    if any(f.FeatureTag == 'ss01' for f in records):
        raise ValueError('ss01 is already allocated')
    for f in records:
        if f.FeatureTag in ('vert','vrt2'):
            f.Feature.LookupListIndex.append(vert)
            f.Feature.LookupCount = len(f.Feature.LookupListIndex)
    # Keep feature indices sorted when adding a new global feature.
    index = sum(f.FeatureTag < 'ss01' for f in records)
    feature = ot.FeatureRecord()
    feature.FeatureTag = 'ss01'
    feature.Feature = ot.Feature()
    feature.Feature.FeatureParams = None
    feature.Feature.LookupListIndex = rules
    feature.Feature.LookupCount = len(rules)
    records.insert(index,feature)
    table.FeatureList.FeatureCount = len(records)
    if getattr(table, 'FeatureVariations', None):
        raise ValueError('expected a static font')
    for sc in table.ScriptList.ScriptRecord:
        for lang in [sc.Script.DefaultLangSys] + [r.LangSys for r in sc.Script.LangSysRecord]:
            if lang is None:
                continue
            lang.FeatureIndex = sorted([n + (n >= index) for n in lang.FeatureIndex] + [index])
            lang.FeatureCount = len(lang.FeatureIndex)
            if index <= lang.ReqFeatureIndex < 65535:
                lang.ReqFeatureIndex += 1

def build(prepared, style, region, out):
    t = TTFont(prepared, recalcTimestamp=False, recalcBBoxes=False)
    if t['head'].unitsPerEm != 1000 or t['VORG'].defaultVertOriginY != 880:
        raise ValueError('unexpected source geometry')
    family = f'CJKFont1 Marks {style} {region}'
    ps = family.replace(' ', '') + '-Regular'
    top = t['CFF '].cff.topDictIndex[0]
    order = list(t.getGlyphOrder())
    bases = [g for g in order if t['hmtx'][g][0] == 1000]
    used = set(order)
    free = (f'cid{i:05d}' for i in range(1,65535) if f'cid{i:05d}' not in used)
    names = {}
    private = top.FDArray[0].Private
    idx = top.CharStrings.charStringsIndex
    for v in (False, True):
        for i,m in KEYS:
            name = names[i,m,v] = next(free)
            cs = draw(v, i>=4, m, private, t['CFF '].cff.GlobalSubrs, style=='Serif')
            top.CharStrings.charStrings[name] = len(idx)
            idx.append(cs)
            top.FDSelect.gidArray.append(0)
            order.append(name)
            x_min, y_min, x_max, y_max = cs.calcBounds(None)
            origin = -120 if v else 880
            t['hmtx'][name] = (0, round(x_min))
            t['vmtx'][name] = (0, origin-round(y_max))
            t['VORG'][name] = origin
    if len(order)>65535:
        raise ValueError('too many glyphs')
    top.FontBBox[0] = min(-1000, top.FontBBox[0])
    t["head"].xMin = min(-1000, t["head"].xMin)
    t["hhea"].minLeftSideBearing = min(-1000, t["hhea"].minLeftSideBearing)
    t["vhea"].minBottomSideBearing = min(-1125, t["vhea"].minBottomSideBearing)
    t.setGlyphOrder(order)
    top.charset = order
    t['maxp'].numGlyphs = len(order)
    check_codes(t.getBestCmap(), prepared)
    for cmap in t['cmap'].tables:
        if cmap.format==12 and cmap.isUnicode():
            cmap.cmap.update({cp:names[i,ALLOWED[i],False] for i,cp in enumerate(CODES)})
    install_rules(t, names, bases)
    t['CFF '].cff.fontNames[0] = ps
    top.FamilyName = family
    top.FullName = family + ' Regular'
    for i,fd in enumerate(top.FDArray):
        fd.FontName = ps + '-' + str(i)
    for num in (1,2,3,4,5,6,16,17,18,21,22,25):
        t['name'].removeNames(nameID=num)
    for num,value in {1:family,2:'Regular',3:'0.001;CJK1;'+ps,4:top.FullName,
                      5:'Version 0.001',6:ps}.items():
        t['name'].setName(value,num,3,1,0x409)
    t['head'].fontRevision = 0.001
    dest = out / (ps + '.otf')
    t.save(dest)
    return dest

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('root', type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('style', choices=['Sans','Serif'])
    parser.add_argument('region', choices=REGIONS)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as d:
        base = Path(d)/'base.otf'
        prepare(args.root/args.style/'OTC'/('Noto'+args.style+'CJK-Regular.ttc'),
                REGIONS[args.region], base)
        print(build(base, args.style, args.region, args.out))

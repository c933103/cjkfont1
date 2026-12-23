"""Produce and verify both punctuation variants of pinned CJKFont1 Unicode TTCs.

The source release is never overwritten. Unsupported faces appear only in the
ordinary edition, unchanged. Later multipart faces are renamed in the opt-in
edition but cannot propagate marking state across independent shaping runs.
"""
from io import BytesIO
from pathlib import Path
from hashlib import sha256
import argparse
import re
from fontTools.ttLib import TTCollection, TTFont
from name_title_marks import BASES, REGIONS, SEQUENCES, install, rename
from verify_marks import check_face, pairs


def region(font):
    family=font['name'].getDebugName(1) or ''
    match=re.search(r'\b(JP|KR|SC|TC|HK|KX|MO)\b',family)
    if match is None: raise ValueError('unrecognized region: '+family)
    return match.group(1)


def stored(font):
    buf=BytesIO();font.save(buf,reorderTables=False);buf.seek(0)
    return TTFont(buf,lazy=True,recalcTimestamp=False,recalcBBoxes=False)


def build(source,out):
    outputs=[]
    for marked,subdir in ((False,'conventional'),(True,'name-title-mark')):
        folder=out/subdir;folder.mkdir(parents=True,exist_ok=True)
        target=folder/(source.stem+('-NameAndTitleMark' if marked else '')+source.suffix)
        result=TTCollection();selected=[]
        with TTCollection(source,lazy=True,recalcTimestamp=False,recalcBBoxes=False) as src:
            for i,f in enumerate(src.fonts):
                reg=region(f);eligible=reg in REGIONS
                if marked and not eligible:continue
                cps=set(f.getBestCmap());has=set(BASES)<=cps
                if eligible and has:install(f,reg,marked)
                if eligible and marked:rename(f)
                selected.append((i,eligible,has))
                # Save a face and reopen it lazily to avoid retaining decoded
                # outlines and thousands of layout rules across the collection.
                result.fonts.append(stored(f));f.tables.clear()
            result.save(target);result.close()
        checks=0;active=0
        with TTCollection(source,lazy=True) as src, TTCollection(target,lazy=True) as dst:
            assert len(dst.fonts)==len(selected)
            ps=set()
            for j,(i,eligible,has) in enumerate(selected):
                a,b=src.fonts[i],dst.fonts[j]
                name=b['name'].getDebugName(6);assert name not in ps;ps.add(name)
                assert a.getBestCmap().keys()==b.getBestCmap().keys()
                if eligible and has:
                    checks+=check_face(source,i,target,j,marked);active+=1
                else:
                    assert pairs(a)==pairs(b) and a.getBestCmap()==b.getBestCmap()
                    assert a['maxp'].numGlyphs==b['maxp'].numGlyphs
                    # Renaming an alternate multipart face necessarily changes CFF metadata.
                    # Compare against an independently renamed source, not the old name bytes.
                    if marked:rename(a)
                    for tag in ('GSUB','GPOS','GDEF','CFF ','glyf','hmtx','vmtx','VORG'):
                        if tag in a:assert a.getTableData(tag)==b.getTableData(tag),(source,i,tag)
                if marked:assert region(b) in REGIONS and b['name'].getDebugName(6).endswith('-NTM')
                else:assert a['name'].getDebugName(6)==b['name'].getDebugName(6)
        print(target, 'active faces',active,'shape checks',checks,flush=True)
        outputs.append((target,active,checks))
    return outputs


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('family',choices=('Sans','Serif'));p.add_argument('weight');p.add_argument('out',type=Path);p.add_argument('--ucd',type=Path,action='append',default=[]);a=p.parse_args()
    for path in a.ucd:
        registered={tuple(int(x,16) for x in row.split(';',1)[0].split()) for raw in path.read_text().splitlines() if (row:=raw.split('#',1)[0].strip())}
        assert not SEQUENCES&registered,(path,SEQUENCES&registered)
    manifest={f:h for h,f in (l.split() for l in (a.root/'SHA256SUMS').read_text().splitlines() if l.strip())}
    sources=[a.root/a.family/f'CJKFont1{kind}{a.family}-{a.weight}.ttc' for kind in ('Unicode','Han')]
    for path in sources:assert sha256(path.read_bytes()).hexdigest()==manifest[path.relative_to(a.root).as_posix()],path
    results=[r for path in sources for r in build(path,a.out)]
    assert all(active>0 for _,active,_ in results[:2]),'No delimiter-bearing faces transformed'
    (a.out/'SHA256SUMS').write_text(''.join(f'{sha256(path.read_bytes()).hexdigest()}  {path.relative_to(a.out)}\n' for path,_,_ in results))
    (a.out/'VERIFICATION.tsv').write_text('file\tactive_faces\tshape_checks\n'+''.join(f'{path.relative_to(a.out)}\t{active}\t{checks}\n' for path,active,checks in results))

if __name__=='__main__':main()

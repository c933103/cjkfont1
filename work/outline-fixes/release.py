"""Build the reviewed KX selection and the five released Kai regional updates."""
from pathlib import Path
import csv
import sys
ROOT=Path(__file__).resolve().parents[2]
for folder in ('work/coverage','work/regular','work/regular/release','work/formats'):
    sys.path.insert(0,str(ROOT/folder))
from package import package
from fontTools.ttLib import TTFont
import uharfbuzz as hb
from build import select_kx, RECIPES, standalone
from build_release import stamp, archive, glyphs, SOURCE
from build_off5 import convert
from kai_expand import additions, insert_regional_additions
from multipart import static
from verify import shape, DIRECTIONS, LOCALES
import kx_subsets, check, variable

VERSION='0.105'

def run(kind,prior,out,dist):
    dist.mkdir(exist_ok=True,parents=True)
    license=ROOT/'Serif/LICENSE'
    if kind!='Regular':
        variable.REVIEWED=kx_subsets.reviewed()
        variable.build(kind,out)
        for p in sorted(out.rglob('*')):
            if p.suffix.lower() in ('.ttf','.otf','.ttc'):
                stamp(p,VERSION)
        if kind!='SansMono':
            android=out/'android'/kind
            variable.web_collection(sorted((android/'parts').glob('*.ttf')), android/(kind+'KX-wght-400-900.ttf.ttc'))
        check.variable(out,kind);check.collections(out)
        package(kind,out,dist,VERSION,1)
        return
    compat=out/'compat';compat.mkdir(parents=True,exist_ok=True)
    for i,design in enumerate(('Sans','Serif')):
        name=f'CJKFont1{design}KX-Regular.otf'
        with TTFont(prior/name,recalcTimestamp=False) as font:
            select_kx(font,{ord(c):f'cid{r[i]:05}' for c,r in RECIPES['kx'].items()})
            font.save(compat/name)
        with TTFont(compat/name) as f:
            shaper=hb.Font(hb.Face((compat/name).read_bytes()))
            for lang in LOCALES:
                for direction in DIRECTIONS:
                    assert shape(shaper,f.getGlyphOrder(),'靛',lang,direction)[0][0]==f'cid{RECIPES["kx"]["靛"][i]:05}'
    with TTFont(SOURCE,fontNumber=4) as hk:
        new=additions(hk);old=additions(hk,repair_confirmed=False)
        for i,region in enumerate(('JP','KR','SC','TC','HK')):
            name=f'CJKFont1Kai{region}-Study.otf'
            with TTFont(prior/name) as f,TTFont(SOURCE,fontNumber=i) as local:
                forms=glyphs(f);before=forms.copy()
                insert_regional_additions(forms,new,old,local.getBestCmap(),hk.getBestCmap(), region=region)
                assert {cp for cp in before if before[cp] is not forms[cp]}==set(map(ord,'旺咊'))
                standalone(compat/name,f['name'].getDebugName(1),forms,f)
    for p in compat.glob('*.otf'):stamp(p,VERSION)
    formats=out/'formats';static(compat,formats);kx_subsets.regional_static(compat,formats)
    for p in sorted(formats.rglob('*')):
        if p.suffix.lower() in ('.ttc','.otf','.ttf'):
            stamp(p,VERSION)
    check.static(formats,compat);check.collections(formats)
    from verify_kai_contact import raster
    for name in compat.glob('*.otf'):
        dest=out/'OFF5'/(name.stem+'-OFF5.ttf');dest.parent.mkdir(exist_ok=True)
        convert(name,dest)
        stamp(dest,VERSION)
        # Layout is read from the generated file using HarfBuzz's OFF5 engine.
        h=hb.Font(hb.Face(dest.read_bytes())); assert set(h.face.unicodes)==set(hb.Face(name.read_bytes()).unicodes)
        if 'Kai' in name.name:
            for ch,holes in [('旺',2),('咊',1)]:
                for size in (96,192,384):
                    assert raster(name,ord(ch),size)[1]==holes
        else:
            gid=h.get_nominal_glyph(ord('靛'))
            from check import shape as gids
            assert all(gids(h,'靛',lang,d)==[gid] for lang in LOCALES for d in DIRECTIONS)
    for title,folder in [('Regular-OTF',compat),('OFF5',out/'OFF5'),('Multipart',formats)]:
        files={p.relative_to(folder).as_posix():p for p in folder.rglob('*') if p.is_file()}
        files['OFL.txt']=license
        archive(dist/f'CJKFont1-{VERSION}-{title}.zip',files)

if __name__=='__main__':
    run(sys.argv[1],*map(Path,sys.argv[2:]))

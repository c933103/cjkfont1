"""Minimal TrueType fixture retains an existing Han IVS and checks rejection guards."""
from tempfile import TemporaryDirectory
from pathlib import Path
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable
from name_title_marks import install
from verify_marks import check_face, Shaper

def run():
    with TemporaryDirectory() as d:
        path=Path(d)/'fixture.ttf';cps=sorted(set(map(ord,'＿《》〈〉甲乙丙香港史記')));names={c:f'u{c:X}' for c in cps};order=['.notdef']+list(names.values())+['alternate'];fb=FontBuilder(1000,isTTF=True);fb.setupGlyphOrder(order);fb.setupCharacterMap(names)
        glyphs={}
        for n in order:
            pen=TTGlyphPen(None);height=500 if n=='alternate' else 700
            pen.moveTo((100,0));pen.lineTo((800,0));pen.lineTo((800,height));pen.lineTo((100,height));pen.closePath();glyphs[n]=pen.glyph()
        fb.setupGlyf(glyphs);fb.setupHorizontalMetrics({n:(1000,100) for n in order});fb.setupHorizontalHeader(ascent=880,descent=-120);fb.setupVerticalMetrics({n:(1000,90) for n in order});fb.setupVerticalHeader(ascent=500,descent=-500);fb.setupNameTable({'familyName':'CJKFont1 Synthetic HK','styleName':'Regular'});fb.setupOS2();fb.setupPost(keepGlyphNames=True);fb.setupMaxp()
        uv=CmapSubtable.newSubtable(14);uv.platformID,uv.platEncID,uv.language=0,5,255;uv.cmap={};uv.uvsDict={0xE0100:[(ord('甲'),'alternate')]};fb.font['cmap'].tables.append(uv);fb.save(path)
        for mode in (False,True):
            f=TTFont(path,recalcBBoxes=False);install(f,'HK',mode);dest=Path(d)/f'marked-{mode}.ttf';f.save(dest);f.close()
            print('TrueType',mode,check_face(path,0,dest,0,mode),'checks')
            sh=Shaper(dest,0)
            for vertical in (False,True):
                glyphs=sh.shape('＿\ufe00甲\U000e0100＿\ufe01',vertical)
                assert sum(gid==order.index('alternate') for gid,*_ in glyphs)==1
                assert len(glyphs)==4
            sh.close()
            f=TTFont(dest)
            try:install(f,'HK',mode)
            except ValueError as e:assert 'conflicting' in str(e)
            else:raise AssertionError('duplicate private mapping accepted')
        f=TTFont(path)
        try:install(f,'JP')
        except ValueError:pass
        else:raise AssertionError('JP unexpectedly eligible')

if __name__=='__main__':run()

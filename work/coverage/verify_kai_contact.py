#!/usr/bin/env python3
"""Run with a pinned Noto Serif CJK collection and project coverage sources."""
import argparse
from pathlib import Path
import json
from itertools import product
import sys
import freetype
import pathops
import uharfbuzz as hb
import numpy as np
from scipy.ndimage import label
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen

base=Path(__file__).resolve().parent
for here in (base/"work/coverage",base.parent/"coverage",base):
    if (here/"kai_expand.py").exists():
        sys.path[:0]=[str(here),str(here.parent/"regular"),str(here.parent/"regular/release")]
        break
from kai_expand import additions, VERIFIED_SEPARATE, translated_path, charstring_program, insert_regional_additions
from build import standalone
from build_off5 import convert

expected={ord("咊"):1,ord("旺"):2}


def raster(file,cp,size,threshold=128,index=0,phase=(0,0)):
    f=freetype.Face(str(file),index=index)
    f.set_pixel_sizes(0,size)
    f.set_transform(freetype.Matrix(65536,0,0,65536),freetype.Vector(*phase))
    f.load_char(cp,freetype.FT_LOAD_RENDER|freetype.FT_LOAD_NO_HINTING|freetype.FT_LOAD_NO_BITMAP)
    bm=f.glyph.bitmap
    mat=np.array(bm.buffer,dtype=np.uint8).reshape(bm.rows,bm.pitch)[:,:bm.width]>=threshold
    ink,raw_n=label(mat,structure=np.ones((3,3),dtype=np.uint8))
    n=int((np.bincount(ink.ravel())[1:]>=4).sum())
    cells,_=label(~np.pad(mat,1),structure=np.array([[0,1,0],[1,1,1],[0,1,0]]))
    # Record raw foreground too; tiny threshold islands are not drawn strokes.
    areas=np.bincount(cells.ravel())[2:]
    bg=int((areas>=4).sum())
    return int(n),bg,int(raw_n)


def exact_drawing(font, cp):
    out=RecordingPen()
    font.getGlyphSet()[font.getBestCmap()[cp]].draw(out)
    return out


def drawing_from_hb(font, cp):
    path=pathops.Path()
    font.draw_glyph_with_pen(font.get_nominal_glyph(cp),path.getPen())
    return pathops.simplify(path,clockwise=False)


def verify_off5(otf, destination, changed):
    # The writer emits conversion facts on stdout; keep the JSON receipt clean.
    from contextlib import redirect_stdout
    with redirect_stdout(sys.stderr):
        convert(otf,destination)
    a,b=(hb.Font(hb.Face(p.read_bytes())) for p in (otf,destination))
    assert a.face.glyph_count==b.face.glyph_count
    assert set(a.face.unicodes)==set(b.face.unicodes)
    for cp in a.face.unicodes:
        a_id,b_id=(x.get_nominal_glyph(cp) for x in (a,b))
        assert a_id==b_id
        for method in ("get_glyph_h_advance","get_glyph_v_advance","get_glyph_v_origin"):
            assert getattr(a,method)(a_id)==getattr(b,method)(b_id)
    delta={}
    for cp in changed:
        outline,roundtrip=(drawing_from_hb(x,cp) for x in (a,b))
        area=abs(pathops.op(outline,roundtrip,pathops.PathOp.XOR).area)
        assert area<.01,(destination.name,hex(cp),area)
        delta[chr(cp)]=area
    return {"harfbuzz":hb.version_string(),"glyphs":b.face.glyph_count,"changed_geometry_xor":delta}


def main(ttc, released, out):
    with TTFont(ttc,fontNumber=4) as hk:
        old=additions(hk,repair_confirmed=False)
        corrected=additions(hk)
        changes={cp for cp in old if old[cp].value!=corrected[cp].value}
        assert len(old)==134 and changes==VERIFIED_SEPARATE
        src_cids={chr(cp):hk.getBestCmap()[cp] for cp in sorted(changes)}
        hk_cmap=hk.getBestCmap()
        for cp in changes:
            contours=list(translated_path(corrected[cp]).contours)
            assert sum(c.clockwise for c in contours)==expected[cp]
            assert sum(not c.clockwise for c in contours)==2
    out.mkdir(parents=True,exist_ok=True)
    metrics={}
    encoded={}
    for i,region in enumerate(("JP","KR","SC","TC","HK")):
        with TTFont(ttc,fontNumber=i) as src:
            if any(src.getBestCmap()[ord(ch)]!=cid for ch,cid in src_cids.items()):
                raise ValueError("Regional identity changed; must not replace that outlined variant")
            source_path=released/f"CJKFont1Kai{region}StudyPart1-Regular.otf"
            with TTFont(source_path) as released_font:
                drawings0={cp:exact_drawing(released_font,cp) for cp in released_font.getBestCmap()}
                assert all(charstring_program(drawings0[cp])==charstring_program(old[cp]) for cp in changes)
                drawings1=dict(drawings0)
                # Existing fonts retain all previously released mappings: the
                # body of this acceptance test sends only the two repairs.
                requested={cp:corrected[cp] for cp in changes}
                insert_regional_additions(drawings1,requested,old,src.getBestCmap(),hk_cmap, region=region)
                assert {cp for cp in drawings0 if drawings0[cp] is not drawings1[cp]}==changes
                # Different installed contours must not be replaced even when cmap matches.
                other=dict(drawings0)
                other[ord("旺")]=drawings0[ord("咊")]
                insert_regional_additions(other,requested,old,src.getBestCmap(),hk_cmap, region=region)
                assert other[ord("旺")] is drawings0[ord("咊")]
                # Different regional CID and already repaired variant are also preserved.
                clone=dict(drawings1)
                one=ord("咊")
                clone[one]=drawings0[one]
                insert_regional_additions(clone,requested,old,{**src.getBestCmap(),one:"different"},hk_cmap, region=region)
                assert all(clone[cp] is (drawings0 if cp==one else drawings1)[cp] for cp in changes)
                # Even identical Serif CIDs cannot introduce an undocumented Kai assignment.
                unknown=0x30EDD
                empty={}
                same_reference={unknown:src_cids["旺"]}
                try:
                    insert_regional_additions(empty,{unknown:corrected[ord("旺")]},{},
                                              same_reference,same_reference,region=region)
                except ValueError as error:
                    assert "no recorded Kai treatment" in str(error) and not empty
                else:
                    raise AssertionError("Unrecorded cross-region transfer")
                dest=out/f"{region}-candidate.otf"
                standalone(dest,f"Kai contact proof {region}",drawings1,released_font)
                with TTFont(dest) as compiled:
                    assert compiled.getBestCmap().keys()==released_font.getBestCmap().keys()
                    for cp,gn in compiled.getBestCmap().items():
                        prior=released_font.getBestCmap()[cp]
                        assert compiled["hmtx"][gn][0]==released_font["hmtx"][prior][0]
                        if cp not in changes:
                            assert charstring_program(exact_drawing(compiled,cp))==charstring_program(drawings0[cp])
            encoded[region]=verify_off5(dest,dest.with_suffix(".ttf"),changes)
            paths=[source_path,dest]
            metrics[region]={}
            for cp in sorted(changes):
                rows=[]
                for size in (24,32,48,96,192,384):
                    orig,after=[raster(x,cp,size) for x in paths]
                    cloned=raster(ttc,cp,size,index=i)
                    if size>=96:
                        assert orig!=after and after[1]==cloned[1]==expected[cp]
                        assert after[0]>orig[0]
                    rows.append({"ppem":size,"prior":orig,"candidate":after,"noto_reference":cloned})
                phases={}
                for size in (24,32,36,40,48,64,96):
                    raw=[raster(paths[1],cp,size,phase=ph)
                         for ph in product(range(0,64,8),repeat=2)]
                    full=sum(r[:2]==(2,expected[cp]) for r in raw)
                    if size>=32:
                        assert full==64,(region,hex(cp),size,full)
                    phases[size]={"substantial_shape_pass":full,"raw_extra_ink_islands":
                        sum(r[2]>r[0] for r in raw)}
                # Positive control only: the actual previous installed face
                # must fail this same structural criterion in at least one phase.
                assert any(raster(paths[0],cp,32,phase=ph)[:2]!=(2,expected[cp])
                           for ph in product(range(0,64,8),repeat=2))
                metrics[region][chr(cp)]={"base_origin":rows,"phases":phases}
    print(json.dumps({"source":str(ttc.name),"source_cids":src_cids,"same_outline_recipes":132,"faces":metrics,"off5_roundtrip":encoded},ensure_ascii=False,indent=2))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("ttc",type=Path)
    parser.add_argument("released",type=Path)
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    main(args.ttc,args.released,args.out)

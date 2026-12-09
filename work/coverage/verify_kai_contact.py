#!/usr/bin/env python3
"""Run with a pinned Noto Serif CJK collection and project coverage sources."""
import argparse
from pathlib import Path
import json
import sys
import freetype
import numpy as np
from scipy.ndimage import label
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen

base=Path(__file__).resolve().parent
for here in (base/"work/coverage",base.parent/"coverage",base):
    if (here/"kai_expand.py").exists():
        sys.path[:0]=[str(here),str(here.parent/"regular")]
        break
from kai_expand import additions, VERIFIED_SEPARATE, translated_path, charstring_program, insert_regional_additions
from build import standalone

expected={ord("咊"):1,ord("旺"):2}


def raster(file,cp,size,threshold=128,index=0):
    f=freetype.Face(str(file),index=index)
    f.set_pixel_sizes(0,size)
    f.load_char(cp,freetype.FT_LOAD_RENDER|freetype.FT_LOAD_NO_HINTING|freetype.FT_LOAD_NO_BITMAP)
    bm=f.glyph.bitmap
    mat=np.array(bm.buffer,dtype=np.uint8).reshape(bm.rows,bm.pitch)[:,:bm.width]>=threshold
    n=label(mat,structure=np.ones((3,3),dtype=np.uint8))[1]
    cells,_=label(~np.pad(mat,1),structure=np.array([[0,1,0],[1,1,1],[0,1,0]]))
    # At outline sizes a 1px threshold island is not a glyph counter.
    areas=np.bincount(cells.ravel())[2:]
    bg=int((areas>=4).sum()) if size>=96 else len(areas)
    return int(n),int(bg)


def exact_drawing(font, cp):
    out=RecordingPen()
    font.getGlyphSet()[font.getBestCmap()[cp]].draw(out)
    return out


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
                insert_regional_additions(drawings1,requested,old,src.getBestCmap(),hk_cmap)
                assert {cp for cp in drawings0 if drawings0[cp] is not drawings1[cp]}==changes
                # Different installed contours must not be replaced even when cmap matches.
                other=dict(drawings0)
                other[ord("旺")]=drawings0[ord("咊")]
                insert_regional_additions(other,requested,old,src.getBestCmap(),hk_cmap)
                assert other[ord("旺")] is drawings0[ord("咊")]
                # Different regional CID and already repaired variant are also preserved.
                clone=dict(drawings1)
                one=ord("咊")
                clone[one]=drawings0[one]
                insert_regional_additions(clone,requested,old,{**src.getBestCmap(),one:"different"},hk_cmap)
                assert all(clone[cp] is (drawings0 if cp==one else drawings1)[cp] for cp in changes)
                dest=out/f"{region}-candidate.otf"
                standalone(dest,f"Kai contact proof {region}",drawings1,released_font)
                with TTFont(dest) as compiled:
                    assert compiled.getBestCmap().keys()==released_font.getBestCmap().keys()
                    for cp,gn in compiled.getBestCmap().items():
                        prior=released_font.getBestCmap()[cp]
                        assert compiled["hmtx"][gn][0]==released_font["hmtx"][prior][0]
                        if cp not in changes:
                            assert charstring_program(exact_drawing(compiled,cp))==charstring_program(drawings0[cp])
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
                metrics[region][chr(cp)]=rows
    print(json.dumps({"source":str(ttc.name),"source_cids":src_cids,"same_outline_recipes":132,"faces":metrics},ensure_ascii=False,indent=2))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("ttc",type=Path)
    parser.add_argument("released",type=Path)
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    main(args.ttc,args.released,args.out)

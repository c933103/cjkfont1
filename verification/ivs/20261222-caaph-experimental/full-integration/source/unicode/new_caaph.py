"""Experimental CAAPH drawing bank. Not production-qualified."""
import json
from functools import cache
from pathlib import Path
from struct import unpack_from
import subprocess
from fontTools.ttLib.tables._g_l_y_f import Glyph
from fontTools.pens.recordingPen import RecordingPen

SOURCE = Path(__file__).resolve().parents[1] / "glyphs/extended"
BANK = SOURCE / "caaph-preview"

@cache
def pairs():
    return {tuple(int(x,16) for x in k.split()):v["id"]
            for k,v in json.loads((BANK/"root-map.json").read_text()).items()}

@cache
def raw(family,axis):
    ids=sorted(set(pairs().values()))
    result=subprocess.run(["node",str(SOURCE/"strokes.cjs"),family,str(axis)],
        input=(" ".join(ids)+"\n").encode()+(BANK/"strokes.tsv").read_bytes(),
        stdout=subprocess.PIPE,check=True).stdout
    off=0;out={}
    for k in ids:
        size=unpack_from(">I",result,off)[0];off+=4
        out[k]=result[off:off+size];off+=size
    assert len(out)==109 and off==len(result)
    return out

def core_artwork(family,axis,core):
    drawn={}
    for key,id in pairs().items():
        if key[0] not in core:continue
        pen=RecordingPen()
        glyph=Glyph(raw(family,axis)[id])
        glyph.expand(None);glyph.draw(pen,None)
        drawn[id]=pen
    return drawn

def add_extension_assignments(order,forms,regions,codes):
    selected={}
    for key,id in sorted(pairs().items()):
        if key[0] not in codes:continue
        selected[key]=len(order)
        order.append(f"h{len(order)}");forms.append(id)
    return selected

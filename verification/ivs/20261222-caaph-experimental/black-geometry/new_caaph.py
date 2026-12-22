"""Experimental CAAPH drawing bank. Not production-qualified."""
import json
from functools import cache
from pathlib import Path
from struct import unpack_from
import subprocess
import os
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
    engine=SOURCE/"strokes.cjs"
    env=os.environ.copy()
    # Isolated Black proof only; do not adopt style in other CJK families.
    if family=="Sans" and axis==900:
        style=Path(__file__).parent/"caaph-style-provisional"
        engine=style/"strokes-oblique.cjs"
        roots=json.loads((BANK/"root-map.json").read_text())
        choices={x["key"]:x["path"][6] for x in json.loads((style/"constrained-style.json").read_text())["Sans"]["rows"]}
        row=next(x for x in json.loads((style/"calibration.json").read_text()) if x["family"]=="Sans" and x["weight"]==900)
        geometry={x["key"]:x["selected"] for x in json.loads((style/"oblique-selection.json").read_text())}
        overrides={}
        for k,v in roots.items():
            choice=geometry[k];oblique=isinstance(choice,str) and choice.startswith("O")
            g,shift=(int(choice[1:]),0) if oblique else (map(int,choice.split("-")) if isinstance(choice,str) else (choice,0))
            cal=row["candidates"][choices[k]]
            overrides[v["source"]]={"scale":cal["scale"],"densityPenalty":cal["densityPenalty"],"clearance":g,"shift":shift,"oblique":int(oblique)}
        env["NODE_PATH"]=str(SOURCE/"node_modules")
        env["CAAPH_OVERRIDES"]=json.dumps(overrides)
    result=subprocess.run(["node",str(engine),family,str(axis)],env=env,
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

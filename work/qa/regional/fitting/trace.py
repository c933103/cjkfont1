"""Trace enclosure warnings on the recovered 鼠 family to their native outlines."""

from pathlib import Path
import sys
import sqlite3
import zlib

import freetype as ft
import numpy as np
from measure import HERE, read, keyed, write
from local_drawing import Native, seams, WORK
from contrast import topology
from segments import paint
from assess_release import counter_signature

sys.path.insert(0, str(WORK / "nested-forms"))
from families import MOUSE, anchors
from clearance import groups


def mask(face, gid, indices, size):
    face.set_pixel_sizes(0, size)
    face.load_glyph(gid, ft.FT_LOAD_NO_HINTING | ft.FT_LOAD_NO_BITMAP)
    return paint(face.glyph.outline._FT_Outline, indices, size, (0, round(size * 0.12)))


def run(studies, db, out):
    results = []
    chart = {(r["edition"], r["target"]): r for r in read(out / "charts-SC.tsv")}
    with sqlite3.connect(db) as con:
        for edition in ("Sans-SC", "SansMono-SC", "Serif-SC"):
            rows = keyed(studies / edition / "recipes.tsv")
            targets = [
                r["target"]
                for r in read(out / "mouse.tsv")
                if r["edition"] == edition and r["target"] in rows
            ]
            if not targets:
                continue
            native = Native(*edition.split("-"))
            faces = [ft.Face(str(f)) for f in (studies / edition).glob("*.ttf")]
            for t in targets:
                cp = int(t[2:], 16)
                row = rows[t]
                assert row["structure"].startswith("⿰鼠") and row["method"] != "nested"
                for role in ("source1", "witness1"):
                    _, boxes, _ = seams(native.ft, int(row[role + "_gid"]), "⿰")
                    required = anchors(boxes, MOUSE)
                    assert required and required <= set(
                        map(int, row[role + "_indices"].split(","))
                    )
                face = next(f for f in faces if f.get_char_index(cp))
                face.set_var_design_coords([400])
                ref = chart[edition, t]
                pixels = con.execute(
                    "SELECT pixels FROM reference WHERE cp=? AND label=? AND chart=? AND page=?",
                    (cp, ref["source"], ref["chart"], int(ref["page"])),
                ).fetchone()[0]
                holes = counter_signature(
                    np.frombuffer(zlib.decompress(pixels), dtype=np.uint8).reshape(88, 88)
                )
                for size in (192, 384):
                    parts = []
                    for i, g in enumerate(groups(row)):
                        key = "source" + str(i + 1)
                        src = mask(
                            native.ft,
                            int(row[key + "_gid"]),
                            tuple(map(int, row[key + "_indices"].split(","))),
                            size,
                        )
                        dst = mask(face, face.get_char_index(cp), g, size)
                        parts.append((topology(src, size), topology(dst, size)))
                    whole = mask(
                        face,
                        face.get_char_index(cp),
                        tuple(range(sum(map(len, groups(row))))),
                        size,
                    )
                    results.append(
                        dict(
                            edition=edition,
                            target=t,
                            ppem=size,
                            left_source=parts[0][0],
                            left_built=parts[0][1],
                            right_source=parts[1][0],
                            right_built=parts[1][1],
                            combined=topology(whole, size),
                            chart_88=holes,
                        )
                    )
            native.font.close()
    write(out / "counters.tsv", results, False)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

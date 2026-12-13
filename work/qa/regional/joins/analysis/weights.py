"""Test internal topology against both original sources after compiling and interpolating."""

import sys
from pathlib import Path
from functools import lru_cache
import freetype as ft
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from joins import signature, Native, code, key, shape, LANG, paint
from clearance import WEIGHTS, groups
from charts_test import write


def describe(face, gid, ix):
    face.load_glyph(gid, ft.FT_LOAD_NO_BITMAP | ft.FT_LOAD_NO_HINTING)
    view = paint(face.glyph.outline._FT_Outline, ix, 200, (0, 24))
    sig, _ = signature(view)
    mask = view >= 128
    padded = np.pad(mask, 1)
    perimeter = sum(np.count_nonzero(np.diff(padded, axis=i)) for i in (0, 1))
    return sig, 2 * mask.sum() / perimeter


def audit(folder, output):
    n = Native(*folder.name.split("-"))
    rows = key(folder / "recipes.tsv")
    axis = n.axis
    points = sorted(
        {int(axis.minValue), int(axis.maxValue), 400, *WEIGHTS[n.edition[0]].values()}
    )
    weights = set(points) | {(x + y) / 2 for x, y in zip(points, points[1:])}

    @lru_cache(None)
    def reference(w, cp, ix):
        n.ft.set_var_design_coords([w])
        n.ft.set_pixel_sizes(0, 200)
        return describe(n.ft, shape(n.hb, cp, LANG[n.edition[1]]), ix)

    table = []
    for path in sorted(folder.glob("*.ttf")):
        face = ft.Face(str(path))
        for cp, gid in face.get_chars():
            if not gid:
                continue
            t = f"U+{cp:X}"
            r = rows.pop(t)
            i = int(r["side"])
            ix = groups(r)[i]
            a = tuple(map(int, r["first_indices"].split(",")))
            b = tuple(map(int, r["second_indices"].split(",")))
            different = []
            errors = []
            for w in sorted(weights):
                face.set_var_design_coords([w])
                face.set_pixel_sizes(0, 200)
                sig, val = describe(face, gid, ix)
                x, v = reference(w, code(r["source"]), a)
                y, u = reference(w, code(r["second"]), b)
                if sig not in (x, y):
                    different.append(f"{w:g}")
                errors.append(max(1, val / max(v, u), min(v, u) / val) - 1)
            table.append(
                dict(
                    edition=folder.name,
                    target=t,
                    samples=len(weights),
                    contact_outliers=",".join(different) or "-",
                    width_excess=round(float(max(errors)), 4),
                )
            )
    if rows:
        raise ValueError("Missing outlines")
    write(output / (folder.name + ".tsv"), table)
    n.font.close()


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))

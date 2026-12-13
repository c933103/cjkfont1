"""Compare component balance with both intact native hosts at weight 400."""

from functools import lru_cache
from pathlib import Path
import sys
import freetype as ft
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from neighbours import Native, code, key, write, LANG, shape
from clearance import groups
from segments import paint


def measures(m):
    m = m >= 128
    y, x = m.nonzero()
    a = m.sum()
    padded = np.pad(m, 1)
    perimeter = sum(np.count_nonzero(np.diff(padded, axis=i)) for i in (0, 1))
    return (
        2 * a / perimeter,
        np.array([np.ptp(x) + 1, np.ptp(y) + 1]),
        np.array([x.mean(), y.mean()]),
    )


def read(face, gid):
    face.set_pixel_sizes(0, 160)
    face.load_glyph(gid, ft.FT_LOAD_NO_HINTING | ft.FT_LOAD_NO_BITMAP)
    return face.glyph.outline._FT_Outline


def sides(outline, idx):
    return [measures(paint(outline, p, 160, (0, 19))) for p in idx]


def contrast(parts):
    a, b = parts
    return a[0] / b[0], a[1] - b[1], a[2] - b[2]


def score(parts, refs):
    ratio, size, pos = contrast(parts)
    lo, hi = sorted(r[0] for r in refs)

    def delta(value, i):
        return (
            float(
                np.max(
                    np.maximum(
                        0,
                        np.abs(value - (refs[0][i] + refs[1][i]) / 2)
                        - np.abs(refs[0][i] - refs[1][i]) / 2,
                    )
                )
            )
            / 160
        )

    return dict(
        weight_ratio_excess=round(float(max(1, lo / ratio, ratio / hi) - 1), 4),
        size_excess=round(delta(size, 1), 4),
        position_excess=round(delta(pos, 2), 4),
    )


def run(folder, dest):
    native = Native(*folder.name.split("-"))

    @lru_cache(None)
    def reference(gid, side, indices):
        out = read(native.ft, gid)
        other = tuple(i for i in range(out.n_contours) if i not in indices)
        return contrast(sides(out, [indices, other] if side == 0 else [other, indices]))

    rows = key(folder / "recipes.tsv")
    results = []
    for file in sorted(folder.glob("*.ttf")):
        face = ft.Face(str(file))
        face.set_var_design_coords([400])
        for cp, gid in face.get_chars():
            if not gid:
                continue
            target = f"U+{cp:X}"
            row = rows.pop(target)
            parts = sides(read(face, gid), groups(row))
            refs = []
            for i, k in enumerate(("source1", "source2")):
                src = int(row[k + "_gid"])
                if shape(native.hb, code(row[k]), LANG[native.edition[1]]) != src:
                    raise ValueError("source mismatch")
                refs.append(reference(src, i, tuple(map(int, row[k + "_indices"].split(",")))))
            results.append(dict(edition=folder.name, target=target, **score(parts, refs)))
    if rows:
        raise ValueError("missing mappings")
    native.font.close()
    write(dest / (folder.name + ".tsv"), results)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

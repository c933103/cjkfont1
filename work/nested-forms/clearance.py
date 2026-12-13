"""Measure actual component clearance after variable TrueType interpolation."""

import csv
from pathlib import Path
import sys
import freetype as ft

import nesting
from compose import silhouette, WEIGHTS, GRID


def separate(groups):
    occupied = 0
    for image in groups:
        if not image or occupied & image:
            return False
        halo = image | image << 1 | image >> 1
        occupied |= halo | halo << GRID | halo >> GRID
    return True


def groups(row):
    ranges = []
    offset = 0
    for slot in (1, 2, 3):
        key = row[f"source{slot}_indices"]
        if key != "-":
            stop = offset + len(key.split(","))
            ranges.append(tuple(range(offset, stop)))
            offset = stop
    return ranges


def check(folder, *, all_rows=False):
    style = folder.name.split("-")[0]
    with (folder / "recipes.tsv").open() as f:
        rows = {
            int(r["target"][2:], 16): groups(r)
            for r in csv.DictReader(f, delimiter="\t")
            if all_rows or r["fitting"] != "baseline"
        }
    remaining = set(rows)
    failed = {}
    trials = 0
    for file in sorted(folder.glob("*.ttf")):
        face = ft.Face(str(file))
        wanted = {cp: gid for cp, gid in face.get_chars() if gid and cp in rows}
        if not remaining.issuperset(wanted):
            raise ValueError("Duplicate adaptive target")
        remaining.difference_update(wanted)
        axis = face.get_variation_info().axes[0]
        weights = sorted({int(axis.minimum), int(axis.maximum), *WEIGHTS[style].values()})
        samples = set(weights) | {(a + b) / 2 for a, b in zip(weights, weights[1:])}
        for weight in sorted(samples):
            face.set_var_design_coords([weight])
            face.set_pixel_sizes(0, 200)
            for cp, gid in wanted.items():
                face.load_glyph(gid, ft.FT_LOAD_NO_HINTING | ft.FT_LOAD_NO_BITMAP)
                outline = face.glyph.outline._FT_Outline
                if rows[cp][-1][-1] + 1 != outline.n_contours:
                    raise ValueError("Recipe contour count changed")
                if not separate(silhouette(outline, g) for g in rows[cp]):
                    failed.setdefault(cp, []).append(weight)
                trials += 1
    if remaining:
        raise ValueError("Uncompiled adaptive targets")
    print(
        folder.name, "adaptive", len(rows), "trials", trials, "flagged", len(failed), flush=True
    )
    return failed


if __name__ == "__main__":
    for name in sys.argv[1:]:
        print(check(Path(name)))

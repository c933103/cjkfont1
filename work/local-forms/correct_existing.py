"""Compare earlier regional OTFs, locally reconstructed forms and isolated chart glyphs at native resolution."""

import argparse
import io
from pathlib import Path

import freetype as ft
import numpy as np
import pymupdf
from scipy.ndimage import label

from export import export, read
from review import source_region
from chart import source_cells
from assess_release import write_rows
from evidence import checked

HERE = Path(__file__).resolve().parent


def find_glyph(files, cp):
    for path in files:
        face = ft.Face(str(path))
        gid = face.get_char_index(cp)
        if gid:
            return face, gid
    raise ValueError(f"No glyph for U+{cp:X}")


def chart_glyph(inputs, row, cp):
    name = row["chart"] + ".pdf"
    pins = dict(
        v.split()[::-1]
        for v in (HERE.parent / "hk-growth/references.sha256").read_text().splitlines()
    )
    checked(inputs / name, pins[name])
    with pymupdf.open(inputs / name) as doc:
        page = doc[int(row["page"]) - 1]
        ((fontname, gid),) = [
            (fn, g)
            for c, src, fn, g in source_cells(page, embedded=True)
            if c == cp and src == row["comparison"]
        ]
        (xref,) = {r[0] for r in page.get_fonts() if r[3].split("+")[-1] == fontname}
        return ft.Face(io.BytesIO(doc.extract_font(xref)[-1])), gid


def counters(glyph, size):
    face, gid = glyph
    face.set_pixel_sizes(0, size)
    face.load_glyph(gid, ft.FT_LOAD_RENDER | ft.FT_LOAD_NO_HINTING | ft.FT_LOAD_NO_BITMAP)
    bm = face.glyph.bitmap
    pixels = np.asarray(bm.buffer, dtype="uint8").reshape(bm.rows, bm.pitch)[:, : bm.width]
    counts = set()
    for threshold in (96, 128, 160):
        groups, _ = label(np.pad(pixels < threshold, 1, constant_values=True))
        areas = np.bincount(groups.ravel())[2:]
        counts.add(int((areas >= 6 * (size / 96) ** 2).sum()))
    return counts


def inspect(inputs, study, previous, style, region, out, android):
    def edition(rows):
        return [r for r in rows if (r["style"], r["region"]) == (style, region)]

    expected = {r["target"]: r for r in edition(read(HERE / "repairs.tsv"))}
    checked_targets = set()
    rows = []
    for flag in edition(read(HERE / "EXISTING-DISAGREEMENTS.tsv")):
        target = flag["target"]
        cp = int(target[2:], 16)
        if source_region(flag["comparison"]) != region:
            raise ValueError("Different destination source")
        old = find_glyph(sorted(previous.glob(f"CJKFont1{style}{region}Part*-Regular.otf")), cp)
        new = find_glyph(sorted(study.glob("*.ttf")), cp)
        new[0].set_var_design_coords([400])
        ref = chart_glyph(inputs, flag, cp)
        expected_holes = {int(flag["enclosures"])}
        persistent = True
        for ppem in (96, 192, 384):
            a, b, c = (counters(g, ppem) for g in (old, new, ref))
            persistent &= a.isdisjoint(expected_holes) and b == c == expected_holes
            rows.append(
                dict(
                    target=target,
                    style=style,
                    region=region,
                    source=flag["comparison"],
                    size=ppem,
                    previous=" ".join(map(str, sorted(a))),
                    reconstructed=" ".join(map(str, sorted(b))),
                    chart=" ".join(map(str, sorted(c))),
                )
            )
        if not persistent:
            continue
        if target not in expected or expected[target]["comparison"] != flag["comparison"]:
            raise ValueError(f"Unreviewed stable disagreement for {target}")
        # Check the reconstructed reference feature throughout the variable axis.
        face = new[0]
        axis = face.get_variation_info().axes[0]
        for weight in range(int(axis.minimum), int(axis.maximum) + 1, 25):
            face.set_var_design_coords([weight])
            if counters(new, 384) != expected_holes:
                raise ValueError(f"{target} changes topology at weight {weight}")
        checked_targets.add(target)
    if checked_targets != expected.keys():
        raise ValueError("Review decisions disagree with the direct source or released baseline")
    out.mkdir(parents=True, exist_ok=True)
    write_rows(out / "counter-checks.tsv", rows)
    if checked_targets:
        export(inputs, study, out, style, region, android, verified_repairs=checked_targets)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("inputs", "study", "previous", "out"):
        parser.add_argument(field, type=Path)
    parser.add_argument("style", choices=["Sans", "SansMono"])
    parser.add_argument("region", choices=["JP", "SC", "TC"])
    parser.add_argument("--android", action="store_true")
    inspect(**vars(parser.parse_args()))

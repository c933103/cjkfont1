"""Check identifying enclosed spaces on each side of decomposable released Regular outline glyphs."""

import argparse
import csv
import io
import json
import re
import tarfile
from pathlib import Path
from collections import defaultdict
import freetype as ft
import numpy as np
from scipy import ndimage
from check_glyph_identity import ROOT, REGIONS, read_tsv

# A deliberately narrow rule for separated modern printed components.
# The table describes topology. It cannot distinguish components in the same class.
HOLES = {
    **dict.fromkeys("十土士木本未末上下工一二三人入八丁卜山王大千干于寸冫氵扌亻犭忄禾才牛牜", 0),
    "口": 1,
    "日": 2,
    "目": 3,
    "田": 4,
    "由": 4,
    "甲": 4,
    "申": 4,
}


def count_sides(face, cp, vertical, cut, ppem):
    face.set_pixel_sizes(0, ppem)
    face.load_char(cp, ft.FT_LOAD_RENDER | ft.FT_LOAD_NO_HINTING | ft.FT_LOAD_NO_BITMAP)
    g = face.glyph
    b = g.bitmap
    raw = np.frombuffer(bytes(b.buffer), dtype="uint8").reshape(b.rows, b.pitch)[:, : b.width]
    area = np.pad(raw < 128, 1, constant_values=True)
    groups, num = ndimage.label(area)
    outside = groups[0, 0]
    counts = [0, 0]
    for group in range(1, num + 1):
        if group == outside:
            continue
        y, x = ndimage.center_of_mass(area, groups, group)
        # x,y include one padding pixel and pixel-centre offset.
        pos = (g.bitmap_top - (y - 0.5) if vertical else g.bitmap_left + (x - 0.5)) * 1000 / ppem
        second = pos < cut if vertical else pos >= cut
        counts[int(second)] += 1
    return tuple(counts)


def run(archives, out):
    recipes = read_tsv(ROOT / "work/noto-regions/recipes.tsv")
    out.mkdir(parents=True, exist_ok=True)
    checked = set()
    needs_review = []
    audit = []
    for style in ("Sans", "Serif", "SansMono"):
        by_part = defaultdict(list)
        for r in recipes:
            components = r["components"]
            if not all(c in HOLES for c in components) or not any(HOLES[c] for c in components):
                continue
            cp = int(r["target"], 16)
            for i, reg in enumerate(REGIONS):
                if int(r[style], 16) & (1 << i):
                    by_part[reg, 3 + cp // 8192].append(r)
        visited = set()
        with tarfile.open(archives / f"CJKFont1-0.103-{style}-Regular.tar.xz", "r|xz") as ar:
            for item in ar:
                m = re.fullmatch(r"OTF/(JP|KR|SC|TC|HK)/[^/]*Part(\d+)-Regular\.otf", item.name)
                if not m:
                    continue
                key = m[1], int(m[2])
                rows = by_part.get(key)
                if not rows:
                    continue
                if key in visited:
                    raise ValueError(f"Duplicate part: {key}")
                visited.add(key)
                face = ft.Face(io.BytesIO(ar.extractfile(item).read()))
                for r in rows:
                    cp = int(r["target"], 16)
                    expected = tuple(HOLES[c] for c in r["components"])
                    if not face.get_char_index(cp):
                        raise ValueError(f"Missing {r['target']} in {item.name}")
                    a, b = [tuple(map(int, r[k].split())) for k in ("first_box", "second_box")]
                    vertical = r["axis"] == "⿱"
                    cut = (a[1] + b[3]) / 2 if vertical else (a[2] + b[0]) / 2
                    seen = [count_sides(face, cp, vertical, cut, ppem) for ppem in (192, 384)]
                    checked.add(cp)
                    entry = (
                        style,
                        key[0],
                        f"U+{cp:04X}",
                        r["axis"] + r["components"],
                        *expected,
                        *seen[0],
                        *seen[1],
                    )
                    audit.append(entry)
                    if any(value != expected for value in seen):
                        needs_review.append(entry)
        if visited != set(by_part):
            raise ValueError(f"{style} has missing parts")
    fields = (
        "family",
        "region",
        "codepoint",
        "structure",
        "expected_first",
        "expected_second",
        "first_192",
        "second_192",
        "first_384",
        "second_384",
    )
    for name, rows in (
        ("outline-counter-audit", audit),
        ("outline-counter-findings", needs_review),
    ):
        with (out / (name + ".tsv")).open("w") as f:
            w = csv.writer(f, delimiter="\t", lineterminator="\n")
            w.writerow(fields)
            w.writerows(rows)
    stats = dict(
        distinct_characters=len(checked),
        regional_regular_instances=len(audit),
        rendered_instances=2 * len(audit),
        flagged_instances=len(needs_review),
    )
    (out / "outline-counters.json").write_text(json.dumps(stats, indent=2) + "\n")
    print(stats)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archives", type=Path)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    run(a.archives, a.out)

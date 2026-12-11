"""Measure identity and Hong Kong evidence on the exact released character map."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

import freetype as ft
import numpy as np
from scipy.ndimage import distance_transform_edt, label
from evidence import (
    HERE,
    ROOT,
    N,
    ASC,
    BABEL,
    PRIMARY,
    SECONDARY,
    SongTable,
    accord,
    bitmap,
    checked,
    contour_cut,
    descriptor,
    divisions,
    ids,
)


def tsv(path):
    with path.open() as f:
        return list(csv.DictReader(f, delimiter="\t"))


def write_rows(path, rows):
    with path.open("w") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def counter_signature(im):
    blocks, n = label(np.pad(im < 128, 1, constant_values=True))
    counts = np.bincount(blocks.ravel())
    return sum(size >= 6 for size in counts[2:])


def distance(a, b):
    ink = a >= 112
    other = b >= 112
    if not ink.any() or not other.any():
        return 99.0
    return float(
        max(distance_transform_edt(~ink)[other].mean(), distance_transform_edt(~other)[ink].mean())
    )


def match_local(table, source, cp, side, cut, vertical):
    if cp not in table.entries:
        return "", None
    im = bitmap(source, cp)
    local = table.image(cp)
    choices = []
    a = list(divisions(im.T if vertical else im))
    b = list(divisions(local.T if vertical else local))
    for p in a:
        if abs(contour_cut(p[0], vertical) - cut) > 75:
            continue
        for q in b:
            if abs(p[0] - q[0]) <= 7:
                choices.append(accord(p[side + 1], q[side + 1]))
    return table.entries[cp][2], round(max(choices), 4) if choices else None


def audit(inputs, paths, out, extra):
    primary = ids(inputs / "IDS.TXT", PRIMARY, True)
    secondary = ids(inputs / "cjkvi-ids.txt", SECONDARY, False)
    checked(inputs / "BabelStoneHan.ttf", BABEL)
    ref = ft.Face(str(inputs / "BabelStoneHan.ttf"))
    hk = SongTable(inputs / "ReferenceGlyphs.pdf")
    source = ft.Face(str(ROOT / "Serif/OTC/NotoSerifCJK-Regular.ttc"), index=4)
    earlier = tsv(HERE.parent / "coverage/hk-serif.tsv")
    recent = tsv(HERE.parent / "noto-regions/recipes.tsv")
    data = {}
    for r in recent:
        if int(r["Serif"], 16) & 16:
            data[int(r["target"], 16)] = ("v0.103", r)
    for r in earlier:
        data[int(r["target"], 16)] = (
            "v0.102",
            dict(
                r,
                axis="⿰",
                first=r["left_donor"],
                second=r["right_donor"],
                first_cut=r["left_cut"],
                second_cut=r["right_cut"],
            ),
        )
    if extra:
        for r in tsv(extra):
            cp = int(r["target"], 16)
            if cp in data:
                raise ValueError(f"Already mapped: {cp:X}")
            data[cp] = ("new", r)
    faces = {}
    for path in paths:
        face = ft.Face(str(path))
        for cp, gid in face.get_chars():
            if cp in data and gid:
                if cp in faces:
                    raise ValueError(f"Duplicate {cp:X}")
                faces[cp] = face
    if set(faces) != set(data):
        raise ValueError("Incomplete production maps")
    from functools import lru_cache

    @lru_cache(maxsize=30000)
    def donor(cp, side, cut, v):
        return match_local(hk, source, cp, side, cut, v)

    # Deliberately related alternatives. Each has the same layout and one same-position component.
    # The score is ranking evidence within this declared comparison set.
    from collections import defaultdict
    from PIL import Image

    peers = defaultdict(list)
    idx = {}
    reduced = []
    refimages = {}
    for cp, (_, r) in data.items():
        if not ref.get_char_index(cp):
            continue
        im = bitmap(ref, cp)
        refimages[cp] = im
        idx[cp] = len(reduced)
        reduced.append(
            np.asarray(
                Image.fromarray(im).resize((24, 24), Image.Resampling.BOX), dtype=np.float32
            ).ravel()
            / 255
        )
        for side, c in enumerate(r["components"]):
            peers[r["axis"], side, c].append(cp)
    reduced = np.stack(reduced)
    result = []
    for cp, (batch, r) in sorted(data.items()):
        im = bitmap(faces[cp], cp)
        v = r["axis"] == "⿱"
        ids0 = r["axis"] + r["components"]
        ws = refimages.get(cp)
        margins = []
        nearest = ""
        count = 0
        if ws is not None:
            base_distance = distance(im, ws)
            pool = set(peers[r["axis"], 0, r["components"][0]]) | set(
                peers[r["axis"], 1, r["components"][1]]
            )
            pool.discard(cp)
            count = len(pool)
            if pool:
                options = sorted(pool)
                pos = np.array([idx[k] for k in options])
                small = (
                    np.asarray(
                        Image.fromarray(im).resize((24, 24), Image.Resampling.BOX), dtype=np.float32
                    ).ravel()
                    / 255
                )
                rank = np.argsort(np.mean((reduced[pos] - small) ** 2, axis=1))[:4]
                closest, other = min(
                    (distance(im, refimages[options[i]]), options[i]) for i in rank
                )
                margins = [round(closest - base_distance, 3)]
                nearest = f"{other:X}"
        pages = []
        scores = []
        for i, key in enumerate(("first", "second")):
            page, score = donor(int(r[key], 16), i, int(r[key + "_cut"]), v)
            pages.append(page)
            scores.append(score)
        result.append(
            dict(
                batch=batch,
                target=f"U+{cp:04X}",
                ids=ids0,
                primary=ids0 in primary.get(cp, set()),
                secondary=ids0 in secondary.get(cp, set()),
                whole_distance_px=round(base_distance, 3) if ws is not None else "",
                counters_font=counter_signature(im),
                counters_witness=counter_signature(ws) if ws is not None else "",
                related_candidates=count,
                closest_tested=nearest,
                margin_px=margins[0] if margins else "",
                first_donor=r["first"],
                first_song_page=pages[0],
                first_component_match=scores[0],
                second_donor=r["second"],
                second_song_page=pages[1],
                second_component_match=scores[1],
                target_song_page=hk.entries.get(cp, ("", "", ""))[2],
            )
        )
    write_rows(out, result)
    for batch in sorted({r["batch"] for r in result}):
        rows = [r for r in result if r["batch"] == batch]
        print(
            batch,
            len(rows),
            dict(
                secondary=sum(r["secondary"] for r in rows),
                counters_agree=sum(r["counters_font"] == r["counters_witness"] for r in rows),
                has_peer=sum(r["margin_px"] != "" for r in rows),
                favours_target=sum(r["margin_px"] != "" and r["margin_px"] > 0 for r in rows),
                both_local=sum(
                    all(
                        (r[k] or 0) >= 0.94
                        for k in ["first_component_match", "second_component_match"]
                    )
                    for r in rows
                ),
                directly_charted=sum(bool(r["target_song_page"]) for r in rows),
            ),
            flush=True,
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("inputs", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("fonts", type=Path, nargs="+")
    p.add_argument("--new-recipes", type=Path)
    a = p.parse_args()
    audit(a.inputs, a.fonts, a.out, a.new_recipes)

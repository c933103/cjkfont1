"""Find independent Hong Kong Song examples of the same component in the same position."""

import argparse
from collections import defaultdict
from pathlib import Path

import freetype as ft
from assess_release import tsv, write_rows
from evidence import N, ASC, SECONDARY, SongTable, bitmap, descriptor, divisions, ids, structures
from legacy_components import example_score


def audit(inputs, recipes, fonts, report):
    rows = tsv(recipes)
    table = SongTable(inputs / "ReferenceGlyphs.pdf")
    primary = structures(inputs / "IDS.TXT")
    secondary = ids(inputs / "cjkvi-ids.txt", SECONDARY, False)
    wanted = {(r["axis"], i, c) for r in rows for i, c in enumerate(r["components"])}
    examples = defaultdict(list)
    for host in sorted(table.entries.keys() & primary.keys()):
        axis, *parts = primary[host]
        if axis + "".join(parts) not in secondary.get(host, set()):
            continue
        roles = [(i, c) for i, c in enumerate(parts) if (axis, i, c) in wanted]
        if not roles:
            continue
        im = table.image(host)
        options = list(divisions(im.T if axis == "⿱" else im))
        for side, c in roles:
            for cut, a, b in options:
                examples[axis, side, c].append((host, table.entries[host][2], (a, b)[side]))
    faces = {}
    for path in fonts:
        face = ft.Face(str(path))
        for cp, gid in face.get_chars():
            if gid:
                faces[cp] = face
    result = []
    for r in rows:
        cp = int(r["target"], 16)
        axis = r["axis"]
        a, b = [list(map(int, r[k + "_box"].split())) for k in ("first", "second")]
        im = bitmap(faces[cp], cp)
        if axis == "⿱":
            im = im.T
            split = round(ASC - (a[1] + b[3]) * N / 2000)
        else:
            split = round((a[2] + b[0]) * N / 2000)
        row = {"target": "U+" + r["target"], "ids": axis + r["components"]}
        for i, (c, zone) in enumerate(zip(r["components"], (im[:, :split], im[:, split:]))):
            piece = descriptor(zone)
            excluded = {cp, int(r[("first", "second")[i]], 16)}
            best = {}
            for host, page, candidate in examples[axis, i, c]:
                if host in excluded:
                    continue
                score = example_score(piece, candidate)
                if score >= 0.94 and score > best.get(host, (0,))[0]:
                    best[host] = (score, page)
            hits = sorted(((s, h, p) for h, (s, p) in best.items()), reverse=True)
            row["examples" + str(i + 1)] = len(hits)
            row["hosts_and_pages" + str(i + 1)] = " ".join(f"U+{h:X}@{p}" for _, h, p in hits[:3])
        result.append(row)
    write_rows(report, result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("inputs", type=Path)
    p.add_argument("recipes", type=Path)
    p.add_argument("report", type=Path)
    p.add_argument("fonts", type=Path, nargs="+")
    a = p.parse_args()
    audit(a.inputs, a.recipes, a.fonts, a.report)

"""Test both components of the 92 older HK drawings against separate Song-table exemplars."""

from collections import defaultdict
from pathlib import Path
import sys
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.boundsPen import BoundsPen
import freetype as ft
import numpy as np
from evidence import (
    HERE,
    ROOT,
    N,
    SECONDARY,
    SongTable,
    accord,
    bitmap,
    descriptor,
    divisions,
    ids,
    structures,
)
from assess_release import tsv, write_rows, counter_signature


def exterior_ends(glyph):
    path = RecordingPen()
    glyph.draw(path)
    result = []
    for op, args in path.value:
        if op == "moveTo":
            pen = BoundsPen(None)
        getattr(pen, op)(*args)
        if op == "closePath":
            result.append(pen.bounds)
    return result


def example_score(a, b):
    if counter_signature(a[1].astype(np.uint8) * 255) != counter_signature(
        b[1].astype(np.uint8) * 255
    ):
        return 0
    return accord(a, b)


def run(inputs, base, path):
    table = SongTable(inputs / "ReferenceGlyphs.pdf")
    orig = ROOT / "Serif/OTC/NotoSerifCJK-Regular.ttc"
    src = TTFont(orig, fontNumber=4)
    glyph = src.getGlyphSet()
    cmap = src.getBestCmap()
    primary = structures(inputs / "IDS.TXT")
    secondary = ids(inputs / "cjkvi-ids.txt", SECONDARY, False)
    rows = tsv(HERE.parent / "coverage/hk-serif.tsv")
    needed = {(i, c) for r in rows for i, c in enumerate(r["components"])}
    examples = defaultdict(list)
    for cp in sorted(table.entries.keys() & primary.keys()):
        axis, *parts = primary[cp]
        if axis != "⿰" or axis + "".join(parts) not in secondary.get(cp, set()):
            continue
        roles = [(i, c) for i, c in enumerate(parts) if (i, c) in needed]
        if not roles:
            continue
        opts = list(divisions(table.image(cp)))
        # Prefer the widest actual component gap, then consider well-separated ink groups.
        for i, c in roles:
            for cut, a, b in opts:
                examples[i, c].append((cp, table.entries[cp][2], cut, (a, b)[i]))
    face = ft.Face(str(base))
    report = []
    for r in rows:
        cp = int(r["target"], 16)
        edges = []
        for i, k in enumerate(("left", "right")):
            donor = int(r[k + "_donor"], 16)
            cut = int(r[k + "_cut"])
            dx = int(r[k + "_dx"])
            boxes = exterior_ends(glyph[cmap[donor]])
            if i == 0:
                edges.append(max(b[2] for b in boxes if b[2] <= cut) + dx)
            else:
                edges.append(min(b[0] for b in boxes if b[0] >= cut) + dx)
        assert edges[0] < edges[1]
        split = round((sum(edges) / 2) * N / 1000)
        im = bitmap(face, cp)
        proof = {}
        for i, (c, zone) in enumerate(zip(r["components"], (im[:, :split], im[:, split:]))):
            item = descriptor(zone)
            best = {}
            for host, page, cut, ref in examples[i, c]:
                score = example_score(item, ref)
                if score > best.get(host, (0,))[0]:
                    best[host] = (score, page)
            found = sorted(
                [(s, host, page) for host, (s, page) in best.items() if s >= 0.94], reverse=True
            )
            proof.update(
                {
                    k + str(i + 1): v
                    for k, v in {
                        "component": c,
                        "examples": len(found),
                        "best": round(found[0][0], 4) if found else "",
                        "hosts_and_pages": " ".join(f"U+{h:X}@{p}" for _, h, p in found[:3]),
                    }.items()
                }
            )
        report.append(dict(target="U+" + r["target"], **proof))
    write_rows(path, report)
    print(
        "At least two positional Song exemplars on both sides:",
        sum(min(x["examples1"], x["examples2"]) >= 2 for x in report),
        "of",
        len(report),
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

"""Check the published HK native BDF designs against independent, size-specific component cells."""

import argparse
import csv
import json
import sys
from collections import defaultdict
from statistics import median, mean
from math import log2
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "work/coverage"))
from pixel import designs


def read_bdf(data, size):
    glyphs = {}
    text = data.decode().splitlines()
    cp = None
    for i, line in enumerate(text):
        if line.startswith("ENCODING "):
            cp = int(line.split()[1])
        elif line.startswith("DWIDTH ") and line != f"DWIDTH {size} 0":
            raise ValueError(line)
        elif line.startswith("BBX ") and line != f"BBX {size} {size} 0 -1":
            raise ValueError(line)
        elif line == "BITMAP":
            if cp is None or cp in glyphs or text[i + size + 1] != "ENDCHAR":
                raise ValueError("Invalid BDF record")
            glyphs[cp] = tuple(
                "".join(f"{b:08b}" for b in bytes.fromhex(row))[:size]
                .replace("1", "#")
                .replace("0", ".")
                for row in text[i + 1 : i + 1 + size]
            )
            cp = None
    return glyphs


def pair_measurements(cells, split):
    sides = [
        {
            (x, y)
            for y, row in enumerate(cells)
            for x, c in enumerate(row)
            if c == "#" and (x < split) == left
        }
        for left in (True, False)
    ]
    if not all(sides):
        raise ValueError("Empty native component")

    def geometry(ink):
        xs, ys = zip(*ink)
        perimeter = sum(
            (x + dx, y + dy) not in ink
            for x, y in ink
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
        )
        return (
            2 * len(ink) / perimeter,
            max(xs) - min(xs) + 1,
            max(ys) - min(ys) + 1,
            mean(xs),
            mean(ys),
        )

    first, second = map(geometry, sides)
    gaps = []
    for y in range(len(cells)):
        a = [x for x, k in sides[0] if k == y]
        b = [x for x, k in sides[1] if k == y]
        if a and b:
            gaps.append(min(b) - max(a) - 1)
    return {
        "stroke_weight_log2_ratio": log2(first[0] / second[0]),
        "width_difference_cells": first[1] - second[1],
        "height_difference_cells": first[2] - second[2],
        "relative_ink_x_cells": second[3] - first[3],
        "relative_ink_y_cells": second[4] - first[4],
        "median_gap_cells": median(gaps) if gaps else len(cells),
    }


def pixel_outliers(samples, size):
    # Each actual pair is compared with other combinations on the same designed
    # grid. Exclude the target from both peer groups. Report thin evidence.
    peers = defaultdict(list)
    for cp, (left, right, values) in samples.items():
        peers["left", left].append(cp)
        peers["right", right].append(cp)
    findings = []
    insufficient = set()
    for cp, (left, right, values) in samples.items():
        others = [
            [k for k in peers[role, part] if k != cp]
            for role, part in (("left", left), ("right", right))
        ]
        if min(map(len, others)) < 5:
            insufficient.add(cp)
            continue
        for metric, value in values.items():
            sides = []
            for group in others:
                data = [samples[k][2][metric] for k in group]
                centre = median(data)
                floor = log2(1.25) if metric == "stroke_weight_log2_ratio" else 1.0
                tolerance = max(floor, 3 * 1.4826 * median(abs(x - centre) for x in data))
                sides.append((value - centre) / tolerance)
            if min(sides) > 1 or max(sides) < -1:
                findings.append(
                    (size, f"U+{cp:04X}", left, right, metric, round(value, 4), *map(len, others))
                )
    return findings, insufficient


def check(archive, out, components=ROOT/"work/coverage/pixel-components.txt"):
    with (ROOT / "work/coverage/pixel-hk.tsv").open() as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    result = {}
    all_findings = []
    measured = []
    with ZipFile(archive) as bundle:
        for size, parts in designs(components).items():
            actual = {}
            for n in bundle.namelist():
                if n.startswith(f"{size}px/HK/") and n.endswith(".bdf"):
                    group = read_bdf(bundle.read(n), size)
                    if group.keys() & actual.keys():
                        raise ValueError("Duplicate BDF character")
                    actual.update(group)
            standalone = {ord(k[-1]): v for k, v in parts.items() if k.startswith("F ")}
            for block in (
                (ROOT / f"work/formats/grids/HK-{size}.txt").read_text().strip().split("\n\n")
            ):
                ch, *grid = block.splitlines()
                standalone[ord(ch)] = tuple(grid)
            expected = set(standalone)
            samples = {}
            for r in rows:
                cp = int(r["target"], 16)
                expected.add(cp)
                cells = actual[cp]
                split = size // 2 - 1
                samples[cp] = (r["left"], r["right"], pair_measurements(cells, split))
                if (
                    tuple(row[:split] for row in cells) != parts["L " + r["left"]]
                    or any(row[split] != "." for row in cells)
                    or tuple(row[split + 1 :] for row in cells) != parts["R " + r["right"]]
                ):
                    raise ValueError(f"Component ink or placement differs at {size}px U+{cp:04X}")
            if set(actual) != expected or any(
                actual[cp] != shape for cp, shape in standalone.items()
            ):
                raise ValueError(f"{size}px whole-glyph mismatch")
            if len(set(actual.values())) != len(actual):
                raise ValueError(f"{size}px indistinguishable grid")
            findings, thin = pixel_outliers(samples, size)
            all_findings.extend(findings)
            for cp, (left, right, values) in samples.items():
                measured.append(
                    dict(
                        size=size,
                        target=f"U+{cp:04X}",
                        left=left,
                        right=right,
                        context="insufficient peers" if cp in thin else "compared",
                        **{k: round(v, 4) for k, v in values.items()},
                    )
                )
            result[size] = {
                "optical_outlier_glyphs": len({line[1] for line in findings}),
                "insufficient_peer_groups": len(thin),
                "composed": len(rows),
                "standalone": len(standalone),
                "total": len(actual),
            }
    with (out / "pixel-context-findings.tsv").open("w") as stream:
        w = csv.writer(stream, delimiter="\t", lineterminator="\n")
        w.writerow(
            (
                "size",
                "target",
                "left",
                "right",
                "measure",
                "value",
                "left_role_peers",
                "right_role_peers",
            )
        )
        w.writerows(all_findings)
    with (out / "pixel-measurements.tsv").open("w") as stream:
        w = csv.DictWriter(stream, measured[0].keys(), delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(measured)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--components",type=Path,default=ROOT/"work/coverage/pixel-components.txt",help="Use the component source from the corresponding release tag")
    a = p.parse_args()
    s = json.dumps(check(a.archive, a.out.parent, a.components), indent=2)
    a.out.write_text(s + "\n")
    print(s)

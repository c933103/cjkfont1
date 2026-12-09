"""Check every assembled v0.103 growth drawing against its component donors and independent layout boxes."""

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from contextlib import ExitStack
from pathlib import Path
import numpy as np
import pathops
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "work/noto-regions"))
from artwork import Master, REGIONS, STYLES, WEIGHTS, factor, mappings, unpack_box

# The witness boxes were measured on a 96 px grid. Thresholds trigger review.
BOX_NOISE = 2 * 1000 / 96
SIZE_FRACTION = 0.10
WEIGHT_FRACTION = 0.12
PAIR_WEIGHT_FRACTION = 0.15
# Rounded source and destination control points can differ by a few design units.
LOCAL_RESIDUAL = 4.0


class Topology:
    """Flatten quadratic contours at fixed parameters for ink width and optical-centre measurements."""

    def __init__(self, ends, flags):
        self.ends = tuple(ends)
        self.flags = np.array(flags, dtype="B") & 1
        indices = []
        coeff = []
        following = []
        first = 0
        for last in self.ends:
            start = len(indices)
            for i in range(first, last + 1):
                if self.flags[i]:
                    indices.append((i, i, i))
                    coeff.append((0, 1, 0))
                    continue
                p = i - 1 if i > first else last
                n = i + 1 if i < last else first
                # For consecutive off-curve points TrueType inserts the average as an on-curve point.
                for t in (0, 0.25, 0.5, 0.75, 1):
                    a = (1 - t) ** 2 * (1 if self.flags[p] else 0.5)
                    c = t * t * (1 if self.flags[n] else 0.5)
                    indices.append((p, i, n))
                    coeff.append((a, 1 - a - c, c))
            following.extend([*range(start + 1, len(indices)), start])
            first = last + 1
        self.indices = np.asarray(indices)
        self.coeff = np.asarray(coeff)
        self.following = np.asarray(following)

    def measure(self, xy):
        points = np.einsum("ijk,ij->ik", xy[self.indices], self.coeff)
        nxt = points[self.following]
        cross = points[:, 0] * nxt[:, 1] - points[:, 1] * nxt[:, 0]
        twice = cross.sum()
        length = np.hypot(*(nxt - points).T).sum()
        if abs(twice) < 1 or length == 0:
            raise ValueError("Empty component ink")
        lo = points.min(axis=0)
        hi = points.max(axis=0)
        centroid = ((points + nxt) * cross[:, None]).sum(axis=0) / (3 * twice)
        return np.r_[lo, hi], abs(twice) / length, centroid

    def path(self, xy):
        g = Glyph()
        g.numberOfContours = len(self.ends)
        g.coordinates = GlyphCoordinates(xy)
        g.endPtsOfContours = self.ends
        g.flags = self.flags
        path = pathops.Path()
        g.draw(path.getPen(), None)
        return path


def extent(b):
    return b[2:] - b[:2]


def centre(b):
    return (b[2:] + b[:2]) * 0.5


def check(sides, native, actual, regular_boxes, witness, axis):
    measured = [top.measure(a) for top, a in zip(sides, actual)]
    reference = [top.measure(n) for top, n in zip(sides, native)]
    boxes = [v[0] for v in measured]
    # Preserve natural expansion and centre movement of these exact donor contours at this weight.
    goals = [w + m[0] - b for w, m, b in zip(witness, reference, regular_boxes)]
    warnings = {}
    weight_ratios = []
    optical_errors = []
    for i, (a, n, (b, ink, c), (src, source_ink, source_c), goal) in enumerate(
        zip(actual, native, measured, reference, goals)
    ):
        side = ("first", "second")[i]
        weight_ratios.append(ink / source_ink)
        weight_error = abs(ink / source_ink - 1)
        if weight_error > WEIGHT_FRACTION:
            warnings[side + "_stroke_weight"] = weight_error
        for j, k in enumerate(("width", "height")):
            error = abs(extent(b)[j] - extent(goal)[j])
            if error > max(BOX_NOISE, SIZE_FRACTION * extent(goal)[j]):
                warnings[side + "_" + k] = error
        placement = centre(b) - centre(goal)
        if np.max(abs(placement)) > BOX_NOISE:
            warnings[side + "_placement"] = np.max(abs(placement))
        optical_errors.append(c - (goal[:2] + (source_c - src[:2]) * extent(goal) / extent(src)))
        # Check local strokes/counters even if overall width, height and average weight still match.
        fit = b[:2] + (n - src[:2]) * extent(b) / extent(src)
        residual = np.max(abs(a - fit))
        if residual > LOCAL_RESIDUAL:
            warnings[side + "_local_outline"] = residual
    ratio = max(weight_ratios) / min(weight_ratios) - 1
    if ratio > PAIR_WEIGHT_FRACTION:
        warnings["relative_stroke_weight"] = ratio
    # Size drift in opposite directions can be visible even when each side passes alone.
    for j, k in enumerate(("relative_width", "relative_height")):
        drift = abs(
            extent(boxes[0])[j] / (extent(boxes[0])[j] + extent(boxes[1])[j])
            - extent(goals[0])[j] / (extent(goals[0])[j] + extent(goals[1])[j])
        )
        if drift > 0.05:
            warnings[k] = drift
    diff = centre(boxes[1]) - centre(boxes[0]) - (centre(goals[1]) - centre(goals[0]))
    for j, k in enumerate(("pair_x", "pair_y")):
        if abs(diff[j]) > BOX_NOISE:
            warnings[k] = abs(diff[j])
    mass_error = max(abs(optical_errors[1] - optical_errors[0]))
    if mass_error > BOX_NOISE:
        warnings["optical_balance"] = mass_error

    def gap(pair):
        a, b = pair
        return b[0] - a[2] if axis == "⿰" else a[1] - b[3]

    deviation = abs(gap(boxes) - gap(goals))
    if deviation > BOX_NOISE:
        warnings["inter_component_gap"] = deviation
    if np.all(np.minimum(boxes[0][2:], boxes[1][2:]) >= np.maximum(boxes[0][:2], boxes[1][:2])):
        first, second = [side.path(points) for side, points in zip(sides, actual)]
        overlap = abs(pathops.op(first, second, pathops.PathOp.INTERSECTION).area)
        if overlap > 1:
            warnings["intersecting_ink"] = overlap
    return warnings


def source_component(master, selection):
    gid, indices, *_ = selection
    endpoints = []
    flags = []
    coords = []
    for weight in (master.axis.minValue, master.axis.maxValue):
        source = master.contours(gid, weight)
        coords.append(np.concatenate([source[i][0] for i in indices]))
        if not endpoints:
            endpoints = (np.cumsum([len(source[i][0]) for i in indices]) - 1).tolist()
            flags = [v & 1 for i in indices for v in source[i][1]]
    return Topology(endpoints, flags), coords[0], coords[1] - coords[0]


def growth(font, cp):
    name = font.getBestCmap()[cp]
    glyph = font["glyf"][name]
    variation = font["gvar"].variations[name]
    if len(variation) != 1 or variation[0].axes != {"wght": (0.0, 1.0, 1.0)}:
        raise ValueError(f"Unrecognized variation model on U+{cp:X}")
    xy = np.array(glyph.coordinates, dtype=float)
    return glyph, xy, np.asarray(variation[0].coordinates[:-4], dtype=float)


def weights_for(master, style):
    axis = master.axis
    base = sorted({axis.minValue, axis.maxValue, *WEIGHTS[style].values()})
    return sorted(set(base) | {(x + y) / 2 for x, y in zip(base, base[1:])})


def run(root, style, out):
    master = Master(style)
    weights = weights_for(master, style)
    factors = {w: factor(master.font, w) for w in weights}
    outlines = instances = 0
    issues = Counter()
    flagged = 0
    flagged_cp = set()
    out.mkdir(exist_ok=True, parents=True)
    with ExitStack() as stack, (out / (style + "-exceptions.tsv")).open("w") as fout:
        writer = csv.writer(fout, delimiter="\t", lineterminator="\n")
        writer.writerow(["family", "target", "regions", "weight", "measure", "value"])
        fonts = {
            r: stack.enter_context(TTFont(root / ("masters-" + style) / (r + ".ttf")))
            for r in REGIONS
        }
        # Every exported default is compared. Share computations only for identical
        # output geometry *and* the same positional donor glyph IDs and recipe.
        for row in mappings():
            cp = int(row["target"], 16)
            groups = {}
            for i, r in enumerate(REGIONS):
                if not int(row[style], 16) & (1 << i):
                    continue
                g, base, delta = growth(fonts[r], cp)
                donors = tuple(master.maps[r][int(row[s], 16)] for s in ("first", "second"))
                key = (
                    donors,
                    base.tobytes(),
                    delta.tobytes(),
                    bytes(g.flags),
                    tuple(g.endPtsOfContours),
                )
                if key not in groups:
                    groups[key] = ([], g, base, delta)
                groups[key][0].append(r)
            for regions, g, base, delta in groups.values():
                r = regions[0]
                components = [
                    source_component(master, master.select(row, side, r))
                    for side in ("first", "second")
                ]
                sides, lows, deltas = zip(*components)
                n = len(lows[0])
                ends = [*sides[0].ends, *[n + i for i in sides[1].ends]]
                if ends != g.endPtsOfContours or not np.array_equal(
                    np.concatenate([s.flags for s in sides]), np.array(g.flags) & 1
                ):
                    raise ValueError(
                        f"Component contour ownership changed for {style} {r} U+{cp:X}"
                    )
                witness = [np.array(unpack_box(row, s)) for s in ("first", "second")]
                regular = [
                    top.measure(lo + factor(master.font, 400) * d)[0] for top, lo, d in components
                ]
                has_findings = False
                for w, t in factors.items():
                    actual = base + t * delta
                    native = [lo + t * d for lo, d in zip(lows, deltas)]
                    warnings = check(
                        sides, native, (actual[:n], actual[n:]), regular, witness, row["axis"]
                    )
                    for key, value in warnings.items():
                        writer.writerow(
                            [style, f"U+{cp:04X}", " ".join(regions), f"{w:g}", key, f"{value:.4f}"]
                        )
                    if warnings:
                        issues.update(warnings.keys())
                        has_findings = True
                    instances += len(regions)
                    outlines += 1
                if has_findings:
                    flagged += len(regions)
                    flagged_cp.add(cp)
    stats = dict(
        style=style,
        weights=weights,
        regional_glyph_weight_checks=instances,
        distinct_geometry_weight_checks=outlines,
        regional_glyphs=instances // len(weights),
        flagged_regional_glyphs=flagged,
        flagged_codepoints=len(flagged_cp),
        findings=dict(sorted(issues.items())),
    )
    (out / (style + "-geometry.json")).write_text(json.dumps(stats, indent=2) + "\n")
    print(json.dumps(stats), flush=True)
    return stats


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("masters", type=Path)
    ap.add_argument("style", choices=STYLES)
    ap.add_argument("out", type=Path)
    ap.add_argument(
        "--enforce",
        action="store_true",
        help="Stop the candidate release when any component fit finding is open",
    )
    a = ap.parse_args()
    stats = run(a.masters, a.style, a.out)
    if a.enforce and stats["flagged_regional_glyphs"]:
        raise SystemExit(
            f"{stats['flagged_regional_glyphs']} regional drawings have open component fit findings"
        )

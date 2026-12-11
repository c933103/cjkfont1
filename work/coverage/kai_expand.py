"""Fit dedicated Kai brush components to component boxes measured on the clone."""

import csv
from pathlib import Path
import math
import sys
from fontTools.ttLib import TTFont
import numpy as np
import freetype
import pathops
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from scipy.ndimage import label, center_of_mass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "regular"))
from kai import stroke_designs, brush_outline
from legacy_kai import check_transfer
from select_serif import bitmap, pairs, agreement, component, SIZE, ASCENT


def left_masters():
    result = {}
    for line in (HERE / "kai-left.txt").read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        key, *items = line.split("|")
        component, witness = key.split()
        strokes = []
        for item in items:
            kind, *p = item.split()
            strokes.append((kind, tuple(map(int, p)), 1))
        result[component] = (witness, strokes)
    return result


def component_pairs(image):
    # Strokes can overhang horizontally even when left and right never touch.
    labels, count = label(image > 60, structure=np.ones((3, 3)))
    if count < 2:
        return
    centers = center_of_mass(image, labels, list(range(1, count + 1)))
    order = sorted(range(1, count + 1), key=lambda i: centers[i - 1][1])
    for i in range(1, count):
        cut = (centers[order[i - 1] - 1][1] + centers[order[i] - 1][1]) / 2
        if not 19 <= cut <= 55:
            continue
        left = np.isin(labels, order[:i])
        a = component(np.where(left, image, 0), 0, SIZE)
        b = component(np.where(left, 0, image), 0, SIZE)
        if a and b and a[2] <= 56 and b[0] >= 14 and a[0] < b[0] and a[2] < b[2]:
            yield cut, a, b


def select(ttc, ids, target):
    face = freetype.Face(str(ttc), index=4)
    face.set_pixel_sizes(0, SIZE)
    with TTFont(ttc, fontNumber=4) as font:
        cmap = font.getBestCmap()
        rights = stroke_designs(font)
        data = pairs(ids, left_forms=left_masters())
        references = {}
        lefts = left_masters()
        for k, (w, _) in lefts.items():
            assert data.get(ord(w), (None,))[0] == k, (k, w)
            # Prefer the gap closest to the typical boundary of this radical.
            options = list(component_pairs(bitmap(face, ord(w))))
            if options:
                radical = component(bitmap(face, ord(k)), 0, SIZE) if ord(k) in cmap else None
                references[k] = max(
                    options,
                    key=lambda s: (agreement(radical, s[1]) if radical else 0)
                    - abs(s[0] - 0.36 * SIZE) * 0.003,
                )[1]
        right_references = {k: component(bitmap(face, ord(k)), 0, SIZE) for k in rights}
        rows = []
        for cp, (l, r) in sorted(data.items()):
            if cp not in cmap or l not in references or r not in rights or chr(cp) in rights:
                continue
            best = None
            for _, a, b in component_pairs(bitmap(face, cp)):
                la = agreement(references[l], a)
                ra = agreement(right_references[r], b)
                if la < 0.88 or ra < 0.86 or not 14 <= a[2] - a[0] <= 47 or b[2] - b[0] < 28:
                    continue
                score = min(la, ra)
                if best is None or score > best[0]:
                    best = (score, a, b)
            if best:

                def box(component):
                    x0, y0, x1, y1 = component[:4]
                    return " ".join(
                        str(round(v * 1000 / SIZE)) for v in (x0, ASCENT - y1, x1, ASCENT - y0)
                    )

                score, a, b = best
                rows.append((f"{cp:X}", l, r, cmap[cp], box(a), box(b), f"{score:.4f}"))
        with target.open("w") as f:
            wr = csv.writer(f, delimiter="\t", lineterminator="\n")
            wr.writerow("target left right hk_cid left_box right_box score".split())
            wr.writerows(rows)
        print(
            "Kai geometry recipes",
            len(rows),
            "left radicals with validated split",
            len(references),
            flush=True,
        )


def fit(strokes, bounds, weight):
    xs = [v for _, (x, y, ex, ey), _ in strokes for v in (x, ex)]
    ys = [v for _, (x, y, ex, ey), _ in strokes for v in (y, ey)]
    x0, y0, x1, y1 = map(int, bounds.split())
    xmin, xmax = min(xs), max(xs)
    ymin, ymax = min(ys), max(ys)

    def axis(v, lo, hi, start, end):
        if hi == lo:
            return (start + end) / 2
        return (
            start
            + min(18, (end - start) / 6)
            + (v - lo) / (hi - lo) * (end - start - 2 * min(18, (end - start) / 6))
        )

    result = []
    for kind, (x, y, ex, ey), w in strokes:
        result.append(
            (
                kind,
                (
                    axis(x, xmin, xmax, x0, x1),
                    axis(y, ymin, ymax, y0, y1),
                    axis(ex, xmin, xmax, x0, x1),
                    axis(ey, ymin, ymax, y0, y1),
                ),
                w * weight,
            )
        )
    return result


# Only the two contacts already identified as defects. Other fitted overlaps
# await reference-based review; intersecting bounding boxes alone are not a bug.
VERIFIED_SEPARATE = {0x548A, 0x65FA}
MIN_SIDE_BEARING = 22
# Two contextual drawing corrections: reinforce the counter-closing horizontals
# on the left; retain diagonals except for the identified 禾 join. The .98 fit
# for 咊 clears the taller gap without reducing the em or the guarded bearings.
CONTACT_PROFILES = {
    # (left horizontal strength, right joining strength, x fit, ink gap, right share)
    0x65FA: (1.60, 1.50, 1.00, 48, .55),
    0x548A: (1.60, 1.50, .98, 38, .55),
}
RIGHT_JOIN_STROKES = {0x65FA: {"h"}, 0x548A: {"na", "h", "needle"}}


def translated_path(recording, offset=0):
    path = pathops.Path()
    recording.replay(TransformPen(path.getPen(), (1, 0, 0, 1, offset, 0)))
    return path


def overlap(left, right):
    return abs(pathops.op(left, right, pathops.PathOp.INTERSECTION).area)


def scale_component_x(path, factor):
    center = (path.bounds[0] + path.bounds[2]) / 2
    return path.transform(scaleX=factor, translateX=center * (1 - factor))


def separate_finished_components(left, right, *, x_fit=1.0, gap=20, right_share=.5):
    # Same .93 fitting, brush contours and stroke weights as the old build.
    # Work with actual ink, not just stroke endpoints or the source boxes.
    a = translated_path(brush_outline(left))
    b = translated_path(brush_outline(right))
    if overlap(a, b) == 0:
        raise ValueError("Documented Kai contact no longer reproduced; re-review recipe")
    a, b = (scale_component_x(part, x_fit) for part in (a, b))
    left_room = math.floor(a.bounds[0] - MIN_SIDE_BEARING)
    right_room = math.floor(1000 - MIN_SIDE_BEARING - b.bounds[2])
    if min(left_room, right_room) < 0:
        raise ValueError("Kai component already outside side-bearing guard")
    # Scan from completely separated (or most separated allowed) backwards.
    # The result is at least the requested gap beyond the last observed contact.
    maximum = left_room + right_room
    first_touch = next(
        (dx for dx in range(maximum, -1, -1)
         if overlap(a, b.transform(translateX=dx)) > 0),
        None,
    )
    if first_touch is None or first_touch + gap + 1 > maximum:
        raise ValueError("Cannot separate finished Kai ink at existing bearings")
    shift = first_touch + gap + 1
    rmove = min(right_room, max(int(shift * right_share), shift - left_room))
    lmove = shift - rmove
    after_a = a.transform(translateX=-lmove)
    after_b = b.transform(translateX=rmove)
    if overlap(after_a, after_b) > 0:
        raise ValueError("Kai ink still touches after contour separation")
    result = RecordingPen()
    after_a.draw(result)
    after_b.draw(result)
    return result


def charstring_program(outline):
    pen = T2CharStringPen(1000, None)
    outline.replay(pen)
    return pen.getCharString().program


def insert_regional_additions(current, proposed, previous_recipes, local_cmap, hk_cmap, *, region):
    """Update only known old compound recordings; preserve independent drawings."""
    for cp, drawing in proposed.items():
        if local_cmap.get(cp) != hk_cmap[cp]:
            continue
        if cp not in current or (
            cp in VERIFIED_SEPARATE
            and charstring_program(current[cp]) == charstring_program(previous_recipes[cp])
        ):
            check_transfer("compound", region, cp, drawing)
            current[cp] = drawing


def additions(font, *, repair_confirmed=True):
    lefts = left_masters()
    rights = stroke_designs(font)
    result = {}
    for row in csv.DictReader((HERE / "kai-hk.tsv").open(), delimiter="\t"):
        cp = int(row["target"], 16)
        assert font.getBestCmap()[cp] == row["hk_cid"]
        left = fit(lefts[row["left"]][1], row["left_box"], 0.76)
        right = fit(rights[row["right"]], row["right_box"], 0.85)
        if repair_confirmed and cp in VERIFIED_SEPARATE:
            l_str, r_str, x_fit, gap, right_share = CONTACT_PROFILES[cp]
            left = [(kind, points, width * (l_str if kind == "h" else 1))
                    for kind, points, width in left]
            right = [(kind, points, width * (r_str if kind in RIGHT_JOIN_STROKES[cp] else 1))
                     for kind, points, width in right]
            result[cp] = separate_finished_components(
                left, right, x_fit=x_fit, gap=gap, right_share=right_share
            )
        else:
            result[cp] = brush_outline(left + right)
    return result


if __name__ == "__main__":
    select(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))

"""Construct region-specific, weight-compatible drawings from the cloned Noto masters."""

from array import array
import csv
from functools import lru_cache
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates
from fontTools.misc.roundTools import otRound

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REGIONS = ("JP", "KR", "SC", "TC", "HK")
STYLES = ("Sans", "Serif", "SansMono")
WEIGHTS = {
    "Sans": {
        "Thin": 100,
        "Light": 300,
        "DemiLight": 350,
        "Regular": 400,
        "Medium": 500,
        "Bold": 700,
        "Black": 900,
    },
    "Serif": {
        "ExtraLight": 200,
        "Light": 300,
        "Regular": 400,
        "Medium": 500,
        "SemiBold": 600,
        "Bold": 700,
        "Black": 900,
    },
    "SansMono": {"Regular": 400, "Bold": 700},
}


def family(style):
    return "Sans" if style == "SansMono" else style


def collection(style, weight="Regular"):
    base = family(style)
    return ROOT / base / "OTC" / f"Noto{base}CJK-{weight}.ttc"


def face_index(style, region):
    return REGIONS.index(region) + (5 if style == "SansMono" else 0)


def variable_path(style, region="HK", flavor="TTF"):
    base = family(style)
    folder = ROOT / base / "Variable" / flavor
    if style == "SansMono":
        folder = folder / "Mono"
    return (
        folder / f"Noto{style}CJK{region.lower()}-VF.{flavor.lower()}"
        if flavor == "TTF"
        else folder / f"Noto{style}CJK{region.lower()}-VF.otf"
    )


def glyph_box(points):
    xs, ys = zip(*points)
    return min(xs), min(ys), max(xs), max(ys)


def unpack_box(row, side):
    return tuple(map(int, row[side + "_box"].split()))


def intersects(sides):
    import pathops
    from fontTools.ttLib.tables.ttProgram import Program

    paths = []
    for side in sides:
        g = Glyph()
        g.numberOfContours = len(side)
        g.endPtsOfContours = []
        g.flags = array("B")
        points = []
        for pts, flags in side:
            points.extend(pts)
            g.flags.extend(flags)
            g.endPtsOfContours.append(len(points) - 1)
        g.coordinates = GlyphCoordinates(points)
        g.program = Program()
        path = pathops.Path()
        g.draw(path.getPen(), None)
        paths.append(path)
    overlap = pathops.op(paths[0], paths[1], pathops.PathOp.INTERSECTION)
    return abs(overlap.area) > 1


class Master:
    def __init__(self, style):
        self.font = TTFont(variable_path(style), recalcTimestamp=False)
        self.axis = self.font["fvar"].axes[0]
        self.sets = {
            w: self.font.getGlyphSet(location={"wght": w})
            for w in set(WEIGHTS[style].values()) | {self.axis.minValue, self.axis.maxValue}
        }
        self.maps = {}
        for r in REGIONS:
            with TTFont(collection(style), fontNumber=face_index(style, r), lazy=True) as f:
                self.maps[r] = {cp: f.getGlyphID(name) for cp, name in f.getBestCmap().items()}
        # Variable masters keep the static collection's glyph ordering.
        hk = self.font.getBestCmap()
        assert all(
            self.font.getGlyphID(hk[cp]) == gid for cp, gid in self.maps["HK"].items() if cp in hk
        )

    @lru_cache(maxsize=2500)
    def contours(self, gid, weight):
        name = self.font.getGlyphName(gid)
        variations = self.font["gvar"].variations.get(name, [])
        assert all(t.axes == {"wght": (0.0, 1.0, 1.0)} for t in variations), name
        wrapped = self.sets[weight][name]
        glyph, offset = wrapped._getGlyphAndOffset()
        coords, endpoints, flags = glyph.getCoordinates(self.font["glyf"])
        result = []
        start = 0
        for end in endpoints:
            points = [(float(x + offset), float(y)) for x, y in coords[start : end + 1]]
            result.append((points, flags[start : end + 1], glyph_box(points)))
            start = end + 1
        return result

    def select(self, row, side, region):
        gid = self.maps[region].get(int(row[side], 16))
        if gid is None:
            return None
        contours = self.contours(gid, 400)
        vertical = row["axis"] == "⿱"
        axis = int(vertical)
        original = int(row[side + "_cut"])
        lower = (side == "first") != vertical
        goal = unpack_box(row, side)
        candidates = []
        spans = sorted((c[2][axis], c[2][axis + 2]) for c in contours)
        if not spans:
            return None
        upper = spans[0][1]
        for lo, hi in spans[1:]:
            if upper < lo:
                cut = max(upper, min(original, lo))
                if abs(cut - original) <= 85:
                    inds = tuple(
                        i
                        for i, (_, _, bounds) in enumerate(contours)
                        if (bounds[axis + 2] <= cut if lower else bounds[axis] >= cut)
                    )
                    if inds:
                        bounds = glyph_box([pt for i in inds for pt in contours[i][0]])
                        width, height = bounds[2] - bounds[0], bounds[3] - bounds[1]
                        if width and height:
                            sx = (goal[2] - goal[0]) / width
                            sy = (goal[3] - goal[1]) / height
                            if 0.72 <= sx <= 1.4 and 0.72 <= sy <= 1.4:
                                penalty = (
                                    abs(cut - original)
                                    + sum(abs(a - b) for a, b in zip(bounds, goal)) * 0.22
                                )
                                candidates.append((penalty, inds, bounds, sx, sy))
            upper = max(hi, upper)
        if row.get("method") == "islands":
            # Keep counters and the contours nested inside them with their exterior.
            # A falling diagonal may legitimately overhang the other component.
            boxes = [c[2] for c in contours]
            centers = []
            for b in boxes:
                containers = [
                    bb
                    for bb in boxes
                    if bb[0] <= b[0] and bb[1] <= b[1] and bb[2] >= b[2] and bb[3] >= b[3]
                ]
                bb = max(containers, key=lambda q: (q[2] - q[0]) * (q[3] - q[1]))
                centers.append((bb[axis] + bb[axis + 2]) / 2)
            values = sorted(set(centers))
            for lo, hi in zip(values, values[1:]):
                cut = max(lo + 0.001, min(original, hi - 0.001))
                if abs(cut - original) > 90:
                    continue
                inds = tuple(i for i, c in enumerate(centers) if (c < cut) == lower)
                if not inds:
                    continue
                bounds = glyph_box([pt for i in inds for pt in contours[i][0]])
                w, h = bounds[2] - bounds[0], bounds[3] - bounds[1]
                if not w or not h:
                    continue
                sx = (goal[2] - goal[0]) / w
                sy = (goal[3] - goal[1]) / h
                if 0.78 <= sx <= 1.27 and 0.78 <= sy <= 1.27:
                    cost = (
                        abs(cut - original) * 0.2
                        + sum(abs(a - b) for a, b in zip(bounds, goal)) * 0.26
                        + 1
                    )
                    candidates.append((cost, inds, bounds, sx, sy))
        if not candidates:
            return None
        _, inds, b, sx, sy = min(candidates)
        # Keep native stroke weights close to those of the surrounding text.
        sx = max(0.90, min(1.10, sx))
        sy = max(0.90, min(1.10, sy))
        dx = (goal[0] + goal[2] - sx * (b[0] + b[2])) / 2
        dy = (goal[1] + goal[3] - sy * (b[1] + b[3])) / 2
        return gid, inds, sx, sy, dx, dy

    def shape(self, row, region):
        pieces = [self.select(row, s, region) for s in ("first", "second")]
        if None in pieces:
            return None
        result = []
        for weight in (self.axis.minValue, self.axis.maxValue):
            sides = []
            for gid, indices, sx, sy, dx, dy in pieces:
                source = self.contours(gid, weight)
                sides.append(
                    [
                        (
                            [(otRound(x * sx + dx), otRound(y * sy + dy)) for x, y in source[i][0]],
                            source[i][1],
                        )
                        for i in indices
                    ]
                )
            bounds = [glyph_box([p for pts, _ in side for p in pts]) for side in sides]
            vertical = row["axis"] == "⿱"
            gap = bounds[0][1] - bounds[1][3] if vertical else bounds[1][0] - bounds[0][2]
            if gap > 135 or gap < (-240 if row.get("method") == "islands" else -18):
                return None
            overhang = row.get("method") == "islands" and gap < 0
            if overhang and intersects(sides):
                return None
            # Preserve a clear seam when increasing stroke weight narrows the counter.
            shift = 0 if overhang else max(0, 8 - gap) / 2
            allcoords = []
            ends = []
            flags = array("B")
            for i, side in enumerate(sides):
                delta = otRound(shift) * (1 if (i == 0) == vertical else -1)
                for pts, fl in side:
                    allcoords.extend(
                        (x + (0 if vertical else delta), y + (delta if vertical else 0))
                        for x, y in pts
                    )
                    ends.append(len(allcoords) - 1)
                    flags.extend(v & 1 for v in fl)
            x0, y0, x1, y1 = glyph_box(allcoords)
            if x0 < -25 or x1 > 1025 or y0 < -138 or y1 > 932:
                return None
            glyph = Glyph()
            glyph.numberOfContours = len(ends)
            glyph.coordinates = GlyphCoordinates(allcoords)
            glyph.endPtsOfContours = ends
            glyph.flags = flags
            from fontTools.ttLib.tables.ttProgram import Program

            glyph.program = Program()
            glyph.program.fromBytecode([])
            glyph.recalcBounds(None)
            result.append(glyph)
        assert (
            list(result[0].endPtsOfContours) == list(result[1].endPtsOfContours)
            and result[0].flags == result[1].flags
        )
        return tuple(result)


def mappings(path=None):
    with (path or HERE / "recipes.tsv").open() as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def at(pair, factor):
    low, high = pair
    if factor == 0:
        return low
    if factor == 1:
        return high
    g = Glyph()
    g.numberOfContours = low.numberOfContours
    g.endPtsOfContours = low.endPtsOfContours
    g.flags = low.flags
    g.program = low.program
    g.coordinates = GlyphCoordinates(
        [
            (otRound(x + (u - x) * factor), otRound(y + (v - y) * factor))
            for (x, y), (u, v) in zip(low.coordinates, high.coordinates)
        ]
    )
    g.recalcBounds(None)
    return g


def factor(font, weight):
    from fontTools.varLib.models import piecewiseLinearMap, normalizeValue

    a = font["fvar"].axes[0]
    normal = normalizeValue(weight, (a.minValue, a.defaultValue, a.maxValue))
    return (
        piecewiseLinearMap(normal, font["avar"].segments[a.axisTag]) if "avar" in font else normal
    )

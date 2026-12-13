"""Fit a two-part subassembly against a third component using the original positions."""

from array import array
from heapq import nsmallest

from nesting import bounds
from local_drawing import LANG, shape, compatible, difference, Glyph, GlyphCoordinates, Program
from compose import Composer, STEP, GRID


def displacement(axis, amount):
    return (amount, 0) if axis == "⿰" else (0, -amount)


def move(box, delta):
    return tuple(a + b for a, b in zip(box, delta * 2))


def shift_mask(bits, k):
    return bits << k if k >= 0 else bits >> -k


def combine(native, parts, deltas, cuts=None):
    # Use the same source points and translations throughout the variation axis.
    if cuts is None:
        cuts = [None] * len(parts)
    for p in parts:
        if (
            p.edition != native.edition
            or not p.gid
            or p.gid != shape(native.hb, p.cp, LANG[native.edition[1]])
        ):
            raise ValueError("Foreign component")
    masters = []
    for weight in native.layers:
        points = []
        ends = []
        flags = array("B")
        for p, (dx, dy), cut in zip(parts, deltas, cuts, strict=True):
            xy, ep, fl = native.coordinates(p.gid, weight)
            for i in p.contours:
                start = 0 if i == 0 else ep[i - 1] + 1
                stop = ep[i] + 1
                if cut:
                    centre, amount = cut
                    vertical = p.ids[0] == "⿱"
                    for x, y in xy[start:stop]:
                        coord = 880 - y if vertical else x
                        delta = (
                            amount * (2 * p.side - 1) if (coord < centre) == bool(p.side) else 0
                        )
                        points.append(
                            (
                                x + dx + (0 if vertical else delta),
                                y + dy - (delta if vertical else 0),
                            )
                        )
                else:
                    points.extend((x + dx, y + dy) for x, y in xy[start:stop])
                flags.extend(f & 1 for f in fl[start:stop])
                ends.append(len(points) - 1)
        g = Glyph()
        g.coordinates = GlyphCoordinates(points)
        g.endPtsOfContours = ends
        g.numberOfContours = len(ends)
        g.flags = flags
        g.program = Program()
        g.program.fromBytecode([])
        g.recalcBounds(None)
        if g.xMin < 0 or g.xMax > 1000 or g.yMin < -120 or g.yMax > 880:
            return
        masters.append(g)
    a, b = masters
    if a.flags != b.flags or a.endPtsOfContours != b.endPtsOfContours:
        raise ValueError("Incompatible variable outlines")
    return tuple(masters)


def candidates(bank, cp, form, branch, tolerance=65):
    side, inner, other = branch
    key = form[0], side, inner[0]
    a, b = (bank.get((*key, i, c), ()) for i, c in enumerate(inner[1:]))
    external = bank.get((form[0], 1 - side, other))
    if not a or not b or not external:
        return
    costs = {id(p): cost for p, u, cost in (*a, *b)}
    for error, p, u, q, v in compatible([(p, u) for p, u, _ in a], [(p, u) for p, u, _ in b]):
        # Both child witnesses must come from a different inner construction.
        if any(h.ids == inner or h.parent.ids == form or h.cp == cp for h in (p, u, q, v)):
            continue
        if (
            difference(p.parent.box, q.parent.box) > tolerance
            or difference(p.parent.neighbour, q.parent.neighbour) > 85
        ):
            continue
        union = bounds((p.box, q.box))
        for r, w, cost in external:
            fit = max(
                difference(union, r.neighbour),
                difference(p.parent.neighbour, r.box),
                difference(q.parent.neighbour, r.box),
            )
            if fit > tolerance or r.ids == form or w.ids == form or cp in (r.cp, w.cp):
                continue
            hosts = (p, u, q, v, r, w)
            if len({h.cp for h in hosts}) != 6 or len({h.gid for h in hosts}) != 6:
                continue
            yield (
                fit + error + costs[id(p)] + costs[id(q)] + cost,
                p.cp,
                q.cp,
                r.cp,
            ), branch, hosts


class Recursive(Composer):
    def place(self, axis, side, p, q, r, tolerance=65, reach=3):
        offset = self.offset(p, q)
        if offset is None:
            return
        v = displacement(p.ids[0], offset)
        u = tuple(-z for z in v)
        box = bounds((move(p.box, u), move(q.box, v)))
        if difference(box, r.neighbour) > tolerance:
            return
        j = int(axis == "⿱")
        direction = (1 if side else -1) * (-1 if j else 1)

        def centre(b):
            return (b[j] + b[j + 2]) / 2

        expected = (centre(p.parent.neighbour) + centre(q.parent.neighbour)) / 2
        ideal = round(
            direction
            * (centre(r.neighbour) - centre(box) + centre(r.box) - expected)
            / (4 * STEP)
        )
        options = sorted(range(-2, reach + 1), key=lambda d: (abs(d - ideal), abs(d)))
        stride = GRID if j else 1
        inner_stride = GRID if p.ids[0] == "⿱" else 1
        k = inner_stride * (offset // STEP)
        masks = (self.masks(x.gid, x.contours) for x in (p, q, r))
        for a, b, c in zip(*masks):
            # Apply the inner movement before checking clearance to the outside sibling.
            both = shift_mask(a, -k) | shift_mask(b, k)
            pad = both | (both << 1) | (both >> 1)
            pad |= pad << GRID | pad >> GRID
            options = [
                d for d in options if not pad & shift_mask(c, 2 * d * stride * (1 - 2 * side))
            ]
            if not options:
                return
        outer = displacement(axis, (2 * side - 1) * options[0] * STEP)
        return [tuple(x + y for x, y in zip(t, outer)) for t in (u, v)] + [
            tuple(-z for z in outer)
        ]

    def nested(self, cp, form, branches):
        paths = (
            entry for branch in branches for entry in candidates(self.bank, cp, form, branch)
        )
        for _, branch, hosts in nsmallest(32, paths, key=lambda entry: entry[0]):
            p, q, r = hosts[::2]
            offsets = self.place(form[0], branch[0], p, q, r)
            if offsets:
                result = combine(self.native, (p, q, r), offsets)
                if result:
                    return hosts, offsets, result, branch

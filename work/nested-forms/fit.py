"""Fit previously unbuildable local forms by spending margins and straight spans."""

from functools import lru_cache
from heapq import nsmallest
from itertools import product
from assembly import Recursive, candidates, combine, displacement, shift_mask
from nesting import binary
from local_drawing import difference
from compose import GRID, STEP

LIMIT = 90


# Grid y grows downward from the 880 ascender. Each unit below is five font units.
def project(point, vertical):
    return 880 - point[1] if vertical else point[0]


def corridor(masters, vertical):
    """Return the widest common strip containing only air or axis-parallel lines.

    Block the swept projection of every control point and both ends of every
    non-parallel edge. Quadratic curves lie in their control polygons. The same
    point indices must stay on the same side throughout interpolation.
    """
    (a, ends, flags), (b, ends2, flags2) = masters
    if list(ends) != list(ends2) or list(flags) != list(flags2) or len(a) != len(b):
        raise ValueError("Incompatible source outlines")
    bands = []
    start = 0
    for end in ends:
        for i in range(start, end + 1):
            j = i - 1 if i > start else end
            lo, hi = sorted((project(a[i], vertical), project(b[i], vertical)))
            parallel = flags[i] & flags[j] & 1 and all(
                x[i][1 - vertical] == x[j][1 - vertical]
                and abs(x[i][vertical] - x[j][vertical]) >= 120
                for x in (a, b)
            )
            if not parallel:
                lo = min(lo, project(a[j], vertical), project(b[j], vertical))
                hi = max(hi, project(a[j], vertical), project(b[j], vertical))
            bands.append((lo, hi))
        start = end + 1
    if not bands:
        return 0, 0
    bands.sort()
    edge = bands[0][1]
    best = (0, 0)
    for lo, hi in bands[1:]:
        gap = lo - edge
        # Leave at least 25 units and never spend over one third of the span.
        cap = min(6, gap // (3 * STEP), (gap - 25) // STEP)
        if cap > best[0]:
            best = cap, (lo + edge) // 2
        edge = max(edge, hi)
    return best


def clear(left, right, step):
    # The extra pixel on all sides protects against a touching stroke.
    for a, b in zip(left, right, strict=True):
        halo = a | a << 1 | a >> 1
        halo |= halo << GRID | halo >> GRID
        if halo & (b << step):
            return False
    return True


def selection(bank, cp, form):
    a, b = (bank.get((form[0], i, c), ()) for i, c in enumerate(form[1:]))
    if not a or not b:
        return []
    matches = []
    for (p, u, s), (q, v, t) in product(a, b):
        error = max(difference(p.neighbour, q.box), difference(q.neighbour, p.box))
        if error > LIMIT:
            continue
        hosts = (p, u, q, v)
        if (
            len({h.cp for h in hosts}) != 4
            or len({h.gid for h in hosts}) != 4
            or any(h.cp == cp or h.ids == form for h in hosts)
        ):
            continue
        j = int(form[0] == "⿱")
        width = sum(h.box[j + 2] - h.box[j] for h in (p, q))
        matches.append((error + s + t, p.cp, q.cp, width, hosts))
    # Include narrow variants even when they are a less common host proportion.
    first = nsmallest(10, matches, key=lambda m: m[:3])
    narrow = nsmallest(10, matches, key=lambda m: (m[3], m[:3]))
    return [m[4] for m in first] + [m[4] for m in narrow if m not in first]


class Adaptive(Recursive):
    def __init__(self, native, bank):
        super().__init__(native, bank)
        self.info = lru_cache(3072)(self._info)

    def close(self):
        self.info.cache_clear()
        super().close()

    def _info(self, gid, indices, vertical):
        masters = []
        for w in self.native.layers:
            pts, ep, fl = self.native.coordinates(gid, w)
            coords, ends, flags = [], [], []
            for idx in indices:
                i = ep[idx - 1] + 1 if idx else 0
                j = ep[idx] + 1
                coords.extend(pts[i:j])
                flags.extend(x & 1 for x in fl[i:j])
                ends.append(len(coords) - 1)
            masters.append((coords, ends, flags))
        positions = [project(p, vertical) for xy, _, _ in masters for p in xy]
        cap, cut = corridor(masters, vertical)
        return min(positions), max(positions), cap, cut

    def solve(self, axis, left, right, parts):
        vertical = int(axis == "⿱")
        stride = GRID if vertical else 1
        # Only spend room which exists in both native masters.
        lo, _, lc, lcut = self.info(parts[0].gid, parts[0].contours, vertical)
        _, hi, rc, rcut = self.info(parts[1].gid, parts[1].contours, vertical)
        a, b = min(7, (lo - 5) // STEP), min(7, (995 - hi) // STEP)
        if a < 0 or b < 0:
            return
        # Moving the inner ends by shortening straight spans is equivalent at
        # the join to a translation, provided the join lies beyond both cuts.
        if (
            lc
            and lcut + lc * STEP + 10 >= self.info(parts[1].gid, parts[1].contours, vertical)[0]
        ):
            lc = 0
        if (
            rc
            and rcut - rc * STEP - 10 <= self.info(parts[0].gid, parts[0].contours, vertical)[1]
        ):
            rc = 0
        for distance in range(min(18, a + b + lc + rc) + 1):
            if not clear(left, right, distance * stride):
                continue
            # Prefer balanced bearings. Use shortening only when necessary.
            need = max(0, distance - a - b)
            if need > lc + rc:
                return
            x = min(lc, max(need - rc, need // 2))
            y = need - x
            out = distance - need
            u = min(a, max(out - b, (out + (lo + hi - 1000) // STEP) // 2))
            u = max(0, min(u, out))
            v = out - u
            if v > b:
                u, v = out - b, b
            shifts = [displacement(axis, -STEP * u), displacement(axis, STEP * v)]
            slices = [(lcut, STEP * x) if x else None, (rcut, STEP * y) if y else None]
            return shifts, slices

    def fit_direct(self, cp, form):
        best = None
        for hosts in selection(self.bank, cp, form):
            parts = hosts[::2]
            left, right = (self.masks(p.gid, p.contours) for p in parts)
            answer = self.solve(form[0], left, right, parts)
            if not answer:
                continue
            shifts, cuts = answer
            cost = sum(k[1] for k in cuts if k) + sum(abs(x) + abs(y) for x, y in shifts)
            if best and best[0] <= cost:
                continue
            pair = combine(self.native, parts, shifts, cuts)
            if pair:
                best = cost, (hosts, shifts, pair, None, cuts)
                if cost <= 25:
                    break
        return best[1] if best else None

    def fit_nested(self, cp, form, branches):
        paths = (
            entry
            for branch in branches
            for entry in candidates(self.bank, cp, form, branch, tolerance=LIMIT)
        )
        for _, branch, hosts in nsmallest(16, paths, key=lambda t: t[0]):
            p, q, r = hosts[::2]
            moves = self.place(form[0], branch[0], p, q, r, tolerance=LIMIT, reach=5)
            if moves:
                pair = combine(self.native, (p, q, r), moves)
                if pair:
                    return hosts, moves, pair, branch, [None] * 3

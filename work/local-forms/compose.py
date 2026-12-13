"""Context-sensitive construction using complete, position-specific regional contour groups."""

from collections import Counter
from functools import lru_cache
from segments import paint

import freetype as ft
import numpy as np

from local_drawing import LANG, WEIGHTS, compatible, corroborated, difference, shape, variable_path

GRID = 224
STEP = 5


def representatives(native, pool, excluded, roles=None):
    # Retain a diverse shortlist of real placements per slot. Both witnesses are
    # independently shaped in this edition. Prefer patterns repeated in other contexts.
    bank = corroborated(pool, excluded, roles)
    region = native.edition[1]

    @lru_cache(None)
    def specificity(cp):
        gid = shape(native.hb, cp, LANG[region])
        return sum(shape(native.hb, cp, lang) != gid for lang in LANG.values())

    answer = {}
    for key, pairs in bank.items():
        counts = Counter((p.holes, p.islands) for p, q in pairs)
        # If several independent examples overwhelmingly use localized glyphs,
        # give an entirely shared pair a small penalty (0.008 em of context fit).
        localized = {p.cp for p, q in pairs if specificity(p.cp)}
        strong = len(localized) >= 4 and 3 * len(localized) >= 2 * len(pairs)
        seen = Counter()
        options = []
        for p, q in pairs:
            family = counts[p.holes, p.islands]
            cost = round(12 * p.distance(q) + difference(p.box, q.box) / 10)
            cost += round(10 * (1 - family / len(pairs)))
            cost -= 2 * specificity(p.cp) + specificity(q.cp)
            if strong and not specificity(p.cp) and not specificity(q.cp):
                cost += 8
            options.append((cost, p.cp, p, q))
        keep = []
        for cost, cp, p, q in sorted(options, key=lambda r: r[:2]):
            mark = tuple(x // 40 for x in p.box + p.neighbour)
            if seen[mark] >= 2:
                continue
            seen[mark] += 1
            keep.append((p, q, cost))
            if len(keep) == 48:
                break
        answer[key] = keep
    return answer


def silhouette(outline, indices):
    # 200 ppem. One binary row occupies exactly GRID bits, including padding.
    image = paint(outline, indices, GRID, (12, 36))
    return int.from_bytes(np.packbits(image >= 64, bitorder="little").tobytes(), "little")


class Composer:
    def __init__(self, native, bank):
        self.native = native
        self.bank = bank
        self.masks = lru_cache(maxsize=3072)(self._masks)
        self.faces = []
        weights = set(WEIGHTS[native.edition[0]].values()) | {
            700,
            400,
            native.axis.minValue,
            native.axis.maxValue,
        }
        for weight in sorted(weights, reverse=True):
            face = ft.Face(str(variable_path(*native.edition)))
            face.set_var_design_coords([weight])
            face.set_pixel_sizes(0, 200)
            self.faces.append(face)

    def close(self):
        self.masks.cache_clear()
        self.faces.clear()

    def _masks(self, gid, indices):
        images = []
        for face in self.faces:
            face.load_glyph(gid, ft.FT_LOAD_NO_HINTING | ft.FT_LOAD_NO_BITMAP)
            images.append(silhouette(face.glyph.outline._FT_Outline, indices))
        return images

    def offset(self, p, q):
        vertical = p.ids[0] == "⿱"
        axis = int(vertical)
        sign = -1 if vertical else 1

        def centre(box):
            return sign * (box[axis] + box[axis + 2]) / 2

        # Find the separation suggested by the two actual neighbours. Move the
        # two slots equally in opposite directions, preserving every stroke.
        ideal = round(
            (centre(p.neighbour) - centre(q.box) + centre(p.box) - centre(q.neighbour)) / (4 * STEP)
        )
        choices = sorted(range(-2, 4), key=lambda x: (abs(x - ideal), abs(x)))
        a = self.masks(p.gid, p.contours)
        b = self.masks(q.gid, q.contours)
        stride = GRID if vertical else 1
        for x, y in zip(a, b):
            pad = x | (x << 1) | (x >> 1)
            pad |= pad << GRID | pad >> GRID
            choices = [
                d
                for d in choices
                if not pad & (y << (2 * d * stride) if d >= 0 else y >> (-2 * d * stride))
            ]
            if not choices:
                return None
        return choices[0] * STEP

    def join(self, p, q):
        shift = self.offset(p, q)
        if shift is None:
            return
        pair = self.native.assemble(p, q, interlocking=True)
        if not pair:
            return
        vertical = p.ids[0] == "⿱"
        for g in pair:
            if shift:
                boundary = g.endPtsOfContours[len(p.contours) - 1]
                for i, (x, y) in enumerate(g.coordinates):
                    d = shift if i > boundary else -shift
                    g.coordinates[i] = (x, y - d) if vertical else (x + d, y)
                g.recalcBounds(None)
            if g.xMin < 0 or g.xMax > 1000 or g.yMin < -120 or g.yMax > 880:
                return
        return pair, shift

    def draw(self, cp, form):
        a, b = (self.bank.get((form[0], i, c), ()) for i, c in enumerate(form[1:]))
        if not a or not b:
            return
        costs = {id(p): cost for p, q, cost in (*a, *b)}
        choices = []
        for error, p, u, q, v in compatible([(p, u) for p, u, _ in a], [(q, v) for q, v, _ in b]):
            hosts = p, u, q, v
            if (
                len({h.cp for h in hosts}) != 4
                or len({h.gid for h in hosts}) != 4
                or any(h.cp == cp or h.ids == form for h in hosts)
            ):
                continue
            cost = error + costs[id(p)] + costs[id(q)]
            choices.append((cost, p.cp, q.cp, hosts))
        for cost, _, _, hosts in sorted(choices, key=lambda x: x[:3])[:16]:
            p, u, q, v = hosts
            fitted = self.join(p, q)
            if fitted:
                pair, shift = fitted
                return *hosts, pair, shift

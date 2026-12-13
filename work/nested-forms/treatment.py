"""Learn recurring, position-specific ink differences. No comparison glyph supplies points."""

from dataclasses import dataclass
from collections import defaultdict
from functools import lru_cache

import freetype as ft
import numpy as np
from PIL import Image
from scipy.ndimage import label

from nesting import bounds, seams, paint, partition
from local_drawing import LANG, shape, difference
from assembly import combine, shift_mask
from clearance import separate
from compose import GRID, STEP

SIZE = 48


def normalized(im):
    y, x = np.nonzero(im >= 128)
    if not len(y):
        return None
    crop = im[y.min() : y.max() + 1, x.min() : x.max() + 1]
    return np.asarray(Image.fromarray(crop).resize((SIZE, SIZE), Image.Resampling.BOX)) >= 128


def bits(mask):
    return int.from_bytes(np.packbits(mask).tobytes(), "little")


@dataclass
class Rule:
    other: str
    examples: tuple
    positive: int
    negative: int

    def score(self, ink):
        good = (ink & self.positive).bit_count() + (~ink & self.negative).bit_count()
        return good / (self.positive | self.negative).bit_count()


def learn(other, examples):
    # Each independent neighbour gets one vote. Identical glyphs with multiple
    # character mappings must not manufacture a majority.
    seen = set()
    pairs = []
    for cp, gid, alt, neighbour, a, b in examples:
        if neighbour in seen or gid in seen or alt in seen or gid == alt:
            continue
        seen.update((neighbour, gid, alt))
        pairs.append((cp, a, b))
    n = len(pairs)
    if n < 6:
        return
    plus = sum((a & ~b).astype("int32") for _, a, b in pairs)
    minus = sum((b & ~a).astype("int32") for _, a, b in pairs)

    def reliable(x, y):
        m = (5 * x >= 3 * n) & (10 * y <= n)
        islands, _ = label(m, np.ones((3, 3)))
        return bits(m & (np.bincount(islands.ravel())[islands] >= 5))

    p, q = reliable(plus, minus), reliable(minus, plus)
    if (p | q).bit_count() < 12:
        return
    return Rule(other, tuple(cp for cp, _, _ in pairs), p, q)


def clears(engine, parts, moves):
    # Search past a bad fit. Final clearance is checked again on the compiled
    # variable font, including between every pair of named weights.
    shifts = []
    for dx, dy in moves:
        if dx % STEP or dy % STEP:
            raise ValueError("Unexpected placement grid")
        shifts.append(dx // STEP - GRID * (dy // STEP))
    images = (engine.masks(p.gid, p.contours) for p in parts)
    return all(
        separate(shift_mask(mask, delta) for mask, delta in zip(layer, shifts, strict=True))
        for layer in zip(*images, strict=True)
    )


class Evidence:
    def __init__(self, native, pool, blocked, hidden):
        self.native = native
        self.pool = pool
        self.blocked = blocked
        self.hidden = hidden
        self.rules = {}
        self.mask = lru_cache(10000)(self._mask)
        self.split = lru_cache(10000)(self._split)
        self.gids = lru_cache(None)(
            lambda cp: {r: shape(native.hb, cp, lang) for r, lang in LANG.items()}
        )

    def _mask(self, gid, indices):
        if gid in self.hidden:
            raise ValueError("Hidden shape used as evidence")
        face = self.native.ft
        face.set_pixel_sizes(0, 128)
        face.load_glyph(gid, ft.FT_LOAD_NO_HINTING | ft.FT_LOAD_NO_BITMAP)
        return normalized(paint(face.glyph.outline._FT_Outline, indices, 128, (0, 15)))

    def _split(self, gid, axis):
        _, boxes, spans = seams(self.native.ft, gid, axis)
        groups = partition(boxes, spans, axis == "⿱")
        if groups:
            return [(g, bounds([boxes[i] for i in g])) for g in groups[:2]]

    def train(self, key):
        axis, side, char = key
        examples = defaultdict(list)
        candidates = self.pool.get(key, ())
        if len(candidates) < 6:
            return []
        # Sample deterministically across the repertoire for very common roles.
        permitted = [
            p for p in candidates if p.cp not in self.blocked and p.gid not in self.hidden
        ]
        if len(permitted) > 160:
            permitted = [permitted[i * len(permitted) // 160] for i in range(160)]
        for p in permitted:
            for region, gid in self.gids(p.cp).items():
                if gid == p.gid or not gid or gid in self.hidden:
                    continue
                pair = self.split(gid, axis)
                if (
                    not pair
                    or difference(pair[side][1], p.box) > 70
                    or difference(pair[1 - side][1], p.neighbour) > 85
                ):
                    continue
                a = self.mask(p.gid, p.contours)
                b = self.mask(gid, pair[side][0])
                if a is None or b is None:
                    continue
                mismatch = np.count_nonzero(a ^ b)
                if mismatch < 24 or np.count_nonzero(a & b) < 0.44 * max(a.sum(), b.sum()):
                    continue
                examples[region].append((p.cp, p.gid, gid, p.ids[2 - side], a, b))
        return [r for region, v in examples.items() if (r := learn(region, v))]

    def for_key(self, key):
        if key not in self.rules:
            self.rules[key] = self.train(key)
        return self.rules[key]

    def rate(self, rules, piece):
        im = self.mask(piece.gid, piece.contours)
        if im is None:
            return None
        ink = bits(im)
        return tuple(r.score(ink) for r in rules)

    def proposals(self, engine, cp, form, original):
        # Change just one source and its witness. Freeze the other side, the
        # translations and any shortening on the unchanged side.
        hosts, moves, _, branch = original[:4]
        if branch:
            return
        cuts = original[4] if len(original) > 4 else [None, None]
        for i, c in enumerate(form[1:]):
            if cuts[i]:
                continue
            role = (form[0], i, c)
            rules = self.for_key(role)
            if not rules:
                continue
            old = hosts[2 * i]
            scores = self.rate(rules, old)
            if scores is None or min(scores) >= 0.60:
                continue
            worst = scores.index(min(scores))
            for p, w, cost in engine.bank.get(role, ()):
                if (
                    p.cp == old.cp
                    or difference(p.box, old.box) > 35
                    or difference(p.neighbour, hosts[2 - 2 * i].box) > 65
                ):
                    continue
                revised = list(hosts)
                revised[2 * i : 2 * i + 2] = p, w
                if (
                    len({h.cp for h in revised}) != 4
                    or len({h.gid for h in revised}) != 4
                    or any(h.ids == form or h.cp == cp for h in revised)
                ):
                    continue
                new = self.rate(rules, p)
                witness = self.rate(rules, w)
                if (
                    new is None
                    or witness is None
                    or min(new) < 0.75
                    or min(witness) < 0.65
                    or new[worst] - scores[worst] < 0.25
                    or any(b + 0.08 < a for a, b in zip(scores, new))
                ):
                    continue
                # The source and witness cannot be the only evidence for a change.
                if len(set(rules[worst].examples) - {h.cp for h in (*hosts, *revised)}) < 4:
                    continue
                merit = (
                    cost
                    + difference(p.box, old.box)
                    + difference(p.neighbour, hosts[2 - 2 * i].box) / 3
                    - 30 * min(new)
                )
                yield (merit, p.cp), tuple(revised), i, rules[worst], scores[worst], new[
                    worst
                ], witness[worst]

    def choose(self, engine, cp, form, original):
        for _, hosts, i, rule, before, after, witness in sorted(
            self.proposals(engine, cp, form, original), key=lambda v: v[0]
        ):
            moves = original[1]
            cuts = original[4] if len(original) > 4 else None
            if not any(cuts or ()) and not clears(engine, hosts[::2], moves):
                continue
            pair = combine(self.native, hosts[::2], moves, cuts)
            if pair:
                receipt = dict(
                    target=f"U+{cp:X}",
                    axis=form[0],
                    side=i,
                    component=form[i + 1],
                    comparison=rule.other,
                    support=len(rule.examples),
                    prior=f"U+{original[0][2*i].cp:X}",
                    chosen=f"U+{hosts[2*i].cp:X}",
                    witness=f"U+{hosts[2*i+1].cp:X}",
                    old_score=round(before, 4),
                    new_score=round(after, 4),
                    witness_score=round(witness, 4),
                )
                return (hosts, moves, pair, None, *original[4:]), receipt

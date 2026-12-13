"""Recover the two children of a component in its original position inside a host."""

from collections import defaultdict
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "local-forms"))

import freetype as ft
import numpy as np
from PIL import Image
from scipy.ndimage import label, maximum_filter

from local_drawing import Piece, bounds, seams, LANG, shape
from functools import lru_cache
from segments import paint, partition
from plan_coverage import generic


def binary(f):
    return generic(f) and all(
        c not in "㇯{}[]&" and not 0xE000 <= ord(c) <= 0xF8FF for c in f[1:]
    )


class Descriptions:
    def __init__(self, structures, region):
        local, self.forms, self.second = structures
        self.local = local[region]

    def read(self, cp):
        # A single local reading takes priority only if independently attested.
        options = self.local.get(cp) or self.forms.get(cp, ())
        if len(options) == 1:
            f = next(iter(options))
            if f in self.second.get(cp, ()):
                return f
        return ""

    def branches(self, cp):
        f = self.read(cp)
        if binary(f):
            for i, c in enumerate(f[1:]):
                child = self.read(ord(c))
                if binary(child) and c not in child[1:] and chr(cp) not in child[1:]:
                    yield i, child, f[2 - i]
        elif len(f) == 5 and f[0] in "⿰⿱":
            i = int(f[1] not in "⿰⿱")
            child = f[1 + i : 4 + i]
            other = f[1] if i else f[-1]
            if binary(child) and binary(f[0] + other + other):
                yield i, child, other


def signature(view):
    # Only the comparison mask is normalized. No outline is scaled.
    y, x = np.nonzero(view >= 128)
    if not len(y):
        return
    crop = view[y.min() : y.max() + 1, x.min() : x.max() + 1]
    small = np.asarray(Image.fromarray(crop).resize((32, 32), Image.Resampling.BOX)) >= 112
    ink = int.from_bytes(np.packbits(small).tobytes(), "little")
    halo = int.from_bytes(np.packbits(maximum_filter(small, 3)).tobytes(), "little")
    if ink:
        return ink, halo


def loss(a, b):
    if not a or not b:
        return 1.0
    return 1 - min(
        (a[0] & b[1]).bit_count() / a[0].bit_count(), (b[0] & a[1]).bit_count() / b[0].bit_count()
    )


def alternate_groups(host, subset, spans, vertical, base):
    # A horizontal belonging to the lower part can sit closer to the upper
    # part. Try the other nearby separations, keeping nested counters intact.
    centers = []
    for x, y, u, v in subset:
        outer = max(
            (
                i
                for i, (a, b, c, d) in enumerate(subset)
                if a <= x and b <= y and c >= u and d >= v
            ),
            key=lambda i: spans[i][1] - spans[i][0],
        )
        centers.append(sum(spans[outer]) // 2)
    values = sorted(set(centers))
    for low, high in zip(values, values[1:]):
        left = tuple(i for i, t in enumerate(centers) if t <= low)
        if left == base or abs(len(base) - len(left)) > 2:
            continue
        right = tuple(i for i, t in enumerate(centers) if t >= high)
        end = max(spans[i][1] for i in left)
        start = min(spans[i][0] for i in right)
        middle = (start + end) // 2 + (880 if vertical else 0)
        if start - end >= -160 and 190 <= middle <= 810:
            yield [tuple(host.contours[i] for i in group) for group in (left, right)]


def subdivide(native, host, inner, references):
    _, boxes, spans = seams(native.ft, host.gid, inner)
    if len(host.contours) < 2:
        return ()
    # Normalize only the seam search to the parent rectangle. The actual
    # points, masks and comparison boxes all stay at native em coordinates.
    subset = [boxes[k] for k in host.contours]
    projections = [spans[k] for k in host.contours]
    start = min(a for a, b in projections)
    width = max(b for a, b in projections) - start
    if width < 270:
        return ()
    origin = -880 if inner[0] == "⿱" else 0
    scaled = [tuple(origin + round((t - start) * 1000 / width) for t in ab) for ab in projections]
    result = partition(subset, scaled, inner[0] == "⿱")
    if not result:
        return ()
    parts = [tuple(host.contours[j] for j in group) for group in result[:2]]
    ext = [bounds([boxes[j] for j in group]) for group in parts]
    if any(b[2] - b[0] < 65 or b[3] - b[1] < 65 for b in ext):
        return ()
    native.ft.set_pixel_sizes(0, 96)
    native.ft.load_glyph(host.gid, ft.FT_LOAD_NO_HINTING | ft.FT_LOAD_NO_BITMAP)
    views = [paint(native.ft.glyph.outline._FT_Outline, g) for g in parts]

    def error(images):
        if np.any((images[0] >= 128) & (images[1] >= 128)):
            return 3.0
        return sum(loss(signature(im), ref) for im, ref in zip(images, references) if ref)

    if all(references):
        best = error(views)
        if best > 0.14:
            for proposal in alternate_groups(host, subset, scaled, inner[0] == "⿱", result[0]):
                proposed_ext = [bounds([boxes[j] for j in group]) for group in proposal]
                if any(b[2] - b[0] < 65 or b[3] - b[1] < 65 for b in proposed_ext):
                    continue
                images = [paint(native.ft.glyph.outline._FT_Outline, g) for g in proposal]
                new = error(images)
                if new + 0.09 < best:
                    best, views, parts, ext = new, images, proposal, proposed_ext
        if best > 0.65:
            return ()
    if np.any((views[0] >= 128) & (views[1] >= 128)):
        return ()
    return measure(host, inner, result[-1], parts, ext, views, nested=True)


def measure(host, inner, cut, parts, ext, views, *, nested):
    children = []
    for side, view in enumerate(views):
        bg, _ = label(np.pad(view < 128, 1, constant_values=True))
        holes = int((np.bincount(bg.ravel())[2:] >= 6).sum())
        fg, _ = label(view >= 128, structure=np.ones((3, 3)))
        islands = int((np.bincount(fg.ravel())[1:] >= 6).sum())
        mask = np.asarray(Image.fromarray(view).resize((32, 32), Image.Resampling.BOX)) > 88
        ink = int.from_bytes(np.packbits(mask).tobytes(), "little")
        if not ink or not islands:
            return ()
        halo = int.from_bytes(np.packbits(maximum_filter(mask, 3)).tobytes(), "little")
        piece = Piece(
            host.edition,
            host.cp,
            host.gid,
            inner,
            side,
            cut,
            parts[side],
            ext[side],
            ext[1 - side],
            ink,
            halo,
            holes,
            islands,
        )
        if nested:
            piece.parent = host
        children.append(piece)
    return children


def collect(native, pool, descriptions, excluded_ids):
    @lru_cache(None)
    def reference(c):
        if ord(c) not in native.cmap:
            return
        gid = shape(native.hb, ord(c), LANG[native.edition[1]])
        if not gid or gid in excluded_ids:
            return
        native.ft.set_pixel_sizes(0, 96)
        native.ft.load_glyph(gid, ft.FT_LOAD_NO_HINTING | ft.FT_LOAD_NO_BITMAP)
        outline = native.ft.glyph.outline._FT_Outline
        if outline.n_contours:
            return signature(paint(outline, tuple(range(outline.n_contours))))

    result = defaultdict(list)
    for (axis, side, c), hosts in pool.items():
        inner = descriptions.read(ord(c))
        if not binary(inner) or c in inner[1:]:
            continue
        references = [reference(ch) for ch in inner[1:]]
        for host in hosts:
            if chr(host.cp) in inner[1:]:
                continue
            for piece in subdivide(native, host, inner, references):
                result[axis, side, inner[0], piece.side, inner[1 + piece.side]].append(piece)
    return result


def regional_secondary(path, region):
    """Keep unqualified readings or ones explicitly tagged for this destination."""
    import re
    import hashlib
    from local_drawing import SECONDARY, SOURCES

    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SECONDARY:
        raise ValueError("Wrong second IDS snapshot")
    valid = defaultdict(set)
    for line in raw.decode("utf-8-sig").splitlines():
        if not line.startswith("U+"):
            continue
        cp, char, *entries = line.split("\t")
        cp = int(cp[2:], 16)
        if char != chr(cp):
            continue
        for item in entries:
            match = re.fullmatch(r"([^\[\]]+)(?:\[([A-Z]+)\])?", item)
            if match and (not match[2] or SOURCES[region] in match[2]):
                valid[cp].add(match[1])
    return valid

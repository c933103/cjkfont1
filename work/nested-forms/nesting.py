"""Recover the two children of a component in its original position inside a host."""

from collections import defaultdict
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "local-forms"))

import freetype as ft
import numpy as np
from PIL import Image
from scipy.ndimage import label, maximum_filter

from local_drawing import Piece, bounds, seams
from segments import paint, partition
from plan_coverage import generic


def binary(f):
    return generic(f) and all(c not in "㇯{}[]&" and not 0xE000 <= ord(c) <= 0xF8FF for c in f[1:])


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


def subdivide(native, host, inner):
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
    if np.any((views[0] >= 128) & (views[1] >= 128)):
        return ()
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
            result[-1],
            parts[side],
            ext[side],
            ext[1 - side],
            ink,
            halo,
            holes,
            islands,
        )
        piece.parent = host
        children.append(piece)
    return children


def collect(native, pool, descriptions):
    result = defaultdict(list)
    for (axis, side, c), hosts in pool.items():
        inner = descriptions.read(ord(c))
        if not binary(inner) or c in inner[1:]:
            continue
        for host in hosts:
            if chr(host.cp) in inner[1:]:
                continue
            for piece in subdivide(native, host, inner):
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

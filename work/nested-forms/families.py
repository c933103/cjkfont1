"""Reviewed contour landmarks by component, position, style and destination."""

from nesting import bounds, seams, measure, paint, ft, np

# A landmark specifies admissible (xMin, yMin, xMax, yMax) ranges in the
# native 1000 em. All landmarks must identify distinct contours unambiguously.
# The three lower stems in SC 鼠, calibrated on 䶃, 䶈, 鼬 and their neighbours.
MOUSE = (
    ((20, 80), (-95, -45), (110, 165), (350, 440)),
    ((160, 245), (-95, -45), (245, 330), (350, 440)),
    ((325, 435), (-95, 25), (450, 590), (390, 455)),
)
RULES = {("SC", style, "⿰", 0, "鼠"): MOUSE for style in ("Sans", "SansMono", "Serif")}


def anchors(boxes, landmarks):
    indices = set()
    for landmark in landmarks:
        hits = [
            i
            for i, box in enumerate(boxes)
            if all(lo <= x <= hi for (lo, hi), x in zip(landmark, box, strict=True))
        ]
        if len(hits) != 1 or hits[0] in indices:
            return None
        indices.add(hits[0])
    return indices


def repair(native, host, landmarks):
    _, boxes, spans = seams(native.ft, host.gid, host.ids)
    required = anchors(boxes, landmarks)
    if not required:
        return ()
    if required.issubset(host.contours):
        return None
    # Reassign a single detached landmark. A doubtful partition invalidates
    # both halves. Never leave the other side available with an extra stroke.
    if len(required.difference(host.contours)) != 1:
        return ()
    group = required.union(host.contours)
    rest = set(range(len(boxes))) - group
    if not rest:
        return ()
    parts = [tuple(sorted(group)), tuple(sorted(rest))]
    if host.side:
        parts.reverse()
    ext = [bounds([boxes[i] for i in g]) for g in parts]
    if any(b[2] - b[0] < 130 or b[3] - b[1] < 130 for b in ext):
        return ()
    end = max(spans[i][1] for i in parts[0])
    start = min(spans[i][0] for i in parts[1])
    cut = (start + end) // 2 + (880 if host.ids[0] == "⿱" else 0)
    if start - end < -160 or not 190 <= cut <= 810:
        return ()
    native.ft.set_pixel_sizes(0, 96)
    native.ft.load_glyph(host.gid, ft.FT_LOAD_NO_HINTING | ft.FT_LOAD_NO_BITMAP)
    views = [paint(native.ft.glyph.outline._FT_Outline, g) for g in parts]
    if np.any((views[0] >= 128) & (views[1] >= 128)):
        return ()
    return measure(host, host.ids, cut, parts, ext, views, nested=False)


def apply(native, pool):
    style, region = native.edition
    changes = {}
    for (reg, face, *role), landmarks in RULES.items():
        if (region, style) != (reg, face):
            continue
        for host in pool.get(tuple(role), ()):
            updated = repair(native, host, landmarks)
            if updated is not None:
                if host.cp in changes:
                    raise ValueError("Conflicting component rules")
                changes[host.cp] = updated
    if changes:
        for role, items in pool.items():
            pool[role] = [
                changes[p.cp][p.side] if p.cp in changes else p
                for p in items
                if p.cp not in changes or changes[p.cp]
            ]
        print(
            native.edition,
            "repartitioned",
            [chr(cp) for cp, v in changes.items() if v],
            "excluded",
            [chr(cp) for cp, v in changes.items() if not v],
            flush=True,
        )

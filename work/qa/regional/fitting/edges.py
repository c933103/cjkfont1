"""Independently compare compiled segments with native variable endpoint contours."""

from pathlib import Path
import sys
from collections import Counter
from fontTools.ttLib import TTFont
from measure import read, write
from local_drawing import Native, shape, LANG


def verify(src, dst, on, axis, amount, side, move, strip):
    offsets = []
    for p, q in zip(src, dst, strict=True):
        delta = tuple(v - u - m for u, v, m in zip(p, q, move, strict=True))
        if delta[1 - axis]:
            raise ValueError("perpendicular movement")
        if delta[axis]:
            if delta[axis] != amount * (2 * side - 1) * (1 - 2 * axis):
                raise ValueError("unexpected displacement")
            if ((880 - p[1] if axis else p[0]) < strip) != bool(side):
                raise ValueError("wrong side")
        offsets.append(delta[axis])
    changes = 0
    for i in range(len(src)):
        j = i - 1
        if offsets[i] == offsets[j]:
            continue
        if not on[i] or not on[j]:
            raise ValueError("curve changed")
        if src[i][1 - axis] != src[j][1 - axis]:
            raise ValueError("diagonal changed")
        old = src[i][axis] - src[j][axis]
        new = dst[i][axis] - dst[j][axis]
        if abs(old) < 120 or abs(new) != abs(old) - amount or old * new <= 0:
            raise ValueError("unprotected edge")
        changes += 1
    return changes, offsets


def audit(native, folder):
    pending = {
        int(r["target"][2:], 16): r
        for r in read(folder / "recipes.tsv")
        if r["fitting"] == "shorten"
    }
    n = len(pending)
    counts = Counter()
    for path in sorted(folder.glob("*.ttf")):
        with TTFont(path) as font:
            cmap = font.getBestCmap()
            wanted = pending.keys() & cmap.keys()
            if not wanted:
                continue
            layers = {w: font.getGlyphSet(location={"wght": w}) for w in native.layers}
            for cp in sorted(wanted):
                row = pending.pop(cp)
                axis = int(row["structure"][0] == "⿱")
                known = {}
                for w, layer in layers.items():
                    g, dx = layer[cmap[cp]]._getGlyphAndOffset()
                    coords, ends, flags = g.getCoordinates(font["glyf"])
                    cursor = 0
                    for side in (0, 1):
                        slot = str(side + 1)
                        key = "source" + slot
                        gid = int(row[key + "_gid"])
                        assert (
                            shape(native.hb, int(row[key][2:], 16), LANG[native.edition[1]])
                            == gid
                        )
                        xy, ep, fl = native.coordinates(gid, w)
                        move = tuple(map(int, row["move" + slot].split(",")))
                        raw = row["strip" + slot]
                        strip, amount = (0, 0) if raw == "-" else map(int, raw.split(","))
                        shifts = []
                        modified = 0
                        for idx in map(int, row[key + "_indices"].split(",")):
                            a, b = ep[idx - 1] + 1 if idx else 0, ep[idx] + 1
                            x, y = ends[cursor - 1] + 1 if cursor else 0, ends[cursor] + 1
                            on = [v & 1 for v in fl[a:b]]
                            if on != [v & 1 for v in flags[x:y]]:
                                raise ValueError("point flags changed")
                            after = [(i + dx, j) for i, j in coords[x:y]]
                            num, changes = verify(
                                xy[a:b], after, on, axis, amount, side, move, strip
                            )
                            shifts.extend(changes)
                            modified += num
                            cursor += 1
                        if amount and (not any(shifts) or 0 not in shifts):
                            raise ValueError("strip has no effect")
                        if side in known:
                            if known[side] != (shifts, modified):
                                raise ValueError("master disagreement")
                        else:
                            known[side] = shifts, modified
                            if amount:
                                counts["straight" if modified else "whitespace"] += 1
                                counts["shorter_edges"] += modified
                            counts["edges"] += len(shifts)
                    if cursor != len(ends):
                        raise ValueError("unexpected contours")
    assert not pending
    native.font.close()
    return dict(
        edition=folder.name,
        mappings=n,
        straight=counts["straight"],
        whitespace=counts["whitespace"],
        shorter_edges=counts["shorter_edges"],
        edges=counts["edges"],
    )


if __name__ == "__main__":
    folders = sorted(p.parent for p in Path(sys.argv[1]).glob("*/recipes.tsv"))
    rows = [audit(Native(*p.name.split("-")), p) for p in folders]
    write(Path(sys.argv[2]), rows)

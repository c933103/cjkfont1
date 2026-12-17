"""Compare the Regular releases directly, independent of partition and source resolution."""

from argparse import ArgumentParser
from functools import cache
from hashlib import sha256
from pathlib import Path

from fontTools.pens.recordingPen import RecordingPen
import uharfbuzz as hb

from repertoire import ROOT, MAP, ivd, rows, uvs
from verify import equal_ink


def read(folder, family):
    result = []
    for name in ("Unicode", "Han"):
        data = hb.Blob((folder / f"CJKFont1{name}{family}-Regular.ttc").read_bytes())
        count = hb.Face(data).count
        assert count == (28 if family == "Sans" else 14)
        for start in (0, count // 2):
            result.append(
                [hb.Font(hb.Face(data, i)) for i in range(start, start + count // 2)]
            )
    return result


def check(folder, family):
    previous = read(ROOT / "CJKFont1/Unicode/0.111" / family, family)
    current = read(folder, family)

    def owners(collection):
        owner = {}
        for i, part in enumerate(collection):
            codes = set(part[0].face.unicodes)
            assert codes.isdisjoint(owner)
            owner.update(dict.fromkeys(codes, i))
            assert all(set(f.face.unicodes) == codes for f in part)
        return owner

    old, new = owners(previous), owners(current)
    assert old.keys() == new.keys()
    approved = set()
    held = set()
    for name in ("ivs", "svs"):
        for r in rows(MAP / f"{name}-gaps.tsv"):
            p = int(r["base"], 16), int(r["selector"], 16)
            (approved if r["action"] == "add" else held).add(p)
    assert len(approved) == 11473 and len(held) == 1404 and approved.isdisjoint(held)
    # Glyph data are shared per part, but address resolution is per face.
    matched = set()

    def compare(before, gid, after, to):
        record = before, gid, after, to
        if record not in matched:
            assert gid and to
            equal_ink(previous[before][0], gid, current[after][0], to)
            matched.add(record)

    def all_uvs(collection, owner):
        found = {}
        for i, f in enumerate(collection):
            for p, gid in uvs(f).items():
                assert gid and owner[p[0]] == i and p not in found, p
                found[p] = gid
        return found

    @cache
    def ink(part, gid):
        pen = RecordingPen()
        current[part][0].draw_glyph_with_pen(gid, pen)
        assert pen.value
        return sha256(repr(pen.value).encode()).digest()

    for edition, (before, after) in enumerate(zip(zip(*previous), zip(*current))):
        for c, i in old.items():
            j = new[c]
            compare(i, before[i].get_nominal_glyph(c), j, after[j].get_nominal_glyph(c))
        a, b = all_uvs(before, old), all_uvs(after, new)
        assert len(a) == 17828 and b.keys() - a.keys() == approved
        assert not b.keys() & held
        for p, gid in a.items():
            compare(old[p[0]], gid, new[p[0]], b[p])
        # Within a collection, adding a selector must not give it the
        # exact ink of a sibling. Identical cross-collection forms are OK.
        for name, records in ivd().items():
            seen = {}
            for p in sorted(records & b.keys()):
                c, v = p
                key = c, ink(new[c], b[p])
                if key in seen:
                    assert p not in approved and seen[key] not in approved, (
                        name,
                        p,
                        seen[key],
                    )
                seen[key] = p
    print(
        f"{family}: {edition+1} editions, {len(old)} scalars, {len(a)} old and {len(approved)} new pairs, {len(held)} held, {len(matched)} outline comparisons",
        flush=True,
    )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    args = cli.parse_args()
    for family in ("Sans", "Serif"):
        check(args.folder, family)

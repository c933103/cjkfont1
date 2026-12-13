"""Use the facing component to predict which local drawing belongs in a slot."""

from pathlib import Path
from functools import lru_cache
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "treatment"))
from components import key, Native, LANG, shape, apply
from charts_test import write
from treatment import Evidence, bits
from nesting import Descriptions, regional_secondary
from local_drawing import source_structures
from component_index import indexed


def code(s):
    return int(s[2:], 16)


def profile(ink, axis, i):
    # Look from the slot being filled toward the unchanged component.
    a = np.unpackbits(np.frombuffer(ink.to_bytes(128, "little"), dtype=np.uint8)).reshape(32, 32)
    if axis == "⿱":
        a = a.T
    if i:
        a = a[:, ::-1]
    # The nearest edge in each of 16 strips, then the ink mass in each strip.
    b = a.reshape(16, 2, 32)
    return np.r_[
        np.where(b.any(axis=(1, 2)), b.any(axis=1).argmax(axis=1), 32), b.sum(axis=(1, 2))
    ].astype(int)


def sources(native, inputs, cache):
    region = native.edition[1]
    local, forms, secondary = source_structures(inputs)
    d = Descriptions((local, forms, regional_secondary(inputs / "cjkvi-ids.txt", region)), region)
    raw = indexed(cache, native, local[region], secondary, interlocking=True)
    pool = {k: [p for p in v if d.read(p.cp) == p.ids] for k, v in raw.items()}
    apply(native, pool)
    return pool, d


def run(folder, baseline, inputs, cache, out):
    native = Native(*folder.name.split("-"))
    pool, _ = sources(native, inputs, cache)
    lookup = {(p.cp, p.side): p for v in pool.values() for p in v}
    hidden = {code(s) for s in key(folder / "controls.tsv")}
    aliases = {shape(native.hb, cp, lang) for cp in hidden for lang in LANG.values()} - {0}
    evidence = Evidence(native, pool, hidden, aliases)

    @lru_cache(None)
    def mask(cp, side):
        p = lookup[cp, side]
        return bits(evidence.mask(p.gid, p.contours))

    @lru_cache(None)
    def peers(axis, i, c):
        rows = []
        for p in pool[axis, i, c]:
            if p.cp in hidden or p.gid in aliases:
                continue
            partner = lookup[p.cp, 1 - i]
            rows.append((p, partner.ink, profile(partner.ink, axis, i), mask(p.cp, i)))
        return rows

    output = []
    for group, a, b, dec in [
        ("control", folder / "before.tsv", folder / "after.tsv", "control-choices.tsv"),
        (
            "addition",
            baseline / folder.name / "recipes.tsv",
            folder / "recipes.tsv",
            "choices.tsv",
        ),
    ]:
        decisions = key(folder / dec)
        prior = key(a)
        if group == "addition":
            evidence.hidden = set()
        for target, row in key(b).items():
            old = prior[target]
            d = decisions[target]
            axis, i, c = d["axis"], int(d["side"]), d["component"]
            k = "source" + str(2 - i)
            used = {
                int(r[n + "_gid"])
                for r in (row, old)
                for n in ("source1", "source2", "witness1", "witness2")
            }
            if group == "control" and used & aliases:
                raise ValueError("control leakage")
            other = lookup[code(row[k]), 1 - i]
            assert old[k] == row[k] and other.ids[2 - i] == row["structure"][2 - i]
            assert (
                row["source" + str(1 + i)] == d["chosen"]
                and old["source" + str(1 + i)] == d["prior"]
            )
            x = mask(code(d["prior"]), i)
            y = mask(code(d["chosen"]), i)
            delta = x ^ y
            q = profile(other.ink, axis, i)
            ranking = []
            for p, ink, z, m in peers(axis, i, c):
                if p.gid in used or p.ids == row["structure"]:
                    continue
                cost = int(np.abs(z - q).sum()) + (other.ink ^ ink).bit_count()
                agree = ((m ^ x) & delta).bit_count()
                ranking.append((cost, p.cp, p.gid, p.ids[2 - i], agree))
            seen = set()
            votes = []
            for cost, cp, gid, neighbour, agree in sorted(ranking):
                if gid in seen or neighbour in seen:
                    continue
                seen.update([gid, neighbour])
                votes.append((cp, agree))
            n = delta.bit_count()

            def support(v):
                return sum(5 * a >= 3 * n for _, a in v)

            near = votes[:7]
            output.append(
                dict(
                    edition=folder.name,
                    group=group,
                    target=target,
                    structure=row["structure"],
                    component=c,
                    side=i,
                    prior=d["prior"],
                    chosen=d["chosen"],
                    comparison=d["comparison"],
                    sibling=row[k],
                    pixels=n,
                    peers=len(votes),
                    global_votes=support(votes),
                    near_votes=support(near),
                    nearest=" ".join(f"U+{cp:X}/{a}" for cp, a in near) or "-",
                )
            )
    write(out / (folder.name + ".tsv"), output)
    native.font.close()


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

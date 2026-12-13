"""Test each donor swap against unrelated hidden characters sharing the slot."""

from collections import defaultdict, Counter
from functools import lru_cache
from pathlib import Path
import sys
from charts_test import read, write, REGIONS, STYLES
from components import key, unit, Native, shape, LANG, segment, apply
from local_drawing import difference
from treatment import bits


def run(prior, new, out):
    for region in REGIONS:
        output = []
        for style in STYLES:
            ed = style + "-" + region
            folder = new / ed
            native = Native(style, region)
            old = key(prior / ed / "recipes.tsv")
            current = key(folder / "recipes.tsv")
            decisions = key(folder / "choices.tsv")
            by_role = defaultdict(list)
            for r in read(folder / "controls.tsv"):
                for i, c in enumerate(r["structure"][1:]):
                    by_role[r["structure"][0], i, c].append(r)

            @lru_cache(None)
            def mask(gid, indices):
                return bits(unit(native.ft, gid, indices))

            @lru_cache(None)
            def parts(cp, form, lang):
                gid = shape(native.hb, cp, LANG[lang])
                if not gid:
                    return
                result = segment(native.ft, cp, gid, form, native.edition)
                if result and lang == region:
                    pool = {(form[0], j, c): [result[j]] for j, c in enumerate(form[1:])}
                    apply(native, pool)
                    result = tuple(ps[0] for ps in pool.values() if ps)
                if len(result) == 2:
                    return result

            @lru_cache(None)
            def comparisons(axis, i, c, other):
                matches = []
                for r in by_role[axis, i, c]:
                    cp = int(r["target"][2:], 16)
                    f = r["structure"]
                    a, b = parts(cp, f, region), parts(cp, f, other)
                    if not a or not b or a[i].gid == b[i].gid:
                        continue
                    if (
                        difference(a[i].box, b[i].box) > 70
                        or difference(a[1 - i].box, b[1 - i].box) > 85
                    ):
                        continue
                    x = mask(a[i].gid, a[i].contours)
                    y = mask(b[i].gid, b[i].contours)
                    diff = x ^ y
                    if diff.bit_count() < 96 or (x & y).bit_count() < 0.44 * max(
                        x.bit_count(), y.bit_count()
                    ):
                        continue
                    matches.append((r["target"], f, a[i].gid, b[i].gid, x, diff))
                return matches

            for cp, row in current.items():
                dec = decisions[cp]
                i = int(dec["side"])
                label = "source" + str(i + 1)

                def donor(r):
                    return mask(
                        int(r[label + "_gid"]), tuple(map(int, r[label + "_indices"].split(",")))
                    )

                before, after = donor(old[cp]), donor(row)
                used = {
                    int(r[n + "_gid"])
                    for r in (old[cp], row)
                    for n in ("source1", "source2", "witness1", "witness2")
                }
                seen = set()
                gains = []
                losses = []
                for host, f, gid, alt, x, diff in comparisons(
                    dec["axis"], i, dec["component"], dec["comparison"]
                ):
                    if f in seen or gid in used or alt in used:
                        continue
                    used.update((gid, alt))
                    seen.add(f)
                    delta = (
                        ((before ^ x) & diff).bit_count() - ((after ^ x) & diff).bit_count()
                    ) / diff.bit_count()
                    if delta > 0.04:
                        gains.append(host)
                    if delta < -0.04:
                        losses.append(host)
                status = "conflict" if losses else "repeat" if len(gains) >= 2 else "sparse"
                output.append(
                    dict(
                        edition=ed,
                        target=cp,
                        component=dec["component"],
                        prior=dec["prior"],
                        chosen=dec["chosen"],
                        comparison=dec["comparison"],
                        peers=len(seen),
                        gain=len(gains),
                        loss=len(losses),
                        status=status,
                        examples=" ".join(gains[:3]) or "-",
                        counterexample=" ".join(losses[:3]) or "-",
                    )
                )
            native.font.close()
            mask.cache_clear()
            parts.cache_clear()
            comparisons.cache_clear()
        print(region, len(output), Counter(r["status"] for r in output), flush=True)
        write(out / f"transfer-{region}.tsv", output)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

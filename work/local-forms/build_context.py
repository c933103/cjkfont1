"""Compile new regional variable studies and run blinded comparisons."""

import argparse
import tempfile
from pathlib import Path
import time
from local_drawing import (
    STYLES,
    REGIONS,
    LANG,
    Native,
    WORK,
    source_structures,
    read_targets,
    shape,
    at,
    factor,
    make_growth,
    save_font,
    partition,
)
from component_index import indexed
from compose import Composer, representatives
from check_controls import eligible_controls
from paired import score
from screen import trial
from evidence import bitmap
from contrast import compare, alternatives
from assess_release import write_rows
from export import check_trial, stamp
from plan_coverage import repertoire, generic
import freetype as ft


def test(native, structures, pool, out):
    local, _, sec = structures
    cases = {}
    for cp, f in eligible_controls(native, local, sec)[250:]:
        if alternatives(native, cp):
            cases[cp] = f
        if len(cases) == 750:
            break
    ids = {shape(native.hb, c, LANG[native.edition[1]]) for c in cases}
    exclude = set(cases) | {p.cp for ps in pool.values() for p in ps if p.gid in ids}
    roles = {(f[0], i, c) for f in cases.values() for i, c in enumerate(f[1:])}
    engine = Composer(native, representatives(native, pool, exclude, roles))
    built = {}
    for cp, f in cases.items():
        d = engine.draw(cp, f)
        if d:
            assert all(p.cp not in exclude and p.gid not in ids for p in d[:4])
            built[cp] = d
    engine.close()
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "test.ttf"
        trial(path, {cp: at(d[4], factor(native.font, 400)) for cp, d in built.items()})
        face = ft.Face(str(path))
        rows = []
        for cp in built:
            gid = shape(native.hb, cp, LANG[native.edition[1]])
            ok = score(bitmap(face, cp), bitmap(native.ft, gid, True))
            rows.append(dict(target=f"U+{cp:X}", structure=cases[cp], pass_identity_screen=ok))
        scores = compare(rows, {cp: d[:4] for cp, d in built.items()}, face, native)
        write_rows(out / "hidden.tsv", scores)
        print(
            native.edition,
            "hidden",
            len(cases),
            len(built),
            sum(r["legacy_pass"] for r in scores),
            sum(r["regional_test"] == "local preference" for r in scores),
            flush=True,
        )


def build(native, structures, pool, out, ranges):
    name = "-".join(native.edition)
    local, forms, sec = structures
    old = read_targets()
    start = time.monotonic()
    bank = representatives(native, pool, set())
    engine = Composer(native, bank)
    print(
        name,
        "supported roles",
        sum(bool(x) for x in bank.values()),
        "seconds",
        time.monotonic() - start,
        flush=True,
    )
    accepted = {}
    rows = []
    for cp in repertoire(ranges):
        if cp in native.cmap or cp in old or len(forms.get(cp, ())) != 1:
            continue
        f = next(iter(forms[cp]))
        if not generic(f) or f not in sec.get(cp, ()):
            continue
        d = engine.draw(cp, f)
        if d:
            p, u, q, v, pair, shift = d
            accepted[cp] = pair
            row = dict(target=f"U+{cp:X}", structure=f, shift=shift)
            for label, h in zip(("first", "first_parallel", "second", "second_parallel"), d[:4]):
                row[label] = f"U+{h.cp:X}"
                row[label + "_gid"] = h.gid
                row[label + "_contours"] = ",".join(map(str, h.contours))
            rows.append(row)
    engine.close()
    write_rows(out / "recipes.tsv", rows)
    print(name, "drawn", len(rows), "seconds", time.monotonic() - start, flush=True)
    compiled = set()
    for part, cps in partition(accepted):
        subset = {cp: accepted[cp] for cp in cps}
        font = make_growth(
            native,
            *native.edition,
            "Regular",
            part,
            subset,
            {},
            "CJKFont1 " + name + " Context Study",
            "TTF",
        )
        stamp(font, "0.110")
        path = save_font(font, out / (font["name"].getDebugName(6) + ".ttf"))
        check_trial(path, subset)
        from fontTools.ttLib import TTFont

        with TTFont(path) as check:
            actual = set(check.getBestCmap())
            if actual != set(subset) or actual & compiled:
                raise ValueError("Incomplete or duplicated part")
            compiled.update(actual)
    if compiled != set(accepted):
        raise ValueError("Missing compiled glyphs")
    print(name, "compiled", len(rows), "seconds", time.monotonic() - start, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("style", choices=STYLES)
    for key in ("inputs", "out", "cache"):
        p.add_argument(key, type=Path)
    p.add_argument("--regions", nargs="+", choices=REGIONS, default=REGIONS)
    p.add_argument("--ranges", type=Path, default=WORK / "coverage/han-18-ranges.txt")
    p.add_argument("--mode", choices=("test", "build", "both"), default="both")
    args = p.parse_args()
    structures = source_structures(args.inputs)
    for r in args.regions:
        n = Native(args.style, r)
        pool = indexed(args.cache, n, structures[0][r], structures[2], interlocking=True)
        dest = args.out / ("-".join(n.edition))
        dest.mkdir(parents=True, exist_ok=True)
        if args.mode != "build":
            test(n, structures, pool, dest)
        if args.mode != "test":
            build(n, structures, pool, dest, args.ranges)
        n.coordinates.cache_clear()
        n.font.close()
        del n, pool

"""Build variable studies from locally corroborated two- and three-piece layouts."""

import argparse
from collections import Counter
import csv
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import freetype as ft
from fontTools.ttLib import TTFont
from nesting import Descriptions, binary, collect, regional_secondary
from assembly import displacement
from families import apply
from fit import Adaptive
from clearance import check
from component_index import indexed
from local_drawing import (
    Native,
    REGIONS,
    STYLES,
    LANG,
    WORK,
    source_structures,
    read_targets,
    shape,
    partition,
    make_growth,
    save_font,
    at,
    factor,
)
from compose import representatives
from plan_coverage import repertoire
from export import stamp, check_trial
from paired import score
from screen import trial
from evidence import bitmap
from contrast import compare


def table(path, rows, fields=None):
    with path.open("w") as f:
        w = csv.DictWriter(
            f, fieldnames=fields or list(rows[0]), delimiter="\t", lineterminator="\n"
        )
        w.writeheader()
        w.writerows(rows)


def direct(engine, cp, f):
    d = engine.draw(cp, f)
    if d:
        shift = d[5]
        return d[:4], [displacement(f[0], t) for t in (-shift, shift)], d[4], None


def draw(engine, d, cp, mode):
    form = d.read(cp)
    if not form:
        return
    if mode == "regional" and binary(form):
        return direct(engine, cp, form)
    if mode == "nested":
        return engine.nested(cp, form, d.branches(cp))


def record(cp, d, mode, drawing):
    hosts, deltas, pair, branch = drawing[:4]
    cuts = drawing[4] if len(drawing) > 4 else []
    row = dict(
        target=f"U+{cp:X}",
        method=mode,
        structure=d.read(cp),
        fitting=("shorten" if any(cuts) else "reposition") if cuts else "baseline",
        primary="local" if cp in d.local else "unique",
        branch=branch[0] if branch else "-",
        inside=branch[1] if branch else "-",
    )
    for i in range(3):
        for j, label in enumerate(("source", "witness")):
            h = hosts[2 * i + j] if 2 * i + j < len(hosts) else None
            prefix = f"{label}{i+1}"
            row[prefix] = f"U+{h.cp:X}" if h else "-"
            row[prefix + "_gid"] = h.gid if h else "-"
            row[prefix + "_indices"] = ",".join(map(str, h.contours)) if h else "-"
        row[f"strip{i+1}"] = ",".join(map(str, cuts[i])) if i < len(cuts) and cuts[i] else "-"
        row[f"move{i+1}"] = ",".join(map(str, deltas[i])) if i < len(deltas) else "-"
    return row


def selection(native, d):
    # Freeze the sample by descriptions and code point, before evaluating fit.
    candidates = {"regional": [], "nested": []}
    for cp in sorted(native.cmap):
        if cp not in d.local:
            continue
        f = d.read(cp)
        if not f:
            continue
        if len(d.forms[cp]) > 1 and binary(f):
            candidates["regional"].append(cp)
        elif any(d.branches(cp)):
            candidates["nested"].append(cp)
    cases = {}
    for mode, values in candidates.items():
        ranked = sorted(values, key=lambda cp: sha256(f"nested-1:{cp}".encode()).digest())
        for cp in ranked[: 1200 if mode == "nested" else 250]:
            cases[cp] = mode
    ids = {shape(native.hb, c, LANG[native.edition[1]]) for c in cases}
    return cases, ids


def test(native, d, pool, out, cases, ids):
    exclude = set(cases) | {p.cp for ps in pool.values() for p in ps if p.gid in ids}
    roles = set()
    for cp, mode in cases.items():
        f = d.read(cp)
        if mode == "regional":
            roles.update((f[0], i, c) for i, c in enumerate(f[1:]))
        else:
            for i, inner, other in d.branches(cp):
                roles.add((f[0], 1 - i, other))
                roles.update((f[0], i, inner[0], j, c) for j, c in enumerate(inner[1:]))
    engine = Adaptive(native, representatives(native, pool, exclude, roles))
    built = {}
    for cp, mode in cases.items():
        result = draw(engine, d, cp, mode)
        if not result:
            f = d.read(cp)
            result = (
                engine.fit_direct(cp, f)
                if mode == "regional"
                else engine.fit_nested(cp, f, d.branches(cp))
            )
        if result:
            if any(h.cp in exclude or h.gid in ids for h in result[0]):
                raise ValueError("Leaked hidden original")
            built[cp] = result
    engine.close()
    table(out / "control-recipes.tsv", [record(cp, d, cases[cp], v) for cp, v in built.items()])
    rows = []
    scores = []
    if built:
        with TemporaryDirectory() as tmp:
            file = Path(tmp) / "test.ttf"
            ratio = factor(native.font, 400)
            trial(file, {cp: at(v[2], ratio) for cp, v in built.items()})
            face = ft.Face(str(file))
            for cp in built:
                gid = shape(native.hb, cp, LANG[native.edition[1]])
                ok = score(bitmap(face, cp), bitmap(native.ft, gid, True))
                rows.append(
                    dict(target=f"U+{cp:X}", structure=d.read(cp), pass_identity_screen=ok)
                )
            scores = compare(rows, {cp: v[0] for cp, v in built.items()}, face, native)
    detail = {int(s["target"][2:], 16): s for s in scores}
    data = [
        dict(
            method=mode,
            target=f"U+{cp:X}",
            structure=d.read(cp),
            **{k: v for k, v in detail.get(cp, {}).items() if k not in ("target", "structure")},
        )
        for cp, mode in cases.items()
    ]
    table(
        out / "controls.tsv",
        data,
        [
            "method",
            "target",
            "structure",
            "hosts",
            "legacy_pass",
            "counters_192",
            "local_share_192",
            "rival_192",
            "counters_384",
            "local_share_384",
            "rival_384",
            "regional_test",
            "topology",
        ],
    )
    print(
        native.edition,
        "controls",
        Counter(cases.values()),
        Counter(cases[cp] for cp in built),
        Counter(
            cases[cp]
            for cp, r in detail.items()
            if r["legacy_pass"] and r["topology"] == "matches"
        ),
        flush=True,
    )


def compile_parts(native, out, drawings, *, treatment=False):
    seen = set()
    for part, cps in partition(drawings):
        shapes = {cp: drawings[cp] for cp in cps}
        family = (
            "CJKFont1 "
            + " ".join(native.edition)
            + (" Treatment Study" if treatment else " Fit Study")
        )
        font = make_growth(native, *native.edition, "Regular", part, shapes, {}, family, "TTF")
        stamp(font, "0.113" if treatment else "0.112")
        path = save_font(font, out / (font["name"].getDebugName(6) + ".ttf"))
        check_trial(path, shapes)
        with TTFont(path) as check:
            result = set(check.getBestCmap())
            if result != set(shapes) or result & seen:
                raise ValueError("Wrong part repertoire")
            seen.update(result)
    if seen != set(drawings):
        raise ValueError("Missing study glyphs")


def run(native, inputs, cache, studies, ranges):
    style, region = native.edition
    out = studies / (style + "-" + region)
    out.mkdir(parents=True, exist_ok=True)
    if list(out.glob("*.ttf")):
        raise ValueError("Use a clean output directory")
    structs = source_structures(inputs)
    local = structs[0][region]
    d = Descriptions(
        (structs[0], structs[1], regional_secondary(inputs / "cjkvi-ids.txt", region)), region
    )
    original = indexed(cache, native, local, structs[2], interlocking=True)
    pool = {key: [p for p in pieces if d.read(p.cp) == p.ids] for key, pieces in original.items()}
    apply(native, pool)
    cases, ids = selection(native, d)
    pool.update(collect(native, pool, d, ids))
    test(native, d, pool, out, cases, ids)
    engine = Adaptive(native, representatives(native, pool, set()))
    prior = read_targets()
    rows = []
    drawings = {}
    for cp in repertoire(ranges):
        if cp in native.cmap or cp in prior:
            continue
        f = d.read(cp)
        if not f:
            continue
        result = None
        if binary(f):
            mode = "regional" if len(d.forms[cp]) > 1 else "direct"
            result = direct(engine, cp, f)
        if not result:
            mode = "nested"
            result = draw(engine, d, cp, mode)
        if not result and binary(f):
            mode = "regional" if len(d.forms[cp]) > 1 else "direct"
            result = engine.fit_direct(cp, f)
        if not result:
            mode = "nested"
            result = engine.fit_nested(cp, f, d.branches(cp))
        if result:
            if any(d.read(h.cp) != getattr(h, "parent", h).ids for h in result[0]):
                raise ValueError("Donor structure is not supported in this region")
            rows.append(record(cp, d, mode, result))
            drawings[cp] = result[2]
    engine.close()
    table(out / "recipes.tsv", rows)
    compile_parts(native, out, drawings)
    failed = check(out)
    rejected = [
        dict(**r, contact_weights=",".join(map(str, failed[int(r["target"][2:], 16)])))
        for r in rows
        if int(r["target"][2:], 16) in failed
    ]
    table(out / "contact-rejections.tsv", rejected, [*rows[0], "contact_weights"])
    if failed:
        rows = [r for r in rows if int(r["target"][2:], 16) not in failed]
        for cp in failed:
            del drawings[cp]
        for file in out.glob("*.ttf"):
            file.unlink()
        table(out / "recipes.tsv", rows)
        compile_parts(native, out, drawings)
        if check(out):
            raise ValueError("Contact after recompilation")
    print(native.edition, "compiled", len(rows), Counter(r["method"] for r in rows), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("style", choices=STYLES)
    p.add_argument("region", choices=REGIONS)
    for name in ("inputs", "cache", "studies"):
        p.add_argument(name, type=Path)
    p.add_argument("--ranges", type=Path, default=WORK / "coverage/han-18-ranges.txt")
    p.add_argument(
        "--treatment-from", type=Path, help="Rebuild selected pairs from an existing Fit Study"
    )
    args = p.parse_args()
    if args.treatment_from:
        from study import run_study

        run_study(
            Native(args.style, args.region),
            args.inputs,
            args.cache,
            args.treatment_from,
            args.studies,
            direct,
            record,
            table,
            compile_parts,
        )
        raise SystemExit
    run(Native(args.style, args.region), args.inputs, args.cache, args.studies, args.ranges)

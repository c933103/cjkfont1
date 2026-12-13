"""Construct a separate comparison font and a paired blind challenge per edition."""

from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import csv
import freetype as ft

from treatment import Evidence
from nesting import binary, Descriptions, regional_secondary
from families import apply
from local_drawing import shape, LANG, at, factor, source_structures
from component_index import indexed
from fit import Adaptive
from compose import representatives
from clearance import check
from screen import trial
from paired import score
from evidence import bitmap
from contrast import compare


def cases_for(native, d):
    queue = {"regional": [], "direct": []}
    for cp in sorted(native.cmap):
        if cp not in d.local or not binary(d.read(cp)):
            continue
        if len(d.forms[cp]) > 1:
            queue["regional"].append(cp)
        else:
            # Enrich the new direct sample for characters with an actual language
            # substitution. Selection uses glyph IDs only, never the outlines.
            if len({shape(native.hb, cp, v) for v in LANG.values()} - {0}) > 1:
                queue["direct"].append(cp)
    cases = {}
    for method, cps in queue.items():
        prefix, limit = ("nested-1", 250) if method == "regional" else ("stroke-1", 1250)
        ranked = sorted(cps, key=lambda cp: sha256(f"{prefix}:{cp}".encode()).digest())
        cases.update({cp: method for cp in ranked[:limit]})
    return cases


def decode(row, lookup):
    hosts = []
    moves = []
    cuts = []
    for i in (1, 2):
        for prefix in ("source", "witness"):
            name = prefix + str(i)
            p = lookup[int(row[name][2:], 16), i - 1]
            if (
                p.gid != int(row[name + "_gid"])
                or p.contours != tuple(map(int, row[name + "_indices"].split(",")))
                or p.ids[0] != row["structure"][0]
                or p.ids[i] != row["structure"][i]
            ):
                raise ValueError("Inconsistent source recipe")
            hosts.append(p)
        moves.append(tuple(map(int, row["move" + str(i)].split(","))))
        strip = row["strip" + str(i)]
        cuts.append(tuple(map(int, strip.split(","))) if strip != "-" else None)
    return tuple(hosts), moves, None, None, cuts


def evaluate(native, desc, drawings):
    if not drawings:
        return {}
    with TemporaryDirectory() as tmp:
        file = Path(tmp) / "comparison.ttf"
        ratio = factor(native.font, 400)
        trial(file, {cp: at(r[2], ratio) for cp, r in drawings.items()})
        face = ft.Face(str(file))
        rows = []
        for cp in drawings:
            gid = shape(native.hb, cp, LANG[native.edition[1]])
            ok = score(bitmap(face, cp), bitmap(native.ft, gid, True))
            rows.append(
                dict(target=f"U+{cp:X}", structure=desc.read(cp), pass_identity_screen=ok)
            )
        result = compare(rows, {cp: r[0] for cp, r in drawings.items()}, face, native)
    return {int(r["target"][2:], 16): r for r in result}


def run_study(native, inputs, cache, baseline, studies, direct, record, table, compile_parts):
    edition = "-".join(native.edition)
    out = studies / edition
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ValueError("Use an empty treatment output folder")
    local, forms, secondary = source_structures(inputs)
    region = native.edition[1]
    d = Descriptions((local, forms, regional_secondary(inputs / "cjkvi-ids.txt", region)), region)
    pool = indexed(cache, native, local[region], secondary, interlocking=True)
    pool = {k: [p for p in v if d.read(p.cp) == p.ids] for k, v in pool.items()}
    apply(native, pool)
    cases = cases_for(native, d)
    hidden = {shape(native.hb, cp, v) for cp in cases for v in LANG.values()} - {0}
    exclude = set(cases) | {p.cp for v in pool.values() for p in v if p.gid in hidden}
    evidence = Evidence(native, pool, exclude, hidden)
    bank = representatives(native, pool, exclude)
    engine = Adaptive(native, bank)
    original = {}
    changed = {}
    decisions = {}
    supported = set()
    for cp in cases:
        form = d.read(cp)
        old = direct(engine, cp, form) or engine.fit_direct(cp, form)
        if not old:
            continue
        original[cp] = old
        proposal = evidence.choose(engine, cp, form, old)
        if any(evidence.for_key((form[0], i, c)) for i, c in enumerate(form[1:])):
            supported.add(cp)
        if proposal:
            changed[cp], decisions[cp] = proposal
    engine.close()
    if any(
        h.cp in exclude or h.gid in hidden
        for r in (*original.values(), *changed.values())
        for h in r[0]
    ):
        raise ValueError("Hidden outline leaked into control")
    print(
        edition, "controls", len(cases), len(original), len(supported), len(changed), flush=True
    )

    def compile_checked(folder, drawings, methods):
        if not drawings:
            return {}
        rows = [record(cp, d, methods[cp], r) for cp, r in drawings.items()]
        table(folder / "recipes.tsv", rows)
        compile_parts(native, folder, {cp: r[2] for cp, r in drawings.items()}, treatment=True)
        return check(folder, all_rows=True)

    with TemporaryDirectory() as tmp:
        scratch = Path(tmp) / edition
        scratch.mkdir()
        failed = compile_checked(scratch, changed, cases)
    for cp in failed:
        del changed[cp]
    previous = evaluate(native, d, original)
    revised = evaluate(native, d, changed)
    data = []
    for cp, mode in cases.items():
        fields = dict(
            target=f"U+{cp:X}",
            method=mode,
            structure=d.read(cp),
            built=int(cp in original),
            rule=int(cp in supported),
            changed=int(cp in changed),
            contact=int(cp in failed),
        )
        for prefix, r in (
            ("old", previous.get(cp, {})),
            ("new", revised.get(cp, previous.get(cp, {}))),
        ):
            for name in (
                "hosts",
                "legacy_pass",
                "topology",
                "regional_test",
                "local_share_192",
                "local_share_384",
            ):
                fields[prefix + "_" + name] = r.get(name, "")
        data.append(fields)
    table(out / "controls.tsv", data)
    if decisions:
        table(out / "control-choices.tsv", list(decisions.values()))
    for name, items in (("before", original), ("after", changed)):
        if items:
            table(out / (name + ".tsv"), [record(cp, d, cases[cp], r) for cp, r in items.items()])
    # Lock the same learned evidence for proposed additions. Native control
    # glyphs are permitted again as actual donors for non-control targets only.
    for key in pool:
        evidence.for_key(key)
    evidence.hidden = set()
    engine = Adaptive(native, representatives(native, pool, set()))
    lookup = {(p.cp, p.side): p for pieces in pool.values() for p in pieces}
    selected = {}
    reasons = {}
    methods = {}
    count = 0
    with (baseline / edition / "recipes.tsv").open() as f:
        for row in csv.DictReader(f, delimiter="\t"):
            if row["method"] == "nested":
                continue
            cp = int(row["target"][2:], 16)
            form = d.read(cp)
            if form != row["structure"] or cp in native.cmap:
                raise ValueError("Wrong baseline target")
            if not any(evidence.for_key((form[0], i, c)) for i, c in enumerate(form[1:])):
                continue
            count += 1
            proposal = evidence.choose(engine, cp, form, decode(row, lookup))
            if proposal:
                selected[cp], reasons[cp] = proposal
                methods[cp] = row["method"]
    engine.close()
    contacts = compile_checked(out, selected, methods)
    if contacts:
        for cp in contacts:
            del selected[cp]
        for file in out.glob("*.ttf"):
            file.unlink()
        (out / "recipes.tsv").unlink()
        if compile_checked(out, selected, methods):
            raise ValueError("Contact after recompilation")
    if reasons:
        table(
            out / "choices.tsv",
            [dict(**r, kept=int(cp in selected)) for cp, r in reasons.items()],
        )
    table(
        out / "summary.tsv",
        [dict(edition=edition, supported=count, selected=len(selected), contact=len(contacts))],
    )
    rules = []
    for (axis, side, c), values in sorted(evidence.rules.items()):
        for rule in values:
            rules.append(
                dict(
                    axis=axis,
                    side=side,
                    component=c,
                    comparison=rule.other,
                    positive=hex(rule.positive),
                    negative=hex(rule.negative),
                    hosts=" ".join(f"U+{cp:X}" for cp in rule.examples),
                )
            )
    table(out / "rules.tsv", rules)
    print(
        edition, "supported", count, "kept", len(selected), "rejected", len(contacts), flush=True
    )

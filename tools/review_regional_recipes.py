"""Produce a review sample, a drawing inventory and the impact of changes in the Noto regional additions."""

import argparse
import csv
import hashlib
import json
import sys
from collections import defaultdict, Counter
from contextlib import ExitStack
from pathlib import Path
from fontTools.ttLib import TTFont
import uharfbuzz as hb

REGIONAL = Path(__file__).resolve().parents[1] / "work/noto-regions"
sys.path.insert(0, str(REGIONAL))
from artwork import REGIONS, STYLES, mappings
from masters import LANG, shape
from region_proof import PDFPen
from reportlab.pdfgen.canvas import Canvas

FIELDS = (
    "style",
    "target",
    "regions",
    "outline",
    "recipe",
    "structure",
    "method",
    "components",
    "donors",
    "contours",
    "regional_forms",
)
RECIPE_FIELDS = (
    "axis",
    "components",
    "first",
    "first_cut",
    "first_box",
    "second",
    "second_cut",
    "second_box",
    "method",
    "score",
    "whole",
    "sides",
)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def write_rows(name, fields, rows):
    with name.open("w", newline="") as out:
        writer = csv.DictWriter(out, fields, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def read_rows(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def font_signature(font):
    axis = [(a.axisTag, a.minValue, a.defaultValue, a.maxValue) for a in font["fvar"].axes]
    return repr(
        (axis, sorted((k, sorted(v.items())) for k, v in font["avar"].segments.items()))
    ).encode()


def drawing(font, name, axes):
    glyph = font["glyf"][name]
    if glyph.numberOfContours <= 0:
        raise ValueError(f"Expected a nonempty simple growth outline: {name}")
    signature = hashlib.sha256(axes)
    signature.update(glyph.compile(font["glyf"]))
    for variation in font["gvar"].variations.get(name, []):
        signature.update(repr((sorted(variation.axes.items()), variation.coordinates)).encode())
    for tag in ("hmtx", "vmtx"):
        signature.update(repr(font[tag][name]).encode())
    return signature.hexdigest(), glyph.numberOfContours


def inventory(root, recipes):
    entries = []
    for style in STYLES:
        with ExitStack() as stack:
            stamps = {}
            fonts = {}
            for i, r in enumerate(REGIONS):
                path = root / ("masters-" + style) / (r + ".ttf")
                fonts[r] = hb.Font(hb.Face(path.read_bytes()))
                f = stack.enter_context(TTFont(path))
                cmap = f.getBestCmap()
                expected = {
                    int(row["target"], 16) for row in recipes if int(row[style], 16) & (1 << i)
                }
                if set(cmap) != expected:
                    raise ValueError(f"{style} {r} cmap differs from its recipes")
                axes = font_signature(f)
                by_name = {name: drawing(f, name, axes) for name in f.getGlyphOrder()[1:]}
                stamps[r] = [None] + [by_name[n] for n in f.getGlyphOrder()[1:]]
            for row in recipes:
                cp = int(row["target"], 16)
                local = {}
                for reg in REGIONS:
                    gid = fonts[reg].get_nominal_glyph(cp)
                    if gid:
                        local[reg] = stamps[reg][gid]
                if not local:
                    continue
                groups = defaultdict(list)
                for reg, stamp in local.items():
                    groups[stamp].append(reg)
                    for lang in REGIONS:
                        wanted = local.get(lang, stamp)
                        for vertical in (False, True):
                            actual = shape(fonts[reg], cp, LANG[lang], vertical)
                            if stamps[reg][actual] != wanted:
                                raise ValueError(
                                    f"Wrong regional drawing: {style} {reg} U+{cp:X} {lang}"
                                )
                recipe_hash = digest("\t".join(row[k] for k in RECIPE_FIELDS).encode())
                for (outline, contours), regions in groups.items():
                    entries.append(
                        dict(
                            style=style,
                            target=f"U+{cp:04X}",
                            regions=" ".join(regions),
                            outline=outline,
                            recipe=recipe_hash,
                            structure=row["axis"],
                            method=row["method"],
                            components=" ".join(f"U+{ord(ch):04X}" for ch in row["components"]),
                            donors=" ".join("U+" + row[k] for k in ("first", "second")),
                            contours=contours,
                            regional_forms=len(groups),
                        )
                    )
    return entries


def cells(rows):
    return {
        (r["style"], r["target"], region): (r["outline"], r["recipe"])
        for r in rows
        for region in r["regions"].split()
    }


def assess(entries, earlier, donors, components):
    prior = cells(earlier) if earlier is not None else {}
    now = cells(entries)
    changes = []
    affected = defaultdict(set)
    for key in sorted(prior.keys() | now.keys()):
        if key not in now:
            reason = "removed"
        elif key not in prior:
            reason = "added" if earlier is not None else "baseline"
        elif prior[key] != now[key]:
            reason = "changed"
        else:
            continue
        if earlier is not None:
            changes.append(dict(style=key[0], target=key[1], region=key[2], change=reason))
        if key in now:
            affected[key].add(reason)
    impact = []
    for e in entries:
        matched = (donors & set(e["donors"].split())) | (components & set(e["components"].split()))
        if matched:
            for r in e["regions"].split():
                key = (e["style"], e["target"], r)
                affected[key].add("dependency")
                impact.append(
                    dict(
                        style=key[0],
                        target=key[1],
                        region=r,
                        changed_inputs=" ".join(sorted(matched)),
                    )
                )
    if earlier is None and (donors or components):
        affected = {k: v for k, v in affected.items() if "dependency" in v}
    return changes, impact, affected


def choose(entries, affected):
    strata = defaultdict(list)
    identical = defaultdict(set)
    for i, e in enumerate(entries):
        identical[e["style"], e["outline"]].add(e["target"])
        for r in e["regions"].split():
            if (e["style"], e["target"], r) in affected:
                mode = "distinct regional forms" if e["regional_forms"] > 1 else "one observed form"
                strata[e["style"], r, e["structure"], e["method"], mode].append(i)
    selected = defaultdict(set)
    for key, ids in sorted(strata.items()):

        def rank(i):
            e = entries[i]
            return digest(("|".join((*key, e["target"]))).encode())

        selected[min(ids, key=rank)].add("stable sample")
        selected[min(ids, key=lambda i: (-entries[i]["contours"], rank(i)))].add("most contours")
    conflicts = [
        dict(style=s, outline=fp, targets=" ".join(sorted(cps)))
        for (s, fp), cps in sorted(identical.items())
        if len(cps) > 1
    ]
    return selected, conflicts, len(strata)


def proof(root, path, samples):
    pages = Canvas(str(path), pagesize=(595, 842), invariant=1)
    pages.setTitle("Regional component review sample")
    faces = {}
    for start in range(0, len(samples), 12):
        pages.setFont("Helvetica-Bold", 16)
        pages.drawString(30, 804, "Regional component review")
        pages.setFont("Helvetica", 9)
        pages.drawString(
            30,
            782,
            "Each row shows one distinct drawing at the minimum, Regular and maximum weight.",
        )
        for j, label in enumerate(("Minimum", "Regular", "Maximum")):
            pages.drawCentredString(325 + j * 90, 752, label)
        for i, row in enumerate(samples[start : start + 12]):
            key = row["style"], row["regions"].split()[0]
            if key not in faces:
                name = root / ("masters-" + key[0]) / (key[1] + ".ttf")
                with TTFont(name) as source:
                    a = source["fvar"].axes[0]
                    weights = (a.minValue, 400, a.maxValue)
                faces[key] = (hb.Font(hb.Face(name.read_bytes())), weights)
            font, weights = faces[key]
            gid = font.get_nominal_glyph(int(row["target"][2:], 16))
            y = 702 - 56 * i
            pages.setFont("Helvetica", 10)
            pages.drawString(
                30, y + 14, row["target"] + "   " + row["style"] + "   " + row["regions"]
            )
            pages.setFont("Helvetica", 8)
            pages.drawString(30, y, row["selection"])
            for j, w in enumerate(weights):
                font.set_variations({"wght": w})
                pages.saveState()
                pages.translate(307 + j * 90, y)
                pages.scale(0.037, 0.037)
                p = pages.beginPath()
                font.draw_glyph_with_pen(gid, PDFPen(p))
                pages.drawPath(p, fill=1, stroke=0)
                pages.restoreState()
        pages.showPage()
    if not samples:
        pages.drawString(30, 780, "No changed drawings selected for this run.")
        pages.showPage()
    pages.save()


def codepoint(value):
    return f"U+{int(value.upper().removeprefix('U+'),16):04X}"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("masters", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--previous", type=Path, help="drawing-inventory.tsv from a previous run")
    ap.add_argument("--changed-donor", type=codepoint, action="append", default=[])
    ap.add_argument("--changed-component", type=codepoint, action="append", default=[])
    args = ap.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    recipes = mappings()
    entries = inventory(args.masters, recipes)
    old = read_rows(args.previous) if args.previous else None
    changes, impact, affected = assess(
        entries, old, set(args.changed_donor), set(args.changed_component)
    )
    selected, conflicts, buckets = choose(entries, affected)
    samples = [
        dict(entries[i], selection=", ".join(sorted(reasons)))
        for i, reasons in sorted(selected.items())
    ]
    for name, fields, rows in [
        ("drawing-inventory", FIELDS, entries),
        ("review-sample", (*FIELDS, "selection"), samples),
        ("changes", ("style", "target", "region", "change"), changes),
        ("possible-collisions", ("style", "outline", "targets"), conflicts),
        ("dependency-impact", ("style", "target", "region", "changed_inputs"), impact),
    ]:
        write_rows(args.out / (name + ".tsv"), fields, rows)
    proof(args.masters, args.out / "review-sample.pdf", samples)
    stats = dict(
        recipes=len(recipes),
        mapped_regional_instances=len(cells(entries)),
        distinct_design_records=len(entries),
        strata=buckets,
        sampled_design_records=len(samples),
        possible_collision_groups=len(conflicts),
        changed_regional_instances=len(changes),
        dependency_affected_instances=len(impact),
    )
    (args.out / "summary.json").write_text(json.dumps(stats, indent=2) + "\n")
    print(json.dumps(stats))


if __name__ == "__main__":
    main()

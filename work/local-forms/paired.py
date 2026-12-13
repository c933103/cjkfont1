"""Compare the existing constructor with one that prefers language-sensitive donor components."""

from pathlib import Path
import argparse
import tempfile
import freetype as ft

from check_controls import eligible_controls
from screen import trial
from evidence import bitmap
from chart import normalized
from assess_release import distance, counter_signature, write_rows
from local_drawing import (
    LANG,
    REGIONS,
    STYLES,
    Native,
    at,
    choose,
    corroborated,
    factor,
    shape,
    source_structures,
    split,
)
from contrast import alternatives, compare
from component_index import indexed


def localized_roles(native, pool, local, wanted, excluded):
    # Alternative contours only test whether localization affects this slot.
    # Each side and both witnesses still come exclusively from the local face.
    selected = {}
    compared = {}
    for role in sorted(wanted):
        selected[role] = []
        for piece in pool.get(role, ()):
            if piece.cp in excluded:
                continue
            if piece.cp not in compared:
                flags = set()
                for gid, regions in alternatives(native, piece.cp).items():
                    if not any(piece.ids in local[r].get(piece.cp, ()) for r in regions):
                        continue
                    other = split(native.ft, piece.cp, gid, piece.ids, native.edition)
                    if not other:
                        continue
                    for i, reference in enumerate(other):
                        flags.add((i, reference.ink))
                compared[piece.cp] = flags
            for side, ink in compared[piece.cp]:
                if side == piece.side and (ink ^ piece.ink).bit_count() >= max(
                    4, 0.04 * piece.ink.bit_count()
                ):
                    selected[role].append(piece)
                    break
    return corroborated(selected)


def score(candidate, reference):
    a, b = normalized(candidate), normalized(reference)
    return counter_signature(a) == counter_signature(b) and distance(a, b) <= 1.6


def experiment(native, structures, pool, folder, skip):
    local, _, secondary = structures
    style, region = native.edition
    eligible = eligible_controls(native, local, secondary)
    # Skip controls already used to develop the heuristic. The sample is fixed before
    # construction and authentic target images are read only after both choices freeze.
    targets = {}
    for cp, form in eligible[250:]:
        if not alternatives(native, cp):
            continue
        if skip:
            skip -= 1
            continue
        targets[cp] = form
        if len(targets) == 750:
            break
    roles = {(form[0], i, c) for form in targets.values() for i, c in enumerate(form[1:])}
    excluded = set(targets)
    withheld = {shape(native.hb, cp, LANG[region]) for cp in targets}
    excluded.update(p.cp for role in roles for p in pool.get(role, ()) if p.gid in withheld)
    usual = corroborated(pool, excluded, roles)
    local_only = localized_roles(native, pool, local, roles, excluded)
    prioritized = {role: local_only.get(role) or usual.get(role, []) for role in roles}
    variants = {"original": {}, "preferred": {}}
    for cp, form in targets.items():
        _, first = choose(native, form, usual, cp)
        if first is None:
            continue
        _, second = choose(native, form, prioritized, cp)
        variants["original"][cp] = first
        variants["preferred"][cp] = second or first
    scores = {}
    for method, entries in variants.items():
        if not entries:
            continue
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "controls.ttf"
            trial(path, {cp: at(item[4], factor(native.font, 400)) for cp, item in entries.items()})
            face = ft.Face(str(path))
            rows = []
            for cp in entries:
                gid = shape(native.hb, cp, LANG[region])
                ok = score(bitmap(face, cp), bitmap(native.ft, gid, True))
                rows.append(
                    dict(target=f"U+{cp:X}", structure=targets[cp], pass_identity_screen=ok)
                )
            scores[method] = compare(rows, {cp: d[:4] for cp, d in entries.items()}, face, native)
            write_rows(folder / (method + ".tsv"), scores[method])
    out = dict(
        edition=style + "-" + region,
        sample=len(targets),
        reconstructed=len(variants["original"]),
        changed=sum(
            a["hosts"] != b["hosts"]
            for a, b in zip(scores.get("original", []), scores.get("preferred", []))
        ),
    )
    for name in variants:
        data = scores.get(name, [])
        out[name + "_structural_pass"] = sum(
            r["legacy_pass"] and r["topology"] == "matches" for r in data
        )
        out[name + "_local"] = sum(
            r["legacy_pass"]
            and r["topology"] == "matches"
            and r["regional_test"] == "local preference"
            for r in data
        )
        out[name + "_other"] = sum(r["regional_test"] == "other preference" for r in data)
    print(out, flush=True)
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("style", choices=STYLES)
    for key in ("inputs", "out", "cache"):
        p.add_argument(key, type=Path)
    args = p.parse_args()
    structures = source_structures(args.inputs)
    rows = []
    for region in REGIONS:
        native = Native(args.style, region)
        pieces = indexed(args.cache, native, structures[0][region], structures[2])
        folder = args.out / (args.style + "-" + region)
        folder.mkdir(parents=True, exist_ok=True)
        rows.append(experiment(native, structures, pieces, folder, 750))
        native.coordinates.cache_clear()
        native.font.close()
        del native
    write_rows(args.out / (args.style + "-paired.tsv"), rows)

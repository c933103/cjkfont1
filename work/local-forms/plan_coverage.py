"""Scan the full Han target, group missing positional forms and replay the existing inventory."""

import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path
from local_drawing import (
    STYLES,
    REGIONS,
    WORK,
    Native,
    source_structures,
    read_targets,
    corroborated,
    choose,
)
from component_index import indexed
from paired import localized_roles
from masters import fingerprint


def repertoire(ranges):
    result = set()
    for line in ranges.read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        first, last = (int(n, 16) for n in line.split(".."))
        result.update(range(first, last + 1))
    return sorted(result)


def role_names(form):
    return [(form[0], i, c) for i, c in enumerate(form[1:])]


def generic(form):
    return (
        len(form) == 3
        and form[0] in "⿰⿱"
        and all(c not in "？〾" and not 0x2FF0 <= ord(c) <= 0x2FFF for c in form[1:])
    )


def scan(native, out, cache, ranges, structures):
    style, region = native.edition
    local, forms, secondary = structures
    pool = indexed(cache, native, local[region], secondary)
    bank = corroborated(pool)
    sensitive = localized_roles(native, pool, local, bank.keys(), set())
    preferred = {role: sensitive.get(role) or choices for role, choices in bank.items()}
    candidates = []
    prior = read_targets()
    summary = Counter()
    missing = defaultdict(list)
    out.mkdir(exist_ok=True, parents=True)
    with (out / "inventory.tsv").open("w") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow(
            [
                "target",
                "structure",
                "status",
                "first_host",
                "first_parallel",
                "second_host",
                "second_parallel",
            ]
        )
        for cp in repertoire(ranges):
            options = forms.get(cp, ())
            form = next(iter(options)) if len(options) == 1 else ""
            hosts = []
            if cp in native.cmap:
                status = "upstream"
            elif cp in prior:
                status = "previous inventory"
            elif not options:
                status = "no structure"
            elif len(options) > 1:
                status = "ambiguous structure"
            elif not generic(form):
                status = "other layout"
            elif form not in secondary.get(cp, ()):
                status = "needs second description"
            else:
                absent = [k for k in role_names(form) if not bank.get(k)]
                if absent:
                    status = "missing one role" if len(absent) == 1 else "missing both roles"
                    if len(absent) == 1:
                        missing[absent[0]].append(cp)
                else:
                    status, drawing = choose(native, form, bank, cp)
                    if drawing:
                        status = "awaits character comparison"
                        hosts = [f"U+{p.cp:X}" for p in drawing[:4]]
                        roles = role_names(form)
                        evidence = [bool(sensitive.get(k)) for k in roles]
                        second_hosts = []
                        if any(evidence):
                            reason, second = choose(native, form, preferred, cp)
                            if second:
                                second_hosts = [f"U+{p.cp:X}" for p in second[:4]]
                                if fingerprint(drawing[4]) == fingerprint(second[4]):
                                    reason = "same outlines"
                                else:
                                    reason = "different outlines"
                        else:
                            reason = "no contrasting pair"
                        candidates.append(
                            [
                                f"U+{cp:X}",
                                form,
                                " ".join(hosts),
                                " ".join(second_hosts),
                                int(evidence[0]),
                                int(evidence[1]),
                                reason,
                            ]
                        )
            summary[status] += 1
            writer.writerow([f"U+{cp:X}", form, status, *hosts, *([""] * (4 - len(hosts)))])
    with (out / "candidates.tsv").open("w") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow(
            [
                "target",
                "structure",
                "context_hosts",
                "contrast_hosts",
                "first_contrast",
                "second_contrast",
                "result",
            ]
        )
        writer.writerows(candidates)
    with (out / "priorities.tsv").open("w") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow(
            [
                "style",
                "region",
                "layout",
                "position",
                "component",
                "usable_hosts",
                "blocked_targets",
                "targets",
            ]
        )
        for key, cps in sorted(missing.items(), key=lambda item: (-len(item[1]), item[0])):
            axis, side, c = key
            position = ("left", "right") if axis == "⿰" else ("top", "bottom")
            writer.writerow(
                [
                    style,
                    region,
                    axis,
                    position[side],
                    c,
                    len(pool.get(key, ())),
                    len(cps),
                    " ".join(f"U+{cp:X}" for cp in cps),
                ]
            )
    print(style, region, summary, flush=True)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("style", choices=STYLES)
    for field in ("inputs", "out", "cache"):
        parser.add_argument(field, type=Path)
    parser.add_argument("--ranges", type=Path, default=WORK / "coverage/han-18-ranges.txt")
    args = parser.parse_args()
    structures = source_structures(args.inputs)
    for region in REGIONS:
        face = Native(args.style, region)
        scan(
            face,
            args.out / f"{args.style}-{region}",
            args.cache,
            args.ranges,
            structures,
        )
        face.coordinates.cache_clear()
        del face

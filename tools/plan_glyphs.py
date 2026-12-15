"""Join proposed private mappings to a release plan for review only."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path

from audit_regional_mappings import private
from glyph_sources import Master, ROOT, records

LINKS = ROOT / "work/mappings"
PROFILES = ROOT / "work/reports/future/release-profiles.tsv"


def source(row):
    return row["repertoire"], row["edition"]


def forms(field):
    return () if field == "-" else tuple(field.split())


def mapping_index(rows, available):
    """Index by source edition before considering which editions ship together."""
    index = defaultdict(dict)
    for row in rows:
        rep = source(row)
        scalar = row["scalar"]
        if not scalar.startswith("U+") or not private(int(scalar[2:], 16)):
            raise ValueError(f"{rep}: invalid private input {scalar}")
        cp = int(scalar[2:], 16)
        if cp in index[rep]:
            raise ValueError(f"{rep}: repeated private input {scalar}")
        for col in ("forms", "vertical"):
            keys = forms(row[col])
            if not row[col] or len(keys) != len(set(keys)):
                raise ValueError(f"{rep}: invalid {col} at {scalar}")
            for key in keys:
                if key not in available:
                    raise ValueError(f"{rep}: missing drawing {key} at {scalar}")
        index[rep][cp] = row
    return index


def plan(index, profiles):
    """Keep overlapping codes separate across profiles. Never choose a candidate."""
    results = defaultdict(dict)
    counts = defaultdict(Counter)
    used = set()
    for part in profiles:
        name, rep = part["profile"], source(part)
        if (name, rep) in used:
            raise ValueError(f"{name}: repeated component {rep}")
        used.add((name, rep))
        assignments = index.get(rep, {})
        missing = int(part["PUA_values"]) - len(assignments)
        if missing < 0:
            raise ValueError(f"{rep}: more rows than targeted inputs")
        counts[name]["unlinked"] += missing
        for cp, row in assignments.items():
            if cp in results[name]:
                raise ValueError(f"{name}: conflicting inputs at U+{cp:04X}")
            results[name][cp] = row
            n = len(forms(row["forms"]))
            counts[name]["multiple" if n > 1 else "single" if n else "unresolved"] += 1
    return results, counts


def unresolved(rep, edition, key, cp, reference="-"):
    return dict(repertoire=rep, edition=edition, position=key, scalar=cp,
                standard_references=reference, forms="-", vertical="-")


def cns_records(earlier, later):
    # Keep the two source positions visible even though they share one input.
    from audit_cns_editions import private_additions

    march, october = map(private_additions, (earlier, later))
    for cp, pos in sorted((march | october).items()):
        if cp in march and pos != march[cp]:
            pos += " (March alternate " + march[cp] + ")"
        yield unresolved("CNS", "2026-10-28+2026-03-18", pos, f"U+{cp:04X}")


def mappings(cns_inputs=None):
    for path in sorted(LINKS.glob("*.tsv")):
        yield from records(path)
    # Reuse existing inventories without copying them into the art directory.
    for row in records(PROFILES.with_name("gj.tsv")):
        yield unresolved("GJ", "2026-08-18", row["ID"], row["official_PUA"], row["Hanyo_Denshi_IVS"])
    if cns_inputs:
        from audit_cns_editions import audit, read_editions
        old, new = read_editions(cns_inputs, offline=True)
        audit(old, new)
        yield from cns_records(old, new)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("master")
    parser.add_argument("--cns-inputs", type=Path, help="offline inputs from audit_cns_editions.py")
    parser.add_argument("--profile", help="inspect one planned profile")
    parser.add_argument("--scalar", type=lambda s: int(s.removeprefix("U+"), 16),
                        help="show source IDs and candidate IDs for a private value")
    args = parser.parse_args()
    with Master(args.master) as master:
        index = mapping_index(mappings(args.cns_inputs), master.sources)
    selections, counts = plan(index, records(PROFILES))
    if args.profile and args.profile not in counts:
        parser.error("unknown profile")
    print("profile\tsingle\tmultiple\tunresolved\tunlinked")
    for name in ([args.profile] if args.profile else counts):
        print(name, *(counts[name][c] for c in ("single", "multiple", "unresolved", "unlinked")), sep="\t")
    if args.scalar is not None:
        for name in ([args.profile] if args.profile else counts):
            row = selections.get(name, {}).get(args.scalar)
            if row:
                print(name, *source(row), row["position"], row["scalar"], row["standard_references"],
                      row["forms"], row["vertical"], sep="\t")

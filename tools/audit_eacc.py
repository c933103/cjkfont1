"""Compare EACC private positions to the pinned Adobe-CNS1 CMap by CID."""
import argparse
from collections import defaultdict
import json
from pathlib import Path

from audit_mark_codes import cmap_mappings
from audit_regional_mappings import private, read_source
from future_conflicts import DATA


def compare(eacc, adobe):
    by_code = {}
    standard = defaultdict(set)
    for cp, cid in cmap_mappings(adobe):
        if cp in by_code:
            raise ValueError(f"Repeated Adobe input U+{cp:X}")
        by_code[cp] = cid
        if not private(cp):
            standard[cid].add(cp)

    rows = []
    for line in eacc.splitlines():
        pos, value, _, category = line.split(",", 3)
        cp = int(value, 16)
        if private(cp) and cp in by_code:
            cid = by_code[cp]
            aliases = " ".join(f"U+{x:04X}" for x in sorted(standard[cid])) or "-"
            rows.append(f"U+{cp:04X}\t{pos}\t{category}\t{cid}\t{aliases}")
    header = "private_scalar\tEACC_position\tEACC_description\tAdobe_CNS1_CID\tAdobe_nonprivate_same_CID"
    return "\n".join([header, *sorted(rows)]) + "\n"


def snapshot(cache, offline):
    def sources(filename):
        return json.loads(Path(__file__).with_name(filename).read_text(encoding="utf-8"))

    eacc, = [r for r in sources("regional_sources.json") if r["id"] == "EACC"]
    adobe, = [r for r in sources("mark_sources.json") if r["path"].endswith("/UniCNS-UTF32-H")]
    return compare(read_source(eacc, cache, offline), read_source(adobe, cache, offline))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path, help="same Git blob cache as audit_mark_codes.py")
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--output", type=Path, help="write a candidate TSV instead of comparing")
    args = parser.parse_args()
    result = snapshot(args.cache, args.offline)
    if args.output:
        args.output.write_text(result, encoding="utf-8")
    elif result != (DATA / "eacc-conflicts.tsv").read_text(encoding="utf-8"):
        raise SystemExit("EACC conflict snapshot changed")
    print(f"{len(result.splitlines()) - 1} private values common to EACC and Adobe-CNS1.")

"""Check current and retired EACC assignments against the pinned Adobe CMaps."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path

from audit_mark_codes import cmap_mappings
from audit_regional_mappings import private, read_source
from future_conflicts import DATA, read_tsv

# Numeric columns of the Library of Congress September 2004 reassessment.
# https://www.loc.gov/marc/specifications/specchar.chg9-04.html
HISTORY_SHA256 = "3a52829603fe8a08c3b8ee62ef4f3ec19216666d052f41e291235d60388011f8"


def index_cmap(adobe):
    by_code = {}
    standard = defaultdict(set)
    for cp, cid in cmap_mappings(adobe):
        if cp in by_code:
            raise ValueError(f"Repeated Adobe input U+{cp:X}")
        by_code[cp] = cid
        if not private(cp):
            standard[cid].add(cp)
    return by_code, standard


def assignments(eacc):
    by_position, current, retired = {}, {}, {}
    for line in eacc.splitlines():
        pos, value, _, category = line.split(",", 3)
        cp = int(value, 16)
        if pos in by_position or cp in current:
            raise ValueError(f"Repeated EACC position or private assignment at {pos}")
        by_position[pos] = cp
        if private(cp):
            current[cp] = (pos, category)

    history = (DATA / "eacc-2004.tsv").read_text(encoding="utf-8")
    if sha256(history.encode()).hexdigest() != HISTORY_SHA256:
        raise ValueError("Review historical EACC mappings against the 2004 reassessment")
    for row in read_tsv("eacc-2004.tsv"):
        cp = int(row["former_PUA"][2:], 16)
        pos = row["EACC_position"]
        target = int(row["current_Unicode"][2:], 16)
        if not private(cp) or cp in current or cp in retired:
            raise ValueError(f"Invalid or repeated historical EACC assignment U+{cp:X}")
        if private(target) or by_position.get(pos) != target:
            raise ValueError(f"Review EACC reassignment at {pos}")
        retired[cp] = target
    return current, retired


def compare(eacc, adobe, gb):
    current, retired = assignments(eacc)
    by_code, standard = index_cmap(adobe)
    gb_codes, gb_standard = index_cmap(gb)
    codes = current.keys() | retired.keys()
    if codes & gb_codes.keys() or not codes <= by_code.keys():
        raise ValueError("Review EACC overlaps with Adobe-GB1 and Adobe-CNS1")
    for cp, target in retired.items():
        if not standard[by_code[cp]] or target in standard[by_code[cp]]:
            raise ValueError(f"Review EACC and Adobe-CNS1 destinations at U+{cp:X}")

    # The SC-GB edition is independent even though its slots are disjoint from EACC.
    gb_private = set(filter(private, gb_codes))
    if len(gb_private) != 106 or not gb_private <= by_code.keys():
        raise ValueError("Review Adobe-GB1 private slots against Adobe-CNS1")
    for cp in gb_private:
        aliases = gb_standard[gb_codes[cp]]
        if not aliases or aliases & standard[by_code[cp]]:
            raise ValueError(f"Review Adobe-GB1 and Adobe-CNS1 aliases at U+{cp:X}")

    # Preserve the existing current-only snapshot for older audit comparisons.
    rows = []
    for cp, (pos, category) in current.items():
        cid = by_code[cp]
        aliases = " ".join(f"U+{x:04X}" for x in sorted(standard[cid])) or "-"
        rows.append(f"U+{cp:04X}\t{pos}\t{category}\t{cid}\t{aliases}")
    header = "private_scalar\tEACC_position\tEACC_description\tAdobe_CNS1_CID\tAdobe_nonprivate_same_CID"
    return "\n".join([header, *sorted(rows)]) + "\n"


def snapshot(cache, offline):
    def sources(filename):
        return json.loads(Path(__file__).with_name(filename).read_text(encoding="utf-8"))

    eacc, = [r for r in sources("regional_sources.json") if r["id"] == "EACC"]
    adobe = {Path(r["path"]).name: r for r in sources("mark_sources.json")}
    cache.mkdir(parents=True, exist_ok=True)
    inputs = (eacc, adobe["UniCNS-UTF32-H"], adobe["UniGB-UTF32-H"])
    return compare(*(read_source(item, cache, offline) for item in inputs))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path, help="same Git blob cache as audit_mark_codes.py")
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--output", type=Path, help="write a candidate current-only TSV instead of comparing")
    args = parser.parse_args()
    result = snapshot(args.cache, args.offline)
    if args.output:
        args.output.write_text(result, encoding="utf-8")
    elif result != (DATA / "eacc-conflicts.tsv").read_text(encoding="utf-8"):
        raise SystemExit("EACC conflict snapshot changed")
    print(f"EACC: {len(result.splitlines()) - 1} current and {len(read_tsv('eacc-2004.tsv'))} retired "
          "private values. All overlap Adobe-CNS1, none overlap Adobe-GB1.")

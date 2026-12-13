"""Compare source references with Unicode 18.0. No glyph-identity inference."""
import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path
import unicodedata as u

from audit_regional_mappings import edges, read_source


def references(data):
    """Expand ranges and preserve all source IDs per scalar and vice versa."""
    result = defaultdict(set)
    for row in data.splitlines():
        span, *values = row.split()
        limits = [int(s, 16) for s in span.split("..")]
        for cp in range(limits[0], limits[-1] + 1):
            for value in values:
                result[value].add(cp)
    return result


def dictionary_id(key):
    # CJKVI encodes primes as .1 and .2 and uses four digits for the supplement.
    head, primes = key.split(".")
    number = "H%03d" % int(head[2:]) if head.startswith("DH") else head[1:]
    return number + "'" * int(primes)


def compare(data, output, review):
    output.writerow(["inventory", "measure", "count"])
    review.writerow(["source", "key", "reason"])
    for key in sorted(data):
        if not key.startswith("k"):
            continue
        refs = references(data[key])
        if key.startswith("kIRG_"):
            groups = defaultdict(int)
            for ref in refs:
                groups[ref.split("-")[0]] += 1
            for group, count in sorted(groups.items()):
                output.writerow([key, group + " references", count])
        elif key != "kMorohashi":
            output.writerow([key, "distinct position references", len(refs)])

    mor = references(data["kMorohashi"])
    indexed = {key.split(":")[0] for key in mor}
    variants = {key.split(":")[0] for key in mor if ":" in key}
    records = {dictionary_id(row.split()[0]): row for row in data["DaiKanwa"].splitlines()}
    output.writerow(["kMorohashi", "distinct identifiers", len(indexed)])
    output.writerow(["kMorohashi", "identifiers with selector references", len(variants)])
    output.writerow(["CJKVI", "dictionary identifiers", len(records)])
    output.writerow(["CJKVI", "identifier matches in kMorohashi", len(indexed & records.keys())])
    with_ucs = sum("U+" in records[k].split("#")[0] for k in records.keys() - indexed)
    output.writerow(["CJKVI", "unmatched IDs with explicit UCS before comments", with_ucs])
    for main, ids, other in (("CJKVI", records.keys(), indexed), ("Unihan", indexed, records.keys())):
        output.writerow([main, "unmatched dictionary identifiers", len(ids - other)])
        for key in sorted(ids - other):
            review.writerow([main, key, "unmatched ID, check edition and editorial notes"])

    table = references(data["kIRG_TSource"])
    hits = 0
    for key, _ in edges("CNS15", data["CNS15"]):
        plane, cell = key.split("-")
        ref = f"T{int(plane):X}-{cell}"
        if ref in table:
            hits += 1
            review.writerow(["CNS15", key, "candidate " + ref + " " +
                             " ".join(f"U+{cp:X}" for cp in sorted(table[ref]))])
    output.writerow(["CNS15", "position matches in T sources", hits])

    for profile in ("EACC-ideographs", "CCCII", "HKIUG"):
        key = "EACC" if profile == "EACC-ideographs" else profile
        codes = [int(v, 16) for _, v in edges(profile, data[key])]
        invalid = sum(u.category(chr(cp)) in ("Cn", "Co", "Cs") for cp in codes)
        output.writerow([profile, "unassigned, private or surrogate outputs", invalid])
    for name in ("EACC", "CCCII"):
        table = references(data["k" + name])
        source = data[name]
        if name == "EACC":
            name = "EACC-ideographs"
        mappings = dict(edges(name, source))
        output.writerow([name, "source positions in snapshot", len(mappings)])
        output.writerow([name, "same positions in Unihan", len(mappings.keys() & table.keys())])
        same = sum(int(cp, 16) in table.get(pos, ()) for pos, cp in mappings.items())
        output.writerow([name, "position and scalar agree", same])

    # Count only decoded two-byte ideographs, not four-byte GB or three-byte EUC.
    for codec in ("gb2312", "gbk", "gb18030", "cp950", "cp932", "euc_kr"):
        positions = []
        for lead in range(0x81, 0xFF):
            for trail in range(0x40, 0xFF):
                try:
                    value = bytes((lead, trail)).decode(codec)
                except UnicodeDecodeError:
                    continue
                if len(value) == 1 and u.name(value, "").startswith(
                    ("CJK UNIFIED IDEOGRAPH-", "CJK COMPATIBILITY IDEOGRAPH-")
                ):
                    positions.append(value)
        output.writerow([codec, "two-byte Han positions", len(positions)])
        output.writerow([codec, "distinct two-byte Han outputs", len(set(positions))])

    # Missing fields are not proof of absence from later versions of Unicode.
    cb = list(csv.DictReader(data["CBETA"].splitlines(), delimiter="\t"))
    output.writerow(["CBETA", "blank unicode field", sum(not row["unicode"] for row in cb)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    cache = args.output / "cache"
    cache.mkdir(parents=True, exist_ok=True)
    data = {}
    for manifest in ("unihan_sources.json", "regional_sources.json"):
        items = json.loads(Path(__file__).with_name(manifest).read_text(encoding="utf-8"))
        for item in items:
            if manifest == "unihan_sources.json" or item["id"] in ("CNS15", "CBETA", "EACC", "CCCII", "HKIUG"):
                data[item["id"]] = read_source(item, cache, args.offline)
    with (args.output / "unihan-counts.tsv").open("w", encoding="utf-8", newline="") as summary, \
            (args.output / "unihan-review.tsv").open("w", encoding="utf-8", newline="") as review:
        compare(data, csv.writer(summary, delimiter="\t", lineterminator="\n"),
                csv.writer(review, delimiter="\t", lineterminator="\n"))


if __name__ == "__main__":
    main()

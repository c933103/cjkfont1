"""Compare pinned source rows with generated Unicode targets without changing text."""
import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import re

from audit_regional_mappings import edges, private, read_source
from unicode_targets import points, table


def inventory(path):
    with path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            if row["group"] == "text":
                return {x for span in row["inclusive_hex_ranges"].split() for x in points(span)}
    raise ValueError(path)


def compare(out, cache, offline):
    stable, draft = [inventory(out / f"targets-{v}.tsv") for v in ("18.0.0", "dev")]
    refs = defaultdict(set)
    with (out / "references.tsv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            if row["property"] == "kIRG_TSource":
                refs[row["reference"]].add((int(row["scalar"], 16), row["status"]))
    cache.mkdir(parents=True, exist_ok=True)
    data = {item["id"]: read_source(item, cache, offline) for item in
            json.loads(Path(__file__).with_name("regional_sources.json").read_text())}
    # Direct Unicode field only. A normalized substitute may erase the intended form.
    cb = {row["ID"]: row["unicode"] for row in
          csv.DictReader(data["CBETA"].splitlines(), delimiter="\t")}
    gj = dict(re.findall(r"'(GJ\d+)': \{[^}]*?'b': 'U\+([0-9A-F]+)'", data["DWPI"]))
    report, review = [], []
    owners = defaultdict(set)
    for name, raw in data.items():
        rows = [(key, int(value, 16)) for key, value in edges(name, raw)]
        forward, reverse = defaultdict(set), defaultdict(set)
        for key, cp in rows:
            forward[key].add(cp)
            reverse[cp].add(key)
            if private(cp):
                owners[cp].add((name, key))
        stats = Counter()
        for key, cp in rows:
            candidates, route = set(), "direct"
            if name == "CNS15":
                plane, cell = key.split("-")
                candidates = {p for p, status in refs[f"T{int(plane):X}-{cell}"]
                              if status != "stable"}
                route = "position"
            elif name == "CBETA" and cb[key]:
                candidates, route = {int(cb[key], 16)}, "catalogue"
            elif name == "DWPI" and key in gj:
                candidates, route = {int(gj[key], 16)}, "substitute"
            elif private(cp):
                route = "private"
            else:
                candidates.add(cp)
            state = ("unresolved" if not candidates else "stable" if candidates <= stable
                     else "draft" if candidates <= draft else "outside")
            stats[state] += 1
            if private(cp):
                stats["private"] += 1
            ambiguous = len(forward[key]) > 1 or len(reverse[cp]) > 1
            stats["ambiguous"] += ambiguous
            if private(cp) or ambiguous or state != "stable":
                review.append((name, key, f"{cp:04X}", route, state,
                               " ".join(f"{p:04X}" for p in sorted(candidates)),
                               len(forward[key]), len(reverse[cp])))
        report.append((name, len(rows), *(stats[k] for k in
                      ("private", "ambiguous", "stable", "draft", "outside", "unresolved"))))
    table(out / "legacy-candidates.tsv",
          "profile rows private_rows ambiguous_rows stable draft_only outside no_candidate", report)
    table(out / "legacy-review.tsv",
          "profile source mapped route state candidates outputs_per_id ids_per_output", review)
    table(out / "private-conflicts.tsv", "scalar assignments",
          ((f"{cp:04X}", " ".join(f"{s}/{key}" for s, key in sorted(ids)))
           for cp, ids in sorted(owners.items()) if len({s for s, key in ids}) > 1))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    compare(args.output, args.cache or args.output / "cache", args.offline)

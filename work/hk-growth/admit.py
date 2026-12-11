"""Apply comparison and topology checks to compiled candidates and record all decisions."""

import argparse
import csv
import gzip
from collections import defaultdict
from pathlib import Path


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f, delimiter="\t"))


def write(path, rows):
    with path.open("w") as f:
        w = csv.DictWriter(f, list(rows[0]), delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def admit(recipes, audit, chart, hosts, older, out):
    records = read(audit)
    drawings = read(recipes)
    forms = read(chart)
    checked = {r["target"]: r for r in records}
    sources = defaultdict(list)
    for r in forms:
        sources[r["target"]].append(r)
    kept = []
    decisions = []
    for r in drawings:
        cp = "U+" + r["target"]
        tests = checked[cp]
        reasons = []
        if tests["whole_distance_px"]:
            if tests["counters_font"] != tests["counters_witness"]:
                reasons.append("BabelStone enclosure count differs")
            if float(tests["margin_px"] or "-1") <= 0:
                reasons.append("BabelStone comparator ties or wins")
        matches = [
            s
            for s in sources[cp]
            if s["drawing_counters"] == s["chart_counters"]
            and float(s["margin_against_foil_px"] or "-1") > 0
        ]
        if not matches:
            reasons.append("no Unicode source form passes both enclosure and comparator checks")
        if not reasons:
            kept.append(r)
        decisions.append(
            dict(
                target=cp,
                decision="held" if reasons else "released",
                discovery_reference=r["discovery_reference"],
                chart_sources_passing=" ".join(s["source"] for s in matches),
                reason=" / ".join(reasons),
            )
        )
    write(out / "recipes.tsv", kept)
    evidence = out / "evidence"
    evidence.mkdir(exist_ok=True)
    status = {d["target"]: d["decision"] for d in decisions}

    def archived(name, rows):
        # Compression is deterministic. Release downloads expose normal text.
        tmp = evidence / name
        write(tmp, rows)
        tmp.with_suffix(".tsv.gz").write_bytes(gzip.compress(tmp.read_bytes(), mtime=0))
        tmp.unlink()

    def tag(rows):
        return [dict(r, selection=status.get(r["target"], "previously released")) for r in rows]

    archived("HK-character-audit.tsv", tag(records))
    archived("HK-Unicode-source-comparisons.tsv", tag(forms))
    archived("HK-addition-decisions.tsv", decisions)
    archived("HK-positional-exemplars.tsv", tag(read(hosts)))
    archived("HK-original-92-exemplars.tsv", read(older))
    print(len(kept), "released;", len(decisions) - len(kept), "held")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for n in ("recipes", "audit", "chart", "hosts", "older", "out"):
        p.add_argument(n, type=Path)
    a = p.parse_args()
    admit(**vars(a))

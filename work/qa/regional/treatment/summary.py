"""Link proposed replacements to both blind tests and independent regional figures."""

import sys
from pathlib import Path
from collections import Counter, defaultdict
from charts_test import read, write, REGIONS, STYLES


def key(edition, row):
    return edition, row["axis"], row["side"], row["component"], row["comparison"]


def passes(r, m):
    return r[m + "_legacy_pass"] == "True" and r[m + "_topology"] == "matches"


def effect(r):
    if passes(r, "old") and not passes(r, "new"):
        return "loss"
    if not all(r[m + "_local_share_" + s] for m in ("old", "new") for s in ("192", "384")):
        return "unclear"
    gain = [
        round(10000 * (float(r["new_local_share_" + s]) - float(r["old_local_share_" + s])))
        for s in ("192", "384")
    ]
    if min(gain) < -400:
        return "loss"
    if min(gain) > 400 and passes(r, "new"):
        return "gain"
    return "unclear"


def guard(tests):
    if any(effect(r) == "loss" for r in tests):
        return "conflict"
    neighbours = {r["structure"] for r in tests if effect(r) == "gain"}
    return "repeat" if len(neighbours) >= 2 else "sparse"


def total(out, name, rows):
    counts = {k: sum(r[k] for r in rows) for k in rows[0] if k != "edition"}
    write(out / name, rows + [dict(edition="TOTAL", **counts)])
    print(name, counts)


def run(studies, out):
    evidence = defaultdict(list)
    changes = defaultdict(list)
    controls = []
    candidates = []
    outcomes = Counter()
    validation = Counter()
    decisions = []
    for region in REGIONS:
        chart = {(r["edition"], r["target"]): r for r in read(out / f"charts-{region}.tsv")}
        for style in STYLES:
            ed = style + "-" + region
            p = studies / ed
            data = read(p / "controls.tsv")
            edits = [r for r in data if r["changed"] == "1"]
            choices = {r["target"]: r for r in read(p / "control-choices.tsv")}
            for r in edits:
                evidence[key(ed, choices[r["target"]])].append(r)
                outcomes[r["old_regional_test"], r["new_regional_test"]] += 1

            def n(m, status):
                return sum(r[m + "_regional_test"] == status for r in edits)

            controls.append(
                dict(
                    edition=ed,
                    hidden=len(data),
                    built=sum(int(r["built"]) for r in data),
                    rule=sum(int(r["rule"]) for r in data),
                    changes=len(edits),
                    contacts=sum(int(r["contact"]) for r in data),
                    old_local=n("old", "local preference"),
                    new_local=n("new", "local preference"),
                    old_other=n("old", "other preference"),
                    new_other=n("new", "other preference"),
                    ink_gain=sum(not passes(r, "old") and passes(r, "new") for r in edits),
                    ink_loss=sum(passes(r, "old") and not passes(r, "new") for r in edits),
                )
            )
            for r in edits:
                tests = evidence[key(ed, choices[r["target"]])]
                peers = [x for x in tests if x["structure"] != r["structure"]]
                if guard(peers) == "repeat":
                    validation[effect(r)] += 1
            summary = read(p / "summary.tsv")[0]
            selected = [r for r in read(p / "choices.tsv") if r["kept"] == "1"]
            assert len(selected) == int(summary["selected"])
            counts = Counter()
            for r in selected:
                ref = chart[ed, r["target"]]
                k = key(ed, r)
                changes[k].append(r)
                status = guard(evidence[k])
                counts[status] += 1
                if ref["evidence"] == "regional":
                    counts["regional"] += 1
                    counts["passed"] += ref["after"] == "pass"
                    counts["fixed"] += ref["before"] != "pass" and ref["after"] == "pass"
                    counts["lost"] += ref["before"] == "pass" and ref["after"] != "pass"
                if (
                    status == "repeat"
                    and ref["evidence"] == "regional"
                    and ref["after"] == "pass"
                ):
                    decisions.append(
                        dict(
                            edition=ed,
                            target=r["target"],
                            component=r["component"],
                            axis=r["axis"],
                            side=r["side"],
                            source=ref["source"],
                            old=r["prior"],
                            new=r["chosen"],
                            witness=r["witness"],
                            controls=" ".join(
                                x["target"] for x in evidence[k] if effect(x) == "gain"
                            ),
                        )
                    )
                    counts["shortlist"] += 1
            candidates.append(
                dict(
                    edition=ed,
                    rules=len(read(p / "rules.tsv")),
                    supported=int(summary["supported"]),
                    changed=len(selected),
                    contacts=int(summary["contact"]),
                    regional=counts["regional"],
                    regional_pass=counts["passed"],
                    regional_gain=counts["fixed"],
                    regional_loss=counts["lost"],
                    conflict=counts["conflict"],
                    sparse=counts["sparse"],
                    repeat=counts["repeat"],
                    shortlist=counts["shortlist"],
                )
            )
    ranked = []
    for k, v in sorted(changes.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        ed, axis, side, c, contrast = k
        group = evidence[k]
        ranked.append(
            dict(
                edition=ed,
                axis=axis,
                side=side,
                component=c,
                contrast=contrast,
                affected=len(v),
                status=guard(group),
                gains=" ".join(r["target"] for r in group if effect(r) == "gain") or "-",
                losses=" ".join(r["target"] for r in group if effect(r) == "loss") or "-",
            )
        )
    write(out / "families.tsv", ranked)
    write(out / "shortlist.tsv", decisions)
    total(out, "controls.tsv", controls)
    total(out, "candidates.tsv", candidates)
    print("Pairs", outcomes, "Leave out same structure", validation, "Families", len(ranked))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

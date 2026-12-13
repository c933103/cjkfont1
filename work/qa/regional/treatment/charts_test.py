"""Blindly select the same chart source for both versions of each replacement."""

from collections import defaultdict
import sqlite3
import zlib
import sys
from pathlib import Path
import csv
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "nested"))
from charts import index, source_region, features, counter_signature, distance
from local_drawing import REGIONS, STYLES


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f, delimiter="\t"))


def write(path, rows):
    with path.open("w") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def verdict(im, ref):
    if ref is None:
        return "unknown", "-"
    delta = distance(im, ref)
    status = (
        "enclosures"
        if counter_signature(im) != counter_signature(ref)
        else "distance" if delta > 1.6 else "pass"
    )
    return status, round(delta, 4)


def run(prior, new, inputs, db, out):
    out.mkdir(parents=True, exist_ok=True)
    wanted = {int(r["target"][2:], 16) for p in new.glob("*/recipes.tsv") for r in read(p)}
    index(inputs, db, wanted)
    ref = defaultdict(list)
    with sqlite3.connect(db) as con:
        for cp, s, c, p, raw in con.execute(
            "SELECT * FROM reference ORDER BY cp,label,chart,page"
        ):
            if cp in wanted:
                ref[cp].append(
                    (
                        s,
                        c,
                        p,
                        np.frombuffer(zlib.decompress(raw), dtype="uint8").reshape((88, 88)),
                    )
                )
    for region in REGIONS:
        result = []
        for style in STYLES:
            ed = style + "-" + region
            decisions = {
                int(r["target"][2:], 16): r
                for r in read(new / ed / "choices.tsv")
                if r["kept"] == "1"
            }
            after = {int(r["target"][2:], 16): r for r in read(new / ed / "recipes.tsv")}
            before = {
                int(r["target"][2:], 16): r
                for r in read(prior / ed / "recipes.tsv")
                if int(r["target"][2:], 16) in after
            }
            a, b = (
                features((root / ed).glob("*.ttf"), True, after.keys()) for root in (prior, new)
            )
            assert a.keys() == b.keys() == after.keys() == before.keys() == decisions.keys()
            for cp, r in after.items():
                decision = decisions[cp]
                slot = int(decision["side"]) + 1
                fields = [
                    k
                    for k in r
                    if k != "fitting"
                    and not (k.startswith(f"source{slot}") or k.startswith(f"witness{slot}"))
                ]
                assert all(r[k] == before[cp][k] for k in fields)
                # A new pairing gets the reposition strategy label even with no
                # additional movement. The explicit shifts and strip widths are identical.
                assert r["fitting"] == before[cp]["fitting"] or (
                    before[cp]["fitting"],
                    r["fitting"],
                ) == ("baseline", "reposition")
                assert (
                    before[cp][f"source{slot}"] == decision["prior"]
                    and r[f"source{slot}"] == decision["chosen"]
                )
                local = [v for v in ref[cp] if source_region(v[0]) == region]
                options = local or ref[cp]
                label, chart, page, img = options[0] if options else ("-", "-", "-", None)
                old, d0 = verdict(a[cp], img)
                new_status, d1 = verdict(b[cp], img)
                result.append(
                    dict(
                        edition=ed,
                        target=r["target"],
                        component=decision["component"],
                        side=decision["side"],
                        axis=decision["axis"],
                        source=label,
                        chart=chart,
                        page=page,
                        evidence="regional" if local else "identity" if options else "absent",
                        before=old,
                        after=new_status,
                        old_distance=d0,
                        new_distance=d1,
                    )
                )
        write(out / f"charts-{region}.tsv", result)
        print(region, len(result), flush=True)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

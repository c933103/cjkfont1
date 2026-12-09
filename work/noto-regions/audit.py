"""Audit actual build reports against the cloned sources and prior public release."""

import csv, json, sys
from pathlib import Path
import uharfbuzz as hb
from artwork import HERE, STYLES, REGIONS, WEIGHTS, collection, face_index, mappings
from release_fonts import han, PREFIX


def main(reports, prior, dest):
    allowed = han()
    assert len(allowed) == 102999
    recipes = mappings()
    upstream = set()
    released = set()
    previous = set()
    for p in prior.glob("*.otf"):
        previous.update(hb.Face(p.read_bytes()).unicodes)
    rows = []
    additions = {}
    for style in STYLES:
        data = collection(style).read_bytes()
        for weight in [*WEIGHTS[style], "Variable"]:
            entries = json.loads((reports / (f"{PREFIX}-{style}-{weight}.json")).read_text())
            assert [x["region"] for x in entries] == list(REGIONS)
            for i, e in enumerate(entries):
                r = REGIONS[i]
                orig = set(hb.Face(data, face_index(style, r)).unicodes)
                upstream.update(orig)
                past = set(orig)
                if (style, r, weight) == ("Serif", "HK", "Regular"):
                    past = set(
                        hb.Face((prior / "CJKFont1SerifHK-Regular.otf").read_bytes()).unicodes
                    )
                growth = {
                    int(row["target"], 16) for row in recipes if int(row[style], 16) & (1 << i)
                }
                new = past | growth
                released.update(new)
                assert len(new) == e["total_nominal"] and len(new & allowed) == e["released_han"]
                assert set(int(cp, 16) for cp in e["added_han"]) == (new - orig) & allowed
                if weight == "Regular":
                    additions[style, r] = (new - orig) & allowed
                assert e["net_new_han"] == len((new - past) & allowed)
                rows.append(
                    [
                        style,
                        r,
                        weight,
                        len(orig & allowed),
                        len(past & allowed),
                        len(new & allowed),
                        len((new - past) & allowed),
                        len(allowed - new),
                        len(new),
                    ]
                )
    previous.update(upstream)
    old = previous & allowed
    new = released & allowed
    assert old <= new
    counts = [len(upstream & allowed), len(old), len(new), len(new - old), len(allowed - new)]
    rows.append(["All", "All", "union", *counts, len(released)])
    dest.mkdir(parents=True, exist_ok=True)
    with (dest / "COVERAGE.csv").open("w") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "family",
                "region",
                "weight",
                "cloned_han",
                "preceding_han",
                "released_han",
                "net_added_han",
                "target_han_missing",
                "released_nominal_scalars",
            ]
        )
        writer.writerows(rows)
    with (dest / "ADDED-HAN.tsv").open("w") as f:
        writer = csv.writer(f, delimiter="\t")
        writer.writerow(["codepoint", "already_in_v0.102_union", *STYLES])
        for cp in sorted(new - (upstream & allowed)):
            faces = {style: set() for style in STYLES}
            for row in rows:
                if row[2] != "Regular":
                    continue
                s, r = row[:2]
                if cp in additions[s, r]:
                    faces[s].add(r)
            writer.writerow(
                [
                    f"U+{cp:04X}",
                    int(cp in old),
                    *[" ".join(r for r in REGIONS if r in faces[s]) for s in STYLES],
                ]
            )
    print("Distinct Han: upstream, previous, released, net increase, missing", counts)


if __name__ == "__main__":
    reports, prior, dest = map(Path, sys.argv[1:])
    main(reports, prior, dest)

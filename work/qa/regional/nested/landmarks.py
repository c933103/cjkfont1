"""Audit all left-side SC 鼠 sources and witnesses against the three lower stems."""

from pathlib import Path
import sys
import csv

from summary import read, STYLES
from families import anchors, MOUSE, seams
from local_drawing import Native, shape, LANG


def run(previous, current, previous_screen, current_screen, output):
    scores = [
        {(r["edition"], r["target"]): r["screen"] for r in read(path)}
        for path in (previous_screen, current_screen)
    ]
    rows = []
    for style in STYLES:
        edition = style + "-SC"
        native = Native(style, "SC")
        cache = {}

        def audit(folder):
            found = {}
            for r in read(folder / edition / "recipes.tsv"):
                if not r["structure"].startswith("⿰鼠"):
                    continue
                if r["branch"] == "0":
                    raise ValueError("audit does not handle splitting 鼠 itself")
                slot = "3" if r["method"] == "nested" else "1"
                result = []
                for name in ("source" + slot, "witness" + slot):
                    cp = int(r[name][2:], 16)
                    gid = int(r[name + "_gid"])
                    if gid not in cache:
                        assert shape(native.hb, cp, LANG["SC"]) == gid
                        _, boxes, _ = seams(native.ft, gid, "⿰")
                        cache[gid] = anchors(boxes, MOUSE)
                    if not cache[gid]:
                        raise ValueError("unrecognized stroke geometry")
                    indices = set(map(int, r[name + "_indices"].split(",")))
                    result += [r[name], "complete" if cache[gid] <= indices else "missing"]
                found[r["target"]] = result
            return found

        old = audit(previous)
        new = audit(current)
        for target in sorted(old.keys() | new.keys()):
            if "missing" in new.get(target, []):
                raise ValueError((edition, target, "stems missing"))
            rows.append(
                [
                    edition,
                    target,
                    *old.get(target, ["-"] * 4),
                    *new.get(target, ["-"] * 4),
                    *(table.get((edition, target), "-") for table in scores),
                ]
            )
        native.font.close()
    with output.open("w") as stream:
        w = csv.writer(stream, delimiter="\t", lineterminator="\n")
        w.writerow(
            [
                "edition",
                "target",
                *[
                    stage + "_" + field
                    for stage in ("old", "new")
                    for field in ("source", "stems", "witness", "witness_stems")
                ],
                "old_screen",
                "new_screen",
            ]
        )
        w.writerows(rows)
    print(
        "old",
        sum(r[2] != "-" for r in rows),
        "new",
        sum(r[6] != "-" for r in rows),
        "old missing source",
        sum(r[3] == "missing" for r in rows),
        "old missing either",
        sum("missing" in r for r in rows),
        "recovered",
        sum(r[3] == "missing" and r[7] == "complete" for r in rows),
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

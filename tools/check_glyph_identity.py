"""Check source structures and diagnostic features in native HK pixel glyphs."""

import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
PRIMARY = "cc2a0a97e6a51ed6ebe59870ef2af66e83f3c3c27387d79b4441bb2d791d78b1"
SECONDARY = "bfc70a8c09f9f5616ebf0543bd6681e67314e9f7ae2307e5ae8c6f15bdc5c6a6"
REGIONS = ("JP", "KR", "SC", "TC", "HK")


def read_tsv(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def ids(path, checksum, primary):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != checksum:
        raise ValueError(f"Unexpected IDS source revision: {path}")
    result = {}
    for line in raw.decode("utf-8-sig").splitlines():
        if not line.startswith("U+"):
            continue
        scalar, char, *items = line.split("\t")
        cp = int(scalar[2:], 16)
        if len(char) != 1 or ord(char) != cp:
            continue  # Some CJKVI records are variation sequences.
        values = set()
        for item in items:
            if primary:
                m = re.fullmatch(r"\^(.+)\$(?:\(.*\))?", item)
                if m:
                    values.add(m[1])
            else:
                values.add(re.sub(r"(?:\[[^\]]*\])+$", "", item))
        result[cp] = values
    return result


def structure_contract(row, primary):
    axis = row["axis"]
    parts = row["components"]
    cp = int(row["target"], 16)
    if axis not in ("⿰", "⿱") or len(parts) != 2 or primary.get(cp) != {axis + parts}:
        return "target structure or operand order"
    for i, field in enumerate(("first", "second")):
        forms = primary.get(int(row[field], 16), set())
        if not forms or any(len(f) != 3 or f[0] != axis or f[i + 1] != parts[i] for f in forms):
            return "wrong or ambiguous " + field + " donor operand"
    return ""


def structure_audit(primary, secondary, out):
    counts = Counter()
    failures = 0
    total = 0
    with (out / "structure-evidence.tsv").open("w") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(
            ("target", "recipe", "primary_error", "second_source", "second_source_forms")
        )
        for row in read_tsv(ROOT / "work/noto-regions/recipes.tsv"):
            cp = int(row["target"], 16)
            expected = row["axis"] + row["components"]
            reason = structure_contract(row, primary)
            forms = secondary.get(cp, set())
            if not forms:
                status = "unlisted"
            elif forms == {expected}:
                status = "exact"
            elif expected in forms:
                status = "matching alternative"
            else:
                status = "different description"
            writer.writerow((f"U+{cp:04X}", expected, reason, status, " ".join(sorted(forms))))
            total += 1
            failures += bool(reason)
            counts[status] += 1
    return dict(recipes=total, primary_errors=failures, second_source=dict(counts))


def groups(points, diagonal):
    unseen = set(points)
    clusters = []
    steps = ((1, 0), (-1, 0), (0, 1), (0, -1))
    if diagonal:
        steps += ((1, 1), (1, -1), (-1, 1), (-1, -1))
    while unseen:
        region = {unseen.pop()}
        todo = list(region)
        while todo:
            x, y = todo.pop()
            for dx, dy in steps:
                point = (x + dx, y + dy)
                if point in unseen:
                    unseen.remove(point)
                    region.add(point)
                    todo.append(point)
        clusters.append(region)
    return clusters


def diagnostic(grid, char, role):
    """Scoped to the native HK pixel designs; do not reuse these rules for cursive or seal."""
    h = len(grid)
    w = len(grid[0])
    ink = {(x, y) for y, row in enumerate(grid) for x, v in enumerate(row) if v == "#"}
    checks = []
    if role == "left" and char in "氵冫":
        checks.append(("separate radical marks", len(groups(ink, True)), 3 if char == "氵" else 2))
    if char in "口日目田甲由申":
        white = {(x, y) for y in range(-1, h + 1) for x in range(-1, w + 1)} - ink
        holes = len(groups(white, False)) - 1
        checks.append(
            (
                "enclosed spaces",
                holes,
                {"口": 1, "日": 2, "目": 3, "田": 4, "由": 4, "甲": 4, "申": 4}[char],
            )
        )
    if char in "吉𠮷土士未末" and role != "left":
        # Compare the first two bars on their occupied rows. The leading vertical
        # is a single cell. The mouth or lower branches begin below these bars.
        runs = [max(map(len, re.findall(r"#+", row)), default=0) for row in grid]
        bars = [length for length in runs if length >= 2]
        relation = (
            (
                "upper longer"
                if bars[0] > bars[1]
                else "lower longer" if bars[0] < bars[1] else "equal"
            )
            if len(bars) >= 2
            else "missing bar"
        )
        checks.append(
            ("horizontal lengths", relation, "upper longer" if char in "吉士末" else "lower longer")
        )
    if role == "whole" and char in "田甲由申":
        bar_rows = [y for y, row in enumerate(grid) if "###" in row]
        if len(bar_rows) < 2:
            result = "missing enclosure"
        else:
            result = (
                any(y < min(bar_rows) for x, y in ink),
                any(y > max(bar_rows) for x, y in ink),
            )
        checks.append(("vertical beyond enclosure", result, (char in "由申", char in "甲申")))
    return checks


def pixel_audit(archive, out):
    from check_pixel_fit import read_bdf

    recipes = {int(r["target"], 16): r for r in read_tsv(ROOT / "work/coverage/pixel-hk.tsv")}
    stats = {}
    all_failures = []
    with ZipFile(archive) as z:
        for n in (8, 10, 12):
            glyphs = {}
            for name in z.namelist():
                if name.startswith(f"{n}px/HK/") and name.endswith(".bdf"):
                    part = read_bdf(z.read(name), n)
                    if glyphs.keys() & part.keys():
                        raise ValueError(f"Duplicate BDF mapping at {n}px")
                    glyphs.update(part)
            if (
                not recipes.keys() <= glyphs.keys()
                or not set(map(ord, "吉𠮷土士未末口日目田甲由申")) <= glyphs.keys()
            ):
                raise ValueError(f"Missing diagnostic inputs at {n}px")
            failures = []
            tested = set()
            count = 0
            for cp, grid in sorted(glyphs.items()):
                if cp in recipes:
                    row = recipes[cp]
                    split = n // 2 - 1
                    pieces = [
                        ("left", row["left"], [s[:split] for s in grid]),
                        ("right", row["right"], [s[split + 1 :] for s in grid]),
                    ]
                else:
                    pieces = [("whole", chr(cp), grid)]
                for role, char, piece in pieces:
                    for feature, seen, expected in diagnostic(piece, char, role):
                        tested.add(cp)
                        count += 1
                        if seen != expected:
                            failures.append((n, f"U+{cp:04X}", role, char, feature, seen, expected))
            stats[n] = dict(
                mapped=len(glyphs),
                with_diagnostic=len(tested),
                feature_checks=count,
                failures=len(failures),
            )
            all_failures.extend(failures)
    with (out / "pixel-identity-findings.tsv").open("w") as f:
        wr = csv.writer(f, delimiter="\t", lineterminator="\n")
        wr.writerow(
            ("size", "codepoint", "position", "component", "feature", "observed", "expected")
        )
        wr.writerows(all_failures)
    return stats


def fetch_sources(folder):
    from urllib.request import urlopen

    folder.mkdir(parents=True, exist_ok=True)
    sources = [
        ("IDS.TXT", "https://www.babelstone.co.uk/CJK/IDS.TXT", PRIMARY),
        (
            "cjkvi-ids.txt",
            "https://raw.githubusercontent.com/cjkvi/cjkvi-ids/86b4d16159f0079437870408f0ca186e529015db/ids.txt",
            SECONDARY,
        ),
    ]
    for name, url, checksum in sources:
        with urlopen(url, timeout=60) as stream:
            raw = stream.read()
        if hashlib.sha256(raw).hexdigest() != checksum:
            raise ValueError(f"{name} has changed; pin and review its revision")
        (folder / name).write_bytes(raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    f = sub.add_parser("fetch-sources")
    f.add_argument("out", type=Path)
    s = sub.add_parser("structure")
    s.add_argument("primary", type=Path)
    s.add_argument("secondary", type=Path)
    p = sub.add_parser("pixel")
    p.add_argument("archive", type=Path)
    for command in (s, p):
        command.add_argument("out", type=Path)
        command.add_argument("--enforce", action="store_true")
    a = parser.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    if a.mode == "fetch-sources":
        fetch_sources(a.out)
        return
    if a.mode == "structure":
        stats = structure_audit(
            ids(a.primary, PRIMARY, True), ids(a.secondary, SECONDARY, False), a.out
        )
        bad = stats["primary_errors"]
    else:
        stats = pixel_audit(a.archive, a.out)
        bad = sum(r["failures"] for r in stats.values())
    msg = json.dumps(stats, indent=2)
    (a.out / (a.mode + "-identity.json")).write_text(msg + "\n")
    print(msg)
    if bad and a.enforce:
        raise SystemExit(f"{bad} character identity checks failed")


if __name__ == "__main__":
    main()

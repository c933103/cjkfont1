"""Compare two official Unicode snapshots for the font project and list exactly what changed."""

import argparse
import csv
import hashlib
import io
import json
import re
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile
from coverage_baseline import assigned_points, property_ranges, UCD_HASHES

FILES = (
    "Blocks.txt",
    "PropList.txt",
    "UnicodeData.txt",
    "Scripts.txt",
    "ScriptExtensions.txt",
    "StandardizedVariants.txt",
    "Unihan.zip",
)
HISTORIC = ("Tangut", "Khitan Small Script", "Nushu", "Jurchen", "Seal")
RELATED = (
    "CJK Strokes",
    "Kangxi Radicals",
    "CJK Radicals Supplement",
    "Ideographic Description Characters",
    "Kanbun",
)


def version(v):
    if not re.fullmatch(r"\d+\.\d+\.\d+", v):
        raise ValueError(f"Expected a numbered UCD release: {v}")
    return v


def data(ver, cache):
    folder = cache / version(ver)
    folder.mkdir(parents=True, exist_ok=True)
    checksums = {}
    contents = {}
    for n in FILES:
        p = folder / n
        if not p.exists():
            with urlopen(f"https://www.unicode.org/Public/{ver}/ucd/{n}", timeout=90) as r:
                b = r.read()
            temp = p.with_suffix(p.suffix + ".part")
            temp.write_bytes(b)
            temp.replace(p)
        raw = p.read_bytes()
        checksums[n] = hashlib.sha256(raw).hexdigest()
        if ver == "18.0.0" and n in UCD_HASHES and checksums[n] != UCD_HASHES[n]:
            raise ValueError("Unexpected pinned data: " + n)
        if n == "Unihan.zip":
            with ZipFile(io.BytesIO(raw)) as z:
                lines = z.read("Unihan_IRGSources.txt").decode().splitlines()
        else:
            lines = raw.decode().splitlines()
        if n not in ("Unihan.zip", "UnicodeData.txt") and f"-{ver}.txt" not in lines[0]:
            raise ValueError(f"Unexpected version in {n}")
        contents[n] = lines
    assigned = assigned_points(contents["UnicodeData.txt"])
    block = property_ranges(contents["Blocks.txt"])
    prop = property_ranges(contents["PropList.txt"])
    han = prop["Unified_Ideograph"] | (
        (block["CJK Compatibility Ideographs"] | block["CJK Compatibility Ideographs Supplement"])
        & assigned
    )
    groups = {"Han target": han}
    for n, chars in block.items():
        if n in RELATED or any(n == s or n.startswith(s + " ") for s in HISTORIC):
            groups[n] = chars & assigned
    script = property_ranges(contents["Scripts.txt"])["Han"].copy()
    for scripts, chars in property_ranges(contents["ScriptExtensions.txt"]).items():
        if "Hani" in scripts.split():
            script.update(chars)
    groups["Han script or script extensions"] = script & assigned
    groups["Ideographic property"] = prop["Ideographic"] & assigned
    related = set.union(*groups.values())
    sequences = {}
    for line in contents["StandardizedVariants.txt"]:
        record = line.partition("#")[0].strip()
        if record:
            seq, description, contexts, *_ = map(str.strip, record.split(";"))
            if int(seq.split()[0], 16) in related:
                sequences[seq] = description + " " + contexts
    sources = {}
    for line in contents["Unihan.zip"]:
        if line.startswith("U+"):
            cp, field, value = line.split("\t")
            sources[cp, field] = value
    return groups, sequences, sources, checksums


def main(old, new, cache, out):
    old = version(old)
    if new == "latest":
        with urlopen("https://www.unicode.org/Public/UCD/latest/ReadMe.txt", timeout=45) as r:
            msg = r.read().decode()
        new = version(re.search(r"charts for version (\d+\.\d+\.\d+)", msg)[1])
    previous = data(old, cache)
    current = data(new, cache) if old != new else previous
    ag, av, ai, ah = previous
    bg, bv, bi, bh = current
    out.mkdir(parents=True, exist_ok=True)
    with (out / "repertoire-changes.tsv").open("w") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["repertoire", "change", "codepoint"])
        for name in sorted(ag.keys() | bg.keys()):
            a, b = ag.get(name, set()), bg.get(name, set())
            for change, chars in (("added", b - a), ("removed", a - b)):
                w.writerows((name, change, f"U+{cp:04X}") for cp in sorted(chars))
    for filename, labels, x, y in [
        ("sequence-changes", ["sequence"], av, bv),
        ("irg-changes", ["character", "field"], ai, bi),
    ]:
        with (out / (filename + ".tsv")).open("w") as f:
            w = csv.writer(f, delimiter="\t", lineterminator="\n")
            w.writerow([*labels, "old", "new"])
            for key in sorted(x.keys() | y.keys()):
                if x.get(key) != y.get(key):
                    w.writerow(
                        [
                            *(key if isinstance(key, tuple) else [key]),
                            x.get(key, ""),
                            y.get(key, ""),
                        ]
                    )
    summary = dict(
        previous=old,
        current=new,
        previous_han=len(ag["Han target"]),
        current_han=len(bg["Han target"]),
        added_han=len(bg["Han target"] - ag["Han target"]),
        removed_han=len(ag["Han target"] - bg["Han target"]),
        input_sha256={old: ah, new: bh},
    )
    (out / "unicode-summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(
        old,
        new,
        summary["previous_han"],
        summary["current_han"],
        summary["added_han"],
        summary["removed_han"],
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("previous")
    p.add_argument("current")
    p.add_argument("cache", type=Path)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    main(a.previous, a.current, a.cache, a.out)

#!/usr/bin/env python3
"""Reproduce the Regular Sans/Serif coverage counts in tracking issue #1.

Run `python tools/coverage_baseline.py` from a clone with both Regular TTCs.
Requires fontTools. For offline use, pass --ucd-dir containing the three files
listed in UCD_HASHES from the Unicode 18.0.0 UCD directory.
"""

import argparse
import hashlib
from collections import defaultdict
from pathlib import Path
from urllib.request import urlopen

from fontTools.ttLib import TTCollection


UCD_URL = "https://www.unicode.org/Public/18.0.0/ucd/"
UCD_HASHES = {
    "Blocks.txt": "a58f8d322f3c5e254f9f97b1cbf76a454a7e02de6ac35619a5e4f27aaabfd553",
    "PropList.txt": "f438f532e8737bb8a2702126cdf9c4af5e357c58c7acf9d9eb2fc7c1a1d955d6",
    "UnicodeData.txt": "0736451de439ae7baf1425136617da495e09ee5afbe6e394374db7009ea08950",
}


def read_ucd(name, directory):
    if directory is None:
        with urlopen(UCD_URL + name, timeout=60) as response:
            data = response.read()
    else:
        data = (directory / name).read_bytes()
    if hashlib.sha256(data).hexdigest() != UCD_HASHES[name]:
        raise ValueError(f"Unexpected Unicode data checksum for {name}")
    return data.decode("utf-8").splitlines()


def property_ranges(lines):
    groups = defaultdict(set)
    for line in lines:
        record = line.partition("#")[0].strip()
        if record:
            bounds, name = map(str.strip, record.split(";"))
            points = [int(point, 16) for point in bounds.split("..")]
            groups[name].update(range(points[0], points[-1] + 1))
    return groups


def assigned_points(lines):
    assigned = set()
    first = None
    for line in lines:
        fields = line.split(";")
        point, name = int(fields[0], 16), fields[1]
        if name.endswith(", First>"):
            first = point
        elif name.endswith(", Last>"):
            assigned.update(range(first, point + 1))
            first = None
        else:
            assigned.add(point)
    return assigned


def measure_fonts(repo, unified, ideographs):
    mapped_union = set()
    sequence_union = set()
    for family in ("Sans", "Serif"):
        prefix = f"Noto{family}CJK"
        expected = {f"{prefix}{region}-Regular" for region in ("jp", "kr", "sc", "tc", "hk")}
        path = repo / family / "OTC" / f"{prefix}-Regular.ttc"
        seen = set()
        with TTCollection(path, lazy=True) as collection:
            for font in collection.fonts:
                name = font["name"].getDebugName(6)
                if name not in expected:
                    continue
                seen.add(name)
                mapped = {cp for cp, glyph in font.getBestCmap().items() if glyph != ".notdef"}
                sequences = {
                    (base, selector)
                    for table in font["cmap"].tables if table.format == 14
                    for selector, entries in table.uvsDict.items()
                    for base, _ in entries
                }
                print(f"{name}\t{len(mapped)}\t{len(mapped & unified)}"
                      f"\t{len(mapped & ideographs)}\t{len(sequences)}")
                mapped_union.update(mapped)
                sequence_union.update(sequences)
        if seen != expected:
            raise ValueError(f"Missing faces in {path}: {sorted(expected - seen)}")
    return mapped_union, sequence_union


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ucd-dir", type=Path, help="Read the pinned UCD files locally")
    args = parser.parse_args()
    blocks = property_ranges(read_ucd("Blocks.txt", args.ucd_dir))
    unified = property_ranges(read_ucd("PropList.txt", args.ucd_dir))["Unified_Ideograph"]
    assigned = assigned_points(read_ucd("UnicodeData.txt", args.ucd_dir))
    compatibility = blocks["CJK Compatibility Ideographs"] | blocks["CJK Compatibility Ideographs Supplement"]
    ideographs = unified | (compatibility & assigned)

    print("Face\tMapped\tUnified\tUnified + compatibility\tVariation sequences")
    repo = Path(__file__).resolve().parents[1]
    mapped, sequences = measure_fonts(repo, unified, ideographs)
    print(f"\nUnion of nominal mappings: {len(mapped)}")
    print(f"Union of variation sequences: {len(sequences)}")
    print(f"Mapped outside unified and compatibility ideographs: {len(mapped - ideographs)}")
    print("\nRepertoire\tAssigned\tCovered in union\tMissing from union")
    groups = {"Unified ideographs": unified, "Unified + compatibility ideographs": ideographs}
    for name in ("Ideographic Description Characters", "CJK Strokes"):
        groups[name] = blocks[name] & assigned
    for name, points in groups.items():
        print(f"{name}\t{len(points)}\t{len(points & mapped)}\t{len(points - mapped)}")


if __name__ == "__main__":
    main()

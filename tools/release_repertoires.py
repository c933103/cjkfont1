"""Measure the core Han set and related Unicode repertoires in the published fonts."""

import argparse
import csv
import hashlib
import sys
from pathlib import Path

import uharfbuzz as hb
from coverage_baseline import assigned_points, property_ranges, read_ucd

IRG_SHA256 = "e2c484cd22b54f7e0ce896ebb02f33e092b92325accf0fd55e0e14e3863869eb"


def repertoires(ucd, irg):
    assigned = assigned_points(read_ucd("UnicodeData.txt", ucd))
    blocks = property_ranges(read_ucd("Blocks.txt", ucd))
    ideographs = property_ranges(read_ucd("PropList.txt", ucd))["Unified_Ideograph"]
    data = irg.read_bytes()
    if hashlib.sha256(data).hexdigest() != IRG_SHA256:
        raise ValueError("Unexpected Unicode 18 Unihan_IRGSources.txt SHA-256")
    core = {
        int(line.split("\t")[0][2:], 16)
        for line in data.decode().splitlines()
        if "\tkIICore\t" in line
    }
    assert len(core) == 9810
    compatibility = (
        blocks["CJK Compatibility Ideographs"] | blocks["CJK Compatibility Ideographs Supplement"]
    ) & assigned
    targets = {
        "Unified and compatibility ideographs": ideographs | compatibility,
        "Unified ideographs": ideographs,
        "Assigned compatibility-block characters": compatibility,
        "IRG IICore": core,
    }
    for name in (
        "CJK Strokes",
        "Ideographic Description Characters",
        "Kangxi Radicals",
        "CJK Radicals Supplement",
        "Tangut",
        "Tangut Supplement",
        "Tangut Components",
        "Tangut Components Supplement",
        "Khitan Small Script",
        "Nushu",
        "Jurchen",
        "Jurchen Radicals",
        "Seal",
    ):
        targets[name] = blocks[name] & assigned
    return targets


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "compat", type=Path, help="Extracted single-face Compatibility OTF directory"
    )
    parser.add_argument("pixel", type=Path, help="Extracted Pixel OFF5 subdirectory")
    parser.add_argument(
        "ucd", type=Path, help="Unicode 18 Blocks, PropList and UnicodeData text directory"
    )
    parser.add_argument(
        "irg", type=Path, help="Unihan_IRGSources.txt from the Unicode 18 Unihan.zip"
    )
    args = parser.parse_args()
    targets = repertoires(args.ucd, args.irg)
    font_paths = sorted(args.compat.glob("*.otf")) + sorted(args.pixel.glob("*-OFF5.ttf"))
    if len(font_paths) != 12:
        parser.error(
            "Expected the nine Regular compatibility fonts and three native-size pixel OFF5 fonts"
        )
    faces = {
        p.stem.removesuffix("-OFF5"): set(hb.Face(p.read_bytes()).unicodes) for p in font_paths
    }
    faces["Union of listed faces"] = set.union(*faces.values())
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow(
        ("face", "repertoire", "assigned_target", "mapped", "missing", "percent_mapped")
    )
    for name, cp in faces.items():
        for group, target in targets.items():
            mapped = len(cp & target)
            writer.writerow(
                (
                    name,
                    group,
                    len(target),
                    mapped,
                    len(target) - mapped,
                    f"{100*mapped/len(target):.4f}",
                )
            )


if __name__ == "__main__":
    main()

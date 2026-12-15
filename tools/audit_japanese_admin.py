"""Build the Japanese administrative target list and measure cmap access paths.

Usage from the repository root:
    python tools/audit_japanese_admin.py MJ.xlsx DWPI.py DWPIex.py targets.tsv
The two mapping files are read as text. No third-party code is executed.
The detailed inventory stays local. Redirect stdout for the aggregate report.
"""
import argparse
import csv
import hashlib
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from fontTools.ttLib import TTCollection


MJ_SHA = "f79075bf006b66c5e57a6df60503c5a01679cabbcea2f124eb3758593cf6fd3f"
DWPI_SHA = "bd0f2f2cf46072bead2d5b9dccda17a630a96ecc66d9d37370bd2bb71572d92d"
EX_SHA = "908c8ae4be020458349d5f15ad8bb8ef9f7de14c5161eb49d21a19e44d1225c9"


def check(path, expected):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Unexpected source revision: {path}")


def mj_rows(path, columns=("C", "E", "F", "G", "H", "I")):
    """Read Strict Open XML. Keep identifiers as strings, including leading zeros."""
    check(path, MJ_SHA)
    with ZipFile(path) as book:
        with book.open("xl/sharedStrings.xml") as data:
            strings = ["".join(t.text or "" for t in si.iterfind(".//{*}t"))
                       for _, si in ET.iterparse(data) if si.tag.endswith("}si")]
        with book.open("xl/worksheets/sheet1.xml") as data:
            for _, row in ET.iterparse(data):
                if not row.tag.endswith("}row"):
                    continue
                fields = {}
                for cell in row:
                    key = cell.get("r").rstrip("0123456789")
                    if key not in columns:
                        continue
                    value = cell.findtext("{*}v")
                    if value:
                        fields[key] = strings[int(value)] if cell.get("t") == "s" else value
                if row.get("r") != "1":
                    yield fields
                row.clear()


def gj_map(path, digest):
    check(path, digest)
    # The 'b' fallback is not the requested form. Preserve each profile's 'v'.
    records = re.findall(
        r"'(GJ\d{6})': \{[^}]*?'v': '(U\+[0-9A-F]+)',\s*'active': True",
        path.read_text(encoding="utf-8"),
    )
    if len(records) != 9175 or len(dict(records)) != 9175:
        raise ValueError(f"Incomplete or duplicate GJ records in {path}")
    return dict(records)


def paths(rows):
    bases = {int(r["E"][2:], 16) for r in rows if "E" in r}

    def pairs(key):
        return {tuple(int(cp, 16) for cp in seq.split("_"))
                for r in rows if key in r for seq in r[key].split(";")}

    return bases, pairs("F"), pairs("G")


def measure(face, groups, mappings, output):
    name = face["name"].getDebugName(1)
    cmap = set(face.getBestCmap())
    uvs = {(cp, vs) for table in face["cmap"].tables if table.format == 14
           for vs, items in table.uvsDict.items() for cp, _ in items}
    for group, rows in groups.items():
        bases, ivs, svs = paths(rows)
        output.writerow([name, group, len(rows), len(bases), len(cmap & bases),
                         len(ivs), len(ivs & uvs), len(svs), len(svs & uvs)])
    for label, mapping in mappings.items():
        codes = {int(value[2:], 16) for value in mapping.values()}
        output.writerow([name, label, len(mapping), len(codes), len(cmap & codes),
                         "-", "-", "-", "-"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("mj", "dwpi", "dwpiex", "inventory"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    rows = list(mj_rows(args.mj))
    if len(rows) != 58862 or len({r["C"] for r in rows}) != 58862:
        raise ValueError("Missing or duplicate MJ records")
    first = gj_map(args.dwpi, DWPI_SHA)
    second = gj_map(args.dwpiex, EX_SHA)
    if first.keys() != second.keys():
        raise ValueError("GJ inventories differ")
    groups = {"MJ": rows, "MJ-with-koseki": [r for r in rows if "H" in r],
              "MJ-with-juki": [r for r in rows if "I" in r]}
    mappings = {"GJ-DWPI-4.10": first, "GJ-DWPIex-1.20": second}
    # Prevent accidental overwrites of inputs or existing local inventories.
    with args.inventory.open("x", encoding="utf-8", newline="") as stream:
        out = csv.writer(stream, delimiter="\t", lineterminator="\n")
        out.writerow(["id", "koseki", "juki", "ucs", "ivs", "svs",
                      "dwpi_4.10", "dwpiex_1.20", "review"])
        for row in rows:
            review = "" if any(k in row for k in "EFG") else "no-implemented-path"
            out.writerow([row.get(k, "") for k in "CHIEFG"] + ["", "", review])
        for key in sorted(first):
            review = "check-agency" if first[key] == second[key] else "profile-conflict"
            out.writerow([key, "", "", "", "", "", first[key], second[key], review])

    report = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    report.writerow(["face", "source", "ids", "scalar_targets", "scalar_hits",
                     "ivs_targets", "ivs_hits", "svs_targets", "svs_hits"])
    for style in ("Sans", "Serif"):
        path = Path(style) / "OTC" / f"Noto{style}CJK-Regular.ttc"
        with TTCollection(path, lazy=True) as fonts:
            for face in fonts:
                if face["name"].getDebugName(1).endswith(" JP"):
                    measure(face, groups, mappings, report)


if __name__ == "__main__":
    main()

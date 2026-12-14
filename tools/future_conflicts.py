"""Recheck the four dated private mappings. Keep previous audit editions intact."""
import argparse
import csv
from collections import defaultdict
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
from zipfile import ZipFile

from fontTools.ttLib import TTFont

from audit_regional_mappings import edges, private

DATA = Path(__file__).resolve().parents[1] / "work/reports/future"


def read_tsv(name):
    with (DATA / name).open(encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def check(directory):
    hashes = {r["input"]: r["SHA256"] for r in read_tsv("sources.tsv")}

    def load(name):
        data = (directory / name).read_bytes()
        if sha256(data).hexdigest() != hashes[name]:
            raise ValueError(f"{name}: expected the pinned edition")
        return data

    with ZipFile(BytesIO(load("gj.zip"))) as z:
        name, = [n for n in z.namelist() if n.endswith("/acgjm.ttf")]
        font = TTFont(BytesIO(z.read(name)))
        official = {cp: gid.upper() for cp, gid in font.getBestCmap().items() if private(cp)}
    gj = read_tsv("gj.tsv")
    if official != {int(r["official_PUA"][2:], 16): r["ID"] for r in gj}:
        raise ValueError("GJ font and manifest disagree")
    ivd = load("ivd.txt").decode("utf-8")
    pairs = {key: pair for pair, key in re.findall(
        r"^([A-F0-9]+ [A-F0-9]+); Hanyo-Denshi; (TK[0-9]{8})$", ivd, re.M)}
    for r in gj:
        if r["Hanyo_Denshi_IVS"] != pairs.get(r["registry_ID"], "-"):
            raise ValueError(f"IVD mismatch for {r['ID']}")

    with ZipFile(BytesIO(load("MapingTables.zip"))) as z:
        cns = z.read("Unicode/CNS2UNICODE_Unicode 15.txt").decode("utf-8-sig")
    owners = defaultdict(set)
    for cp, key in official.items():
        owners[cp].add(f"GJ-20260818/{key}")
    for source, profile, data in (
        ("CNS15", "CNS-20261028", cns),
        ("CBETA", "CBETA-7b5c279", load("cbeta.csv").decode("utf-8-sig")),
        ("CBETA-Sanskrit", "Sanskrit-7b5c279", load("sanskrit.csv").decode("utf-8-sig")),
    ):
        for key, code in edges(source, data):
            cp = int(code, 16)
            if private(cp):
                owners[cp].add(f"{profile}/{key}")
    for cp in range(0x103D68, 0x103D70):
        owners[cp].add(f"Marks-v1/{cp:06X}")
    return ["scalar\tassignments"] + [
        f"U+{cp:04X}\t{' '.join(sorted(ids))}" for cp, ids in sorted(owners.items())
        if len(ids) > 1
    ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path)
    parser.add_argument("--output", type=Path, help="write a candidate TSV instead of comparing")
    args = parser.parse_args()
    lines = check(args.inputs)
    if args.output:
        args.output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    elif lines != (DATA / "collisions.tsv").read_text(encoding="utf-8").splitlines():
        raise SystemExit("Collision snapshot changed")
    print(f"Checked GJ and IVD. {len(lines)-1:,} private values with multiple assignments.")

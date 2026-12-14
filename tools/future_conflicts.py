"""Recheck the four dated private mappings. Keep previous audit editions intact."""
import argparse
import csv
from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
from zipfile import ZipFile

from fontTools.ttLib import TTFont

from audit_regional_mappings import edges, private

DATA = Path(__file__).resolve().parents[1] / "work/reports/future"
MARKS_START = 0x103D68  # Provisional. Change only as a single project-wide mapping.
MARK_NAMES = tuple(f"{kind}.{position}" for kind in ("name", "title")
                   for position in ("initial", "medial", "final", "isolated"))


def mark_mapping(occupied, start=MARKS_START):
    """Give all external assignments priority over the project's eight marks."""
    codes = range(start, start + len(MARK_NAMES))
    if not all(private(cp) for cp in codes):
        raise ValueError("All eight marks must fit inside one private-use area")
    conflicts = [f"U+{cp:X} ({', '.join(sorted(occupied[cp]))})" for cp in codes if cp in occupied]
    if conflicts:
        raise ValueError("Move the proposed Marks block. Already occupied: " + ", ".join(conflicts))
    return dict(zip(MARK_NAMES, codes))


def read_tsv(name):
    with (DATA / name).open(encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def cbeta_profile(gaiji, sanskrit):
    """Check CBETA's coordinated CB, SD and RJ assignments as one repertoire."""
    combined = {}
    counts = Counter()
    for table, source, data in (
        ("CBETA", "CBETA-7b5c279", gaiji),
        ("CBETA-Sanskrit", "Sanskrit-7b5c279", sanskrit),
    ):
        for key, code in edges(table, data):
            cp = int(code, 16)
            if cp in combined:
                raise ValueError(f"CBETA overlap at U+{cp:X}: {combined[cp]} and {key}")
            if table == "CBETA" and re.fullmatch(r"CB[0-9]+", key):
                expected = 0xF0000 + int(key[2:])
            elif table == "CBETA-Sanskrit" and re.fullmatch(r"(SD|RJ)-[0-9A-F]{4}", key):
                expected = (0xFA000 if key.startswith("SD") else 0x100000) + int(key[3:], 16)
            else:
                raise ValueError(f"Unexpected {table} ID: {key}")
            if not private(cp) or cp != expected:
                raise ValueError(f"Unexpected private assignment for {key}: U+{cp:X}")
            counts[key[:2]] += 1
            combined[cp] = f"{source}/{key}"
    if counts != {"CB": 31667, "SD": 2074, "RJ": 166}:
        raise ValueError(f"CBETA edition counts changed: {counts}")
    return combined


def pinned(directory, name):
    hashes = {r["input"]: r["SHA256"] for r in read_tsv("sources.tsv")}
    data = (directory / name).read_bytes()
    if sha256(data).hexdigest() != hashes[name]:
        raise ValueError(f"{name}: expected the pinned edition")
    return data


def load_cbeta(directory):
    return cbeta_profile(pinned(directory, "cbeta.csv").decode("utf-8-sig"),
                         pinned(directory, "sanskrit.csv").decode("utf-8-sig"))


def external_owners(directory):
    cbeta = load_cbeta(directory)
    with ZipFile(BytesIO(pinned(directory, "gj.zip"))) as z:
        name, = [n for n in z.namelist() if n.endswith("/acgjm.ttf")]
        font = TTFont(BytesIO(z.read(name)))
        official = {cp: gid.upper() for cp, gid in font.getBestCmap().items() if private(cp)}
    gj = read_tsv("gj.tsv")
    if official != {int(r["official_PUA"][2:], 16): r["ID"] for r in gj}:
        raise ValueError("GJ font and manifest disagree")
    ivd = pinned(directory, "ivd.txt").decode("utf-8")
    pairs = {key: pair for pair, key in re.findall(
        r"^([A-F0-9]+ [A-F0-9]+); Hanyo-Denshi; (TK[0-9]{8})$", ivd, re.M)}
    for r in gj:
        if r["Hanyo_Denshi_IVS"] != pairs.get(r["registry_ID"], "-"):
            raise ValueError(f"IVD mismatch for {r['ID']}")

    with ZipFile(BytesIO(pinned(directory, "MapingTables.zip"))) as z:
        cns = z.read("Unicode/CNS2UNICODE_Unicode 15.txt").decode("utf-8-sig")
    owners = defaultdict(set)
    for cp, key in official.items():
        owners[cp].add(f"GJ-20260818/{key}")
    for cp, item in cbeta.items():
        owners[cp].add(item)
    for key, code in edges("CNS15", cns):
        cp = int(code, 16)
        if private(cp):
            owners[cp].add(f"CNS-20261028/{key}")
    return owners


def check(directory):
    owners = external_owners(directory)
    mark_mapping(owners)  # Even a candidate snapshot must not absorb a Marks collision.
    return ["scalar\tassignments"] + [
        f"U+{cp:04X}\t{' '.join(sorted(ids))}" for cp, ids in sorted(owners.items())
        if len(ids) > 1
    ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--output", type=Path, help="write a candidate TSV instead of comparing")
    mode.add_argument("--cbeta-only", action="store_true", help="check only the two CBETA tables")
    args = parser.parse_args()
    if args.cbeta_only:
        combined = load_cbeta(args.inputs)
        print(f"One CBETA profile: {len(combined):,} distinct assignments, no internal overlaps.")
        raise SystemExit(0)
    lines = check(args.inputs)
    if args.output:
        args.output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    elif lines != (DATA / "collisions.tsv").read_text(encoding="utf-8").splitlines():
        raise SystemExit("Collision snapshot changed")
    print(f"Checked GJ and IVD. {len(lines)-1:,} private values with multiple assignments.")

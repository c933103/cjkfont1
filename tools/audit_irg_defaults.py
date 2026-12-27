"""List reference pairs for visual review. No font or stroke-count comparison.

Pass the unicodetools/data/ucd directory of unicode-org/unicodetools.
The release matrix records the revision used for the published results.
"""
from argparse import ArgumentParser
from pathlib import Path


def sources(root, edition, region):
    path = root / edition / "Unihan" / f"kIRG_{region}Source.txt"
    result = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.partition("#")[0].strip()
        if not line:
            continue
        code, reference = line.split("\t")
        bounds = code.split("..")
        for cp in range(int(bounds[0], 16), int(bounds[-1], 16) + 1):
            if cp in result:
                raise ValueError(f"{path}: duplicate U+{cp:04X}")
            result[cp] = reference
    return result


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("ucd", type=Path)
    root = parser.parse_args().ucd
    g18 = sources(root, "18.0.0", "G")
    hk = sources(root, "18.0.0", "H")
    mo = sources(root, "18.0.0", "M")
    cn = sources(root, "dev", "G")
    sg = sources(root, "dev", "SG")
    previous = {cp: ref.replace("GS-", "SG-", 1)
                for cp, ref in g18.items() if ref.startswith("GS-")}
    common = sg.keys() & cn.keys()
    print(f"18.0 GS entries: {len(previous)}, draft SG entries: {len(sg)}")
    print(f"Same scalar and source suffix: {len(previous.items() & sg.items())}")
    print(f"Draft SG with G: {len(common)}, without G: {len(sg) - len(common)}")
    for cp in sorted(common):
        print(f"U+{cp:04X}", sg[cp], cn[cp])
    print("18.0 HK and MO release examples:")
    for cp in (0x237C2, 0x8534):
        print(f"U+{cp:04X}", hk[cp], mo[cp])
    print("18.0 G reference for the shared Singapore and Malaysia crab character:")
    print("U+2B2BB", g18[0x2B2BB])


if __name__ == "__main__":
    main()

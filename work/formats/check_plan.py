"""Check the shared part allocation against the project's pinned Unicode 18 target."""
import argparse
import sys
from pathlib import Path

from multipart import CORE, ROOT, partition

sys.path.insert(0, str(ROOT / "tools"))
from coverage_baseline import assigned_points, property_ranges, read_ucd


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ucd-dir", type=Path)
    directory = parser.parse_args().ucd_dir
    blocks = property_ranges(read_ucd("Blocks.txt", directory))
    unified = property_ranges(read_ucd("PropList.txt", directory))["Unified_Ideograph"]
    assigned = assigned_points(read_ucd("UnicodeData.txt", directory))
    compatibility = blocks["CJK Compatibility Ideographs"] | blocks["CJK Compatibility Ideographs Supplement"]
    han = unified | (compatibility & assigned)
    assert len(han) == 102999
    target = han | CORE
    seen = set()
    parts = partition(target)
    for number, bases in parts:
        assert not seen.intersection(bases)
        if number > 2:
            assert len(bases) <= 8192
        seen.update(bases)
        print(f"Part {number}: {len(bases):,} base characters")
    assert seen == target
    print(f"{len(han):,} Han, {len(target):,} distinct bases, {len(parts)} nonempty parts")


if __name__ == "__main__":
    main()

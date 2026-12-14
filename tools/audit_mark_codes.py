"""Screen a proposed Marks block against pinned sources and local exclusions."""
import argparse
import json
from pathlib import Path
import re

from fontTools.ttLib import TTCollection, TTFont

from audit_regional_mappings import edges, private, read_source
from future_conflicts import MARKS_START, external_owners, mark_mapping


def cmap_mappings(text):
    """Yield (scalar, CID) for explicit UTF-32 char and range entries."""
    blocks = re.findall(r"(\d+) begincid(char|range)\s*(.*?)endcid\2", text, re.S)
    if "usecmap" in text or not blocks or len(blocks) != text.count("begincid"):
        raise ValueError("Incomplete or inherited Adobe CMap")
    for count, kind, body in blocks:
        rows = body.strip().splitlines()
        if len(rows) != int(count):
            raise ValueError("Truncated Adobe CMap")
        for row in rows:
            codes = re.findall(r"<([0-9A-Fa-f]{8})>", row)
            if len(codes) != (2 if kind == "range" else 1):
                raise ValueError(row)
            lo, hi = int(codes[0], 16), int(codes[-1], 16)
            if not 0 <= lo <= hi <= 0x10FFFF:
                raise ValueError(row)
            first_cid = int(row.split()[-1])
            for cp in range(lo, hi + 1):
                yield cp, first_cid + cp - lo


def cmap_codes(text):
    return (cp for cp, _ in cmap_mappings(text))


def historical_codes(item, text):
    if item["path"].endswith("UTF32-H"):
        return cmap_codes(text)
    if item["path"].endswith(".py"):
        # Include inactive and alternative DWPI and DWPIex references. Never run them.
        return (int(x, 16) for x in re.findall(r"U\+([0-9A-Fa-f]{4,6})\b", text))
    return (int(code, 16) for _, code in edges(item["id"], text))


def font_codes(path):
    """Check every Unicode subtable of every face, including variation bases."""
    with path.open("rb") as stream:
        collection = stream.read(4) == b"ttcf"
    with (TTCollection if collection else TTFont)(path, lazy=True) as font:
        for face in font.fonts if collection else [font]:
            for table in face["cmap"].tables:
                if table.format == 14:
                    for pairs in table.uvsDict.values():
                        yield from (cp for cp, _ in pairs)
                elif table.isUnicode():
                    yield from table.cmap


def reservation(spec):
    lo, _, hi = spec.partition("..")
    first, last = int(lo, 16), int(hi or lo, 16)
    if not 0 <= first <= last <= 0x10FFFF or spec.endswith(".."):
        raise ValueError(spec)
    return range(first, last + 1)


def audit(directory, cache, offline, fonts, reserved):
    owners = external_owners(directory)
    # CBETA and Sanskrit are already verified by external_owners.
    for manifest in ("regional_sources.json", "mark_sources.json"):
        for item in json.loads(Path(__file__).with_name(manifest).read_text(encoding="utf-8")):
            if item.get("id") in ("CBETA", "CBETA-Sanskrit"):
                continue
            text = read_source(item, cache, offline)
            codes = set(historical_codes(item, text))
            if not codes:
                raise ValueError(f"Empty source: {item['path']}")
            for cp in filter(private, codes):
                owners[cp].add(item["path"])
    for path in fonts:
        for cp in filter(private, font_codes(path)):
            owners[cp].add(str(path))
    for block in reserved:
        for cp in filter(private, block):
            owners[cp].add("reserved")
    return owners


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path, help="directory used by future_conflicts.py")
    parser.add_argument("--cache", type=Path, help="Git blob cache, defaults to inputs")
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--font", type=Path, action="append", default=[], help="additional font or collection")
    parser.add_argument("--reserve", type=reservation, action="append", default=[], help="hex code or FIRST..LAST")
    parser.add_argument("--start", type=lambda s: int(s, 16), default=MARKS_START, help="trial start in hex")
    args = parser.parse_args()
    occupied = audit(args.inputs, args.cache or args.inputs, args.offline, args.font, args.reserve)
    try:
        proposed = mark_mapping(occupied, args.start)
    except ValueError as exc:
        raise SystemExit(str(exc))
    print(f"{len(occupied):,} excluded private values. No conflicts in the supplied inputs.")
    for name, cp in proposed.items():
        print(f"{name}\tU+{cp:X}")

"""Generate complete target ranges independently of the frozen CJK build inputs.

Optional --regular measures all 33 selections in the four 0.113 preview 2
Regular ZIPs. This counts mappings. Shaping and design require separate tests.
"""
import argparse
from collections import defaultdict
import csv
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

from unicode_targets import ROOT, VERSIONS, inputs, points, ranges, records, table

REPORTS = ROOT / "work/reports"
FILES = ("UnicodeData.txt", "PropList.txt", "Blocks.txt",
         "StandardizedVariants.txt", "emoji/emoji-variation-sequences.txt")


def characters(data):
    categories = defaultdict(set)
    first = None
    for code, name, category, *_ in records(data["UnicodeData.txt"]):
        cp = int(code, 16)
        if name.endswith(", First>"):
            if first is not None:
                raise ValueError("nested UnicodeData range")
            first = cp, category
        elif name.endswith(", Last>"):
            if first is None or first[1] != category or first[0] >= cp:
                raise ValueError("invalid UnicodeData range")
            categories[category].update(range(first[0], cp + 1))
            first = None
        else:
            categories[category].add(cp)
    if first is not None:
        raise ValueError("unclosed UnicodeData range")
    selectors = {cp for span, prop in records(data["PropList.txt"])
                 if prop == "Variation_Selector" for cp in points(span)}
    layout = selectors | categories["Cf"] | categories["Zl"] | categories["Zp"]
    assigned = set().union(*(v for k, v in categories.items()
                             if k not in {"Cs", "Co", "Cn", "Cc"}))
    if not layout <= assigned:
        raise ValueError("unassigned layout character")
    return {"text": assigned - layout, "layout": layout, "controls": categories["Cc"]}


def sequences(data, groups):
    pairs = defaultdict(set)
    for source, kind in (("StandardizedVariants.txt", "SVS"),
                         ("emoji/emoji-variation-sequences.txt", "presentation")):
        for sequence, *_ in records(data[source]):
            base, selector = (int(x, 16) for x in sequence.split())
            if base not in groups["text"] or selector not in groups["layout"]:
                raise ValueError(sequence)
            pairs[kind, selector].add(base)
    return pairs


def target(version, files, out):
    data = {key: files[version + "/" + key] for key in FILES}
    groups = characters(data)
    pairs = sequences(data, groups)
    rows = [(group, "-", values) for group, values in groups.items()]
    rows.extend((kind, f"{vs:04X}", values) for (kind, vs), values in sorted(pairs.items()))
    table(out / f"full-unicode-{version}.tsv", "group selector count inclusive_hex_ranges",
          ((key, selector, len(values), " ".join(ranges(values))) for key, selector, values in rows))
    with (REPORTS / f"targets-{version}.tsv").open(encoding="utf-8") as f:
        core = {r["group"]: {cp for span in r["inclusive_hex_ranges"].split()
                             for cp in points(span)} for r in csv.DictReader(f, delimiter="\t")}
    for key in ("text", "layout"):
        if not core[key] <= groups[key]:
            raise ValueError(f"{version} lost previously targeted {key}")
    text = groups["text"]
    bmp = {cp for cp in text if cp < 0x10000}
    print(version, {k: len(v) for k, v in groups.items()},
          "SVS and presentation", sum(map(len, pairs.values())),
          "beyond BMP + Han", len(text - bmp - core["Han"]),
          "beyond BMP + prior target", len(text - bmp - core["text"]))
    return groups, pairs, data


def regular_coverage(folder):
    import uharfbuzz as hb

    # Each named edition must have its own complete set of four parts.
    # Never credit coverage in a different region or punctuation default.
    reference = None
    for family in ("Sans", "Serif"):
        for mode in ("conventional", "name-title-mark"):
            marked = mode == "name-title-mark"
            regions = "HK MO TC SC" if marked else "JP KR SC TC HK MO KX"
            styles = ("Sans", "Sans Mono") if family == "Sans" else ("Serif",)
            suffix = " Name and Title Mark" if marked else ""
            expected = {f"CJKFont1 Unicode {style} {region}{suffix}"
                        for region in regions.split() for style in styles}
            parts, nominal, mappings = defaultdict(set), defaultdict(set), defaultdict(set)
            archive = folder / f"CJKFont1-0.113-{family}-Regular-{mode}.zip"
            with ZipFile(archive) as z:
                checks = {name: digest for digest, name in (line.split() for line in
                          z.read("SHA256SUMS").decode().splitlines())}
                if len(checks) != 2 or set(checks) != {n for n in z.namelist() if n.endswith(".ttc")}:
                    raise ValueError(f"incomplete TTC pair in {archive}")
                for filename, digest in checks.items():
                    raw = z.read(filename)
                    if sha256(raw).hexdigest() != digest:
                        raise ValueError(filename)
                    blob = hb.Blob(raw)
                    for i in range(hb.Face(blob).count):
                        face = hb.Face(blob, i)
                        name, part = face.get_name(1).rsplit(" Part ", 1)
                        if part in parts[name] or face.get_name(2) != "Regular":
                            raise ValueError((name, part))
                        parts[name].add(part)
                        nominal[name].update(face.unicodes)
                        mappings[name].update((cp, vs) for vs in face.variation_selectors
                                              for cp in face.variation_unicodes(vs))
            if set(parts) != expected or any(v != set("1234") for v in parts.values()):
                raise ValueError(f"wrong faces in {archive}")
            for name in sorted(parts):
                if reference is None:
                    reference = nominal[name]
                if nominal[name] != reference:
                    raise ValueError(f"report separately, nominal repertoire differs in {name}")
                yield name, nominal[name], mappings[name]


def measure(folder, out, groups, pairs, data):
    required = {key: {(cp, vs) for (kind, vs), bases in pairs.items() if kind == key
                      for cp in bases} for key in ("SVS", "presentation")}
    with (REPORTS / "ivd-targets.tsv").open(encoding="utf-8") as f:
        required["IVS"] = {(cp, int(row["selector"], 16))
                           for row in csv.DictReader(f, delimiter="\t")
                           for span in row["inclusive_base_ranges"].split() for cp in points(span)}
    covered = {}
    for name, nominal, mappings in regular_coverage(folder):
        for key, wanted in required.items():
            hits = mappings & wanted
            if covered.setdefault(key, hits) != hits:
                raise ValueError(f"report separately, {key} coverage differs in {name}")
    if covered["IVS"] != required["IVS"]:
        raise ValueError("missing registered IVS in 0.113 Regular")
    missing = groups["text"] - nominal
    result = []
    for span, block in records(data["Blocks.txt"]):
        chars = set(points(span)) & groups["text"]
        if chars:
            gap = chars & missing
            result.append((block, len(chars), len(chars) - len(gap), len(gap), " ".join(ranges(gap))))
    if sum(row[1] for row in result) != len(groups["text"]):
        raise ValueError("incomplete block partition")
    table(out / "full-unicode-0113-gaps.tsv", "block target mapped missing missing_ranges", result)
    table(out / "full-unicode-0113-pairs.tsv", "group selector target mapped missing missing_base_ranges",
          ((kind, f"{vs:04X}", len(bases), len(bases) - len(gap), len(gap), " ".join(ranges(gap)))
           for (kind, vs), bases in sorted(pairs.items())
           for gap in [{cp for cp in bases if (cp, vs) not in covered[kind]}]))
    print("0.113 Regular missing", len(missing), "BMP", sum(cp < 0x10000 for cp in missing),
          "mapped pairs", {k: len(v) for k, v in covered.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--regular", type=Path, help="folder with the four Regular preview 2 ZIPs")
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--cache", type=Path)
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    files = inputs(args.cache or args.output / "cache", args.offline,
                   [v + "/" + k for v in VERSIONS for k in FILES])
    for version in VERSIONS:
        snapshot = target(version, files, args.output)
        if version == "18.0.0" and args.regular:
            measure(args.regular, args.output, *snapshot)


if __name__ == "__main__":
    main()

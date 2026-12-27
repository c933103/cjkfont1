"""Build versioned CJK targets and measure the original Regular faces."""
import argparse
import csv
from collections import defaultdict
from hashlib import sha256
from itertools import groupby
import json
from pathlib import Path
from urllib.request import urlopen

from fontTools.ttLib import TTCollection

ROOT = Path(__file__).resolve().parents[1]
LOCK = json.loads(Path(__file__).with_suffix(".json").read_text())
VERSIONS = ("18.0.0", "dev")
SCRIPTS = set("Han Hangul Hiragana Katakana Bopomofo Yi Tangut Khitan_Small_Script "
              "Nushu Jurchen Seal Latin Greek Cyrillic".split())
CODES = set("Hani Hang Hira Kana Bopo Yiii Tang Kits Nshu Jurc Seal Latn Grek Cyrl".split())
BLOCKS = ("CJK ", "Enclosed ", "Ideographic ", "Kangxi ", "Kanbun", "Mahjong ",
          "Halfwidth ", "Vertical Forms", "Small Form Variants", "Yijing ", "Tai Xuan ",
          "Counting Rod ", "Tangut", "Khitan ", "Jurchen", "Seal", "Nushu",
          "Combining Diacritical Marks", "IPA Extensions", "Phonetic Extensions",
          "Spacing Modifier Letters", "General Punctuation", "Basic Latin")
PROPERTIES = {"Unified_Ideograph", "Ideographic", "Radical", "IDS_Binary_Operator",
              "IDS_Trinary_Operator", "IDS_Unary_Operator"}
# Characters outside the property filters found in the source cross-check.
EXTRA = {
    "JIS": {0x0385, 0x2155, 0x2985, 0x2986},
    "CCCII": {0x20A1, 0x20A8, 0x225E, 0x22A4, 0x22C5, 0x22EE},
    "CBETA": {0x1F78B},
    "annotation": {0xFFF9, 0xFFFA, 0xFFFB, 0xFEFF},
}
SELECTORS = set(range(0xFE00, 0xFE10)) | set(range(0xE0100, 0xE01F0))


def inputs(cache, offline, names=None):
    cache.mkdir(parents=True, exist_ok=True)
    files = {}
    if names is None:
        names = LOCK["sha256"]
    for name in names:
        digest = LOCK["sha256"][name]
        path = cache / digest
        if not path.exists() and not offline:
            url = (f"https://www.unicode.org/ivd/data/{LOCK['ivd']}/{name}"
                   if name == "IVD_Sequences.txt" else
                   "https://raw.githubusercontent.com/unicode-org/unicodetools/"
                   f"{LOCK['revision']}/unicodetools/data/ucd/{name}")
            with urlopen(url, timeout=90) as response:
                raw = response.read()
            if sha256(raw).hexdigest() != digest:
                raise ValueError(f"Source changed: {name}")
            path.write_bytes(raw)
        raw = path.read_bytes()
        if sha256(raw).hexdigest() != digest:
            raise ValueError(f"Invalid cache: {name}")
        files[name] = raw.decode("utf-8-sig")
    return files


def records(data):
    for line in data.splitlines():
        line = line.partition("#")[0].strip()
        if line:
            yield [field.strip() for field in line.split(";")]


def points(field):
    bounds = [int(x, 16) for x in field.split("..")]
    return range(bounds[0], bounds[-1] + 1)


def ranges(values):
    for _, group in groupby(enumerate(sorted(values)), lambda x: x[1] - x[0]):
        seq = [x for i, x in group]
        yield f"{seq[0]:04X}" if len(seq) == 1 else f"{seq[0]:04X}..{seq[-1]:04X}"


def chunks(values):
    # Keep even the largest regional inventories readable in TSV viewers.
    spans = list(ranges(values))
    for offset in range(0, len(spans), 128):
        yield " ".join(spans[offset:offset + 128])


def repertoire(data, upstream):
    assigned, controls, named = set(), set(SELECTORS), set()
    for cp, name, cat, *_ in records(data["UnicodeData.txt"]):
        if cat in {"Co", "Cs", "Cc", "Cn"}:
            continue
        x = int(cp, 16)
        if name.endswith(", First>"):
            first = x
        elif name.endswith(", Last>"):
            assigned.update(range(first, x + 1))
        else:
            assigned.add(x)
            if cat in {"Cf", "Zl", "Zp"}:
                controls.add(x)
            if any(key in name for key in ("IDEOGRAPH", "CJK ", "KATAKANA", "HIRAGANA")):
                named.add(x)
    groups = {"upstream": upstream, "by-name": named, **EXTRA}
    for filename, group, match in [
        ("Blocks", "blocks", lambda s: s.startswith(BLOCKS)),
        ("Blocks", "Han", lambda s: s.startswith(("CJK Unified Ideographs",
                                                 "CJK Compatibility Ideographs"))),
        ("Scripts", "scripts", lambda s: s in SCRIPTS),
        ("ScriptExtensions", "extensions", lambda s: CODES.intersection(s.split())),
        ("PropList", "properties", lambda s: s in PROPERTIES),
        ("EastAsianWidth", "width", lambda s: s in {"W", "H", "F", "A"}),
    ]:
        groups[group] = {x for bounds, prop in records(data[filename + ".txt"])
                         if match(prop) for x in points(bounds)}
    groups = {k: v & assigned for k, v in groups.items()}
    selected = set.union(*groups.values())
    groups["text"] = selected - controls
    groups["layout"] = (selected | SELECTORS) & controls & assigned
    return groups


def references(data):
    refs = defaultdict(set)
    for path, raw in data.items():
        if path.startswith("Unihan/"):
            for line in raw.splitlines():
                if not line or line.startswith("#"):
                    continue
                field, *values = line.split()
                for cp in points(field):
                    for value in values:
                        refs[Path(path).stem].add((cp, value))
        elif path.endswith("Sources.txt"):
            for line in raw.splitlines():
                if line.startswith("U+"):
                    cp, key, values = line.split("\t")
                    if key.endswith("Src"):
                        for value in values.split():
                            refs[key].add((int(cp[2:], 16), value))
    return refs


def sequences(data, bases):
    seq = defaultdict(set)
    for filename, group in [("StandardizedVariants.txt", "SVS"),
                            ("emoji/emoji-variation-sequences.txt", "presentation")]:
        for pair, description, *conditions in records(data[filename]):
            cp, vs = (int(p, 16) for p in pair.split())
            if cp in bases:
                seq[group].add((cp, vs, " ".join([description, *conditions]).strip()))
    return seq


def registry(raw):
    collections = defaultdict(set)
    for pair, collection, identifier in records(raw):
        cp, vs = (int(p, 16) for p in pair.split())
        if not 0xE0100 <= vs <= 0xE01EF:
            raise ValueError(pair)
        collections[collection].add((cp, vs, identifier))
    return collections


def face_maps(root):
    faces = {}
    for family in ("Sans", "Serif"):
        path = root / family / "OTC" / f"Noto{family}CJK-Regular.ttc"
        with TTCollection(path, lazy=True) as collection:
            for face in collection.fonts:
                name = face["name"].getDebugName(6)
                cmap = {cp for cp, glyph in face.getBestCmap().items() if glyph != ".notdef"}
                pairs = {(cp, vs) for table in face["cmap"].tables if table.format == 14
                         for vs, entries in table.uvsDict.items() for cp, glyph in entries
                         if cp in cmap and glyph != ".notdef"}
                faces[name] = cmap, pairs
    return faces


def table(path, header, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow(header.split())
        writer.writerows(rows)


def pairs(rows):
    return {(cp, vs) for cp, vs, _ in rows}


def build(files, faces, out):
    out.mkdir(exist_ok=True, parents=True)
    all_bases = set.union(*(v[0] for v in faces.values()))
    ivd = registry(files["IVD_Sequences.txt"])
    ivs = set.union(*(pairs(rows) for rows in ivd.values()))
    targets, variants, refs = [], [], []
    for version in VERSIONS:
        data = {k.split("/", 1)[1]: v for k, v in files.items() if k.startswith(version + "/")}
        groups = repertoire(data, all_bases)
        targets.append(groups)
        variants.append(sequences(data, groups["text"]))
        refs.append(references(data))
        for source, rows in refs[-1].items():
            missing = {cp for cp, _ in rows} - groups["text"]
            if missing:
                raise ValueError((source, sorted(missing)[:10]))
        table(out / f"targets-{version}.tsv", "group inclusive_hex_ranges",
              ((k, " ".join(ranges(v))) for k, v in sorted(groups.items())))
    old, draft = targets
    if {cp for cp, vs in ivs} - (old["text"] | draft["text"]):
        raise ValueError("Untracked IVD base")
    for key in ("text", "Han", "layout"):
        print(key, len(old[key]), len(draft[key]), "added", len(draft[key] - old[key]),
              "removed", len(old[key] - draft[key]))
    table(out / "target-changes.tsv", "target stable draft added removed",
          ((key, len(old[key]), len(draft[key]), " ".join(ranges(draft[key] - old[key])),
            " ".join(ranges(old[key] - draft[key]))) for key in sorted(old)))
    keys = sorted(refs[0].keys() | refs[1].keys())
    table(out / "reference-counts.tsv", "property stable_records draft_records added removed",
          ((key, len(refs[0][key]), len(refs[1][key]), len(refs[1][key] - refs[0][key]),
            len(refs[0][key] - refs[1][key])) for key in keys))
    table(out / "regional-targets-by-source.tsv", "property status inclusive_hex_ranges",
          ((key, status, chunk)
           for key in keys if key.startswith("kIRG_")
           for status, rows in (("stable", refs[0][key]),
                                ("added", refs[1][key] - refs[0][key]),
                                ("removed", refs[0][key] - refs[1][key]))
           for chunk in chunks({cp for cp, _ in rows})))
    table(out / "references.tsv", "property scalar reference status",
          ((key, f"{cp:04X}", value, "both" if (cp, value) in refs[0][key] and (cp, value) in refs[1][key]
            else "stable" if (cp, value) in refs[0][key] else "draft")
           for key in keys
           for cp, value in sorted(refs[0][key] | refs[1][key])))
    table(out / "sequences.tsv", "snapshot source base selector identifier_or_description",
          ((version, key, f"{cp:04X}", f"{vs:04X}", label)
           for version, entries in zip((*VERSIONS, LOCK["ivd"]), (*variants, ivd))
           for key, rows in sorted(entries.items()) for cp, vs, label in sorted(rows)))
    ivd_ranges = defaultdict(set)
    for collection, rows in ivd.items():
        for cp, vs, _ in rows:
            ivd_ranges[collection, vs].add(cp)
    table(out / "ivd-targets.tsv", "collection selector inclusive_base_ranges",
          ((key, f"{vs:04X}", chunk)
           for (key, vs), bases in sorted(ivd_ranges.items()) for chunk in chunks(bases)))
    sets = {"IVD": ivs, **{key: pairs(rows) for key, rows in sorted(ivd.items())}}
    for key in ("SVS", "presentation"):
        sets[key] = pairs(variants[0][key])
        sets[key + "_draft"] = pairs(variants[1][key])
    union = all_bases, set.union(*(v[1] for v in faces.values()))
    targets_by_type = {"text18": old["text"], "Han18": old["Han"],
                       "text19_added": draft["text"] - old["text"],
                       "Han19_added": draft["Han"] - old["Han"]}

    def metrics():
        yield ["target", *map(len, targets_by_type.values()), *map(len, sets.values())]
        for name, (cmap, uv) in [("union", union), *sorted(faces.items())]:
            yield [name, *(len(cmap & v) for v in targets_by_type.values()),
                   *(len(uv & v) for v in sets.values())]

    table(out / "target-regular.tsv", " ".join(["face", *targets_by_type, *sets]), metrics())
    print("IVD", len(ivs), "pairs", sum(map(len, ivd.values())), "records")
    return targets, refs, variants, ivd


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    build(inputs(args.cache or args.output / "cache", args.offline), face_maps(ROOT), args.output)

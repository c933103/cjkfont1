"""Strict per-position byte tests, independent source comparisons and NFC checks."""
import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import re
import unicodedata as ud

from audit_regional_mappings import edges, read_source
from audit_unihan_sources import references


def load(cache, offline):
    cache.mkdir(exist_ok=True, parents=True)
    data = {}
    for manifest in ("regional_sources.json", "unihan_sources.json"):
        for item in json.loads(Path(__file__).with_name(manifest).read_text(encoding="utf-8")):
            if item["id"] in ("CCCII", "HKIUG", "EACC", "kCCCII", "CNS15", "CBETA", "DWPI"):
                data[item["id"]] = read_source(item, cache, offline)
    data["svs"] = read_source({
        "id": "SVS", "repo": "unicode-org/unicodetools",
        "ref": "dab2709cbea876ec702b6cb150921e8e611e4891",
        "path": "unicodetools/data/ucd/18.0.0/StandardizedVariants.txt",
        "blob": "858def274dee8a1d27ef0bada3ee60a4d5a232aa",
    }, cache, offline)
    return data


def han(s):
    return len(s) == 1 and ud.name(s, "").startswith(
        ("CJK UNIFIED IDEOGRAPH-", "CJK COMPATIBILITY IDEOGRAPH-"))


def svs_map(data):
    return {chr(int(compat, 16)): chr(int(base, 16)) + chr(int(vs, 16))
            for base, vs, compat in re.findall(
                r"^([0-9A-F]+) ([0-9A-F]+); CJK COMPATIBILITY IDEOGRAPH-([0-9A-F]+);",
                data, re.M)}


def sources(data, name):
    return [(k, chr(int(v, 16))) for k, v in edges(name, data[name.split("-")[0]])]


def codec_rows(codec, kind):
    if kind == "core":
        raw = (i.to_bytes(2, "big") for lo, hi in ((0xA440, 0xC67E), (0xC940, 0xF9D5))
               for i in range(lo, hi + 1) if 0x40 <= i % 256 <= 0x7E or 0xA1 <= i % 256 <= 0xFE)
    elif kind == "94":
        prefixes = (b"", b"\x8f") if codec == "euc_jis_2004" else (b"\x8f",)
        raw = (p + bytes((i + 160, j + 160)) for p in prefixes for i in range(1, 95)
               if not (codec == "euc_jis_2004" and p and i not in (1, 3, 4, 5, 8, 12, 13, 14, 15)
                       and i < 78) for j in range(1, 95))
    else:
        raw = (bytes((i, j)) for i in range(129, 255) for j in range(64, 255))
    for code in raw:
        try:
            s = code.decode(codec, "strict")
        except UnicodeDecodeError:
            if kind == "core":
                raise
            continue
        if kind == "94" or han(s):
            yield code.hex().upper(), s


def compare(label, rows, encode, decode, out, issues):
    # Unicode-side population is the unique set of original decoded strings.
    for norm in ("raw", "NFC", "NFKC"):
        counts = Counter()
        original = set()
        for key, text in rows:
            original.add(text)
            value = text if norm == "raw" else ud.normalize(norm, text)
            try:
                back = encode(value)
                status = "exact" if back == key else "changed"
            except (UnicodeEncodeError, KeyError):
                back = "-"
                status = "unencodable"
            counts[status] += 1
            if status != "exact":
                issues.writerow([label, norm, key, points(text), points(value), back])
        exact_unicode = 0
        for text in original:
            value = text if norm == "raw" else ud.normalize(norm, text)
            try:
                exact_unicode += decode(encode(value)) == text
            except (UnicodeError, KeyError):
                pass
        out.writerow([label, norm, len(rows), counts["exact"], counts["changed"],
                      counts["unencodable"], len(original), exact_unicode])


def points(s):
    return " ".join(f"U+{ord(c):04X}" for c in s)


def report(data, folder):
    def writer(name, header):
        f = (folder / name).open("w", encoding="utf-8", newline="")
        handles.append(f)
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(header.split())
        return w

    handles = []
    try:
        out = writer("roundtrips.tsv", "profile normalization positions exact_bytes changed_bytes "
                     "unencodable unique_strings exact_unicode")
        issues = writer("byte-failures.tsv", "profile form source original transformed reencoded")
        library = writer("library-inverses.tsv", "profile rows distinct_sources distinct_outputs "
                         "ambiguous_sources shared_outputs rows_unique_both_ways")
        for name in ("CCCII", "EACC-ideographs", "HKIUG", "CNS15", "CBETA", "DWPI"):
            rows = sources(data, name)
            left, right = Counter(k for k, _ in rows), Counter(s for _, s in rows)
            library.writerow([name, len(rows), len(left), len(right),
                              sum(n > 1 for n in left.values()), sum(n > 1 for n in right.values()),
                              sum(left[k] == right[s] == 1 for k, s in rows)])
        ccc = sources(data, "CCCII")
        forward = dict(ccc)
        reverse = {s: k for k, s in ccc}
        if len(forward) != len(ccc) or len(reverse) != len(ccc):
            raise ValueError("CCCII table has no exact inverse")
        def ccc_encode(value):
            return "".join(reverse[ch] for ch in value)

        def ccc_decode(code):
            return "".join(forward[code[i:i + 6]] for i in range(0, len(code), 6))

        compare("CCCII", ccc, ccc_encode, ccc_decode, out, issues)
        compare("CCCII-Han", [(k, s) for k, s in ccc if han(s)],
                ccc_encode, ccc_decode, out, issues)
        for codec, scope in (("big5", "core"), ("big5hkscs", "2"), ("cp950", "2"),
                             ("gb2312", "2"), ("gbk", "2"), ("gb18030", "2"),
                             ("euc_kr", "2"), ("cp932", "2"), ("euc_jp", "2"),
                             ("euc_jp", "94"), ("euc_jis_2004", "94")):
            label = codec + {"core": "-core", "2": "-2B-Han", "94": "-94-grid"}[scope]
            compare(label, list(codec_rows(codec, scope)),
                    lambda s: s.encode(codec, "strict").hex().upper(),
                    lambda k: bytes.fromhex(k).decode(codec, "strict"), out, issues)
        audit = writer("cccii-reference-review.tsv", "source UCM kCCCII status")
        index = references(data["kCCCII"])
        for key, refs in sorted(index.items()):
            glyph = forward.get(key)
            if glyph and {ord(glyph)} == refs:
                continue
            status = "absent" if not glyph else "different" if ord(glyph) not in refs else "multiple"
            audit.writerow([key, points(glyph) if glyph else "-",
                            " ".join(f"U+{cp:04X}" for cp in sorted(refs)), status])
        # Experimental escape from normalization loss: explicitly map compatibility
        # characters to standardized sequences, with an inverse over whole tokens.
        svs = svs_map(data["svs"])
        protected = defaultdict(set)
        for key, text in ccc:
            protected[ud.normalize("NFC", svs.get(text, text))].add(key)
        if len(protected) != len(ccc) or any(len(v) != 1 for v in protected.values()):
            raise ValueError("SVS-assisted recovery is ambiguous")
        for key, text in ccc:
            if protected[ud.normalize("NFC", svs.get(text, text))] != {key}:
                raise ValueError(key)
        # Inverse parse after normalizing a stream, with no saved token boundaries.
        for keys in (list(forward), sorted(forward)):
            stream = "".join(svs.get(forward[k], forward[k]) for k in keys)
            tokens = re.findall(r".[\uFE00-\uFE0F]?", ud.normalize("NFC", stream), re.S)
            if len(tokens) != len(keys) or any(protected.get(t) != {k} for t, k in zip(tokens, keys)):
                raise ValueError("SVS stream recovery failed")
        print("CCCII single-token SVS + NFC inverse:", len(protected),
              "including", sum(s in svs for k, s in ccc), "substitutions")
    finally:
        for f in handles:
            f.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    report(load(args.output / "cache", args.offline), args.output)

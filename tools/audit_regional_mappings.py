"""Audit mapping ambiguity in pinned tables. This does not establish glyph identity."""
import argparse
from collections import defaultdict
import csv
import hashlib
import itertools
import json
from pathlib import Path
import re
from urllib.parse import quote
from urllib.request import urlopen


def read_source(item, cache, offline):
    path = cache / item["blob"]
    if path.exists() or offline:
        raw = path.read_bytes()
    else:
        url = "https://raw.githubusercontent.com/{repo}/{ref}/".format(**item)
        with urlopen(url + quote(item["path"]), timeout=60) as stream:
            raw = stream.read()
    if hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest() != item["blob"]:
        raise ValueError(f"Bad source digest for {item['id']}")
    if not path.exists():
        path.write_bytes(raw)
    return raw.decode("utf-8-sig")


def edges(name, data):
    """Keep the primary export column and each explicitly listed alternative row."""
    if name == "DWPI":
        # Parse as text. Never import the vendor-derived code.
        yield from re.findall(
            r"'(GJ\d{6})': \{[^}]*?'v': 'U\+([0-9A-F]+)',\s*'active': True", data)
    elif name.startswith("CBETA"):
        for row in csv.DictReader(data.splitlines(), delimiter="\t"):
            yield row["ID"], row["pua"].removeprefix("U+")
    elif name == "CCCII":
        for line in data.split("CHARMAP\n", 1)[1].split("END CHARMAP")[0].splitlines():
            target, code, flag = line.split()
            if flag != "|0":
                raise ValueError(line)
            yield code.replace("\\x", "").upper(), target[2:-1]
    elif name in ("EACC", "EACC-ideographs"):
        for line in data.splitlines():
            code, target, _, label = line.split(",", 3)
            if name == "EACC" or label.startswith("East Asian ideograph"):
                yield code, target
    elif name == "HKIUG":
        for line in data.splitlines():
            if not line.startswith("#"):
                code, target, *_ = line.split("\t")
                yield code[2:].upper(), target[2:]
    elif name == "CNS15":
        for line in data.splitlines():
            code, target = line.split()
            yield code, target
    else:
        raise ValueError(name)


def private(cp):
    return (0xE000 <= cp <= 0xF8FF or 0xF0000 <= cp <= 0xFFFFD
            or 0x100000 <= cp <= 0x10FFFD)


def audit(inputs, summary, details):
    tables = {}
    summary.writerow(["source", "rows", "source_ids", "targets", "multi_target_ids",
                      "shared_targets", "ids_at_shared_targets", "pua_targets"])
    details.writerow(["type", "source", "key", "values"])
    for name, data in inputs.items():
        forward, reverse = defaultdict(set), defaultdict(set)
        count = 0
        for key, value in edges(name, data):
            cp = int(value, 16)
            forward[key].add(cp)
            reverse[cp].add(key)
            count += 1
        if not count:
            raise ValueError(f"No mappings in {name}")
        tables[name] = (forward, reverse)
        multiple = {k: v for k, v in forward.items() if len(v) > 1}
        shared = {k: v for k, v in reverse.items() if len(v) > 1}
        summary.writerow([name, count, len(forward), len(reverse), len(multiple),
                          len(shared), len(set().union(*shared.values())),
                          sum(map(private, reverse))])
        for key, codes in sorted(multiple.items()):
            details.writerow(["multiple", name, key, " ".join(f"U+{c:04X}" for c in sorted(codes))])
        for cp, ids in sorted(shared.items()):
            details.writerow(["shared", name, f"U+{cp:04X}", " ".join(sorted(ids))])

    for a, b in itertools.combinations(tables, 2):
        (fa, ra), (fb, rb) = tables[a], tables[b]
        for cp in sorted(ra.keys() & rb.keys()):
            if private(cp):
                details.writerow(["PUA-overlap", a + "/" + b, f"U+{cp:04X}",
                                  " ".join(sorted(ra[cp])) + " / " + " ".join(sorted(rb[cp]))])
        if {a, b} == {"EACC", "CCCII"}:
            for key in sorted(fa.keys() & fb.keys()):
                if fa[key] != fb[key]:
                    values = [" ".join(f"U+{c:04X}" for c in sorted(t[key])) for t in (fa, fb)]
                    details.writerow(["same-bytes", a + "/" + b, key, " / ".join(values)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    cache = args.output / "cache"
    cache.mkdir(parents=True, exist_ok=True)
    manifest = Path(__file__).with_name("regional_sources.json")
    inputs = {item["id"]: read_source(item, cache, args.offline)
              for item in json.loads(manifest.read_text(encoding="utf-8"))}
    inputs["EACC-ideographs"] = inputs["EACC"]
    with (args.output / "summary.tsv").open("w", encoding="utf-8", newline="") as summary, \
            (args.output / "review.tsv").open("w", encoding="utf-8", newline="") as details:
        audit(inputs, csv.writer(summary, delimiter="\t", lineterminator="\n"),
              csv.writer(details, delimiter="\t", lineterminator="\n"))


if __name__ == "__main__":
    main()

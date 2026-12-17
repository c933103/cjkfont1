"""Regenerate the 0.111 gap ledgers and the unencoded IVS component bank.

Pass a directory of cached registry.py inputs plus dump.tar.gz and an empty
output folder. The offline builder uses the resulting tables, not the dump.
"""

from argparse import ArgumentParser
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import lzma
from pathlib import Path
import re
from tarfile import open as archive

from repertoire import MAP, WORK, ivd, rows, target, uvs, ROOT
from registry import INPUTS, registry, table
from unicode_targets import sequences
import uharfbuzz as hb

DUMP = "1b430fc71766d5481dc9855a212a7799c6a0a4d3114ca8e13489f6297e6bdf42"
SOURCES = WORK / "glyphs/extended"
ALIAS = re.compile(r"99:0:0:0:0:200:200:([^:$]+)(?::0:0:0)?")
HD_INDEX = {"KS": "koseki-", "TK": "toki-", "JT": "juki-"}


def measured():
    # Read the two published Regular collections independently of the new resolver.
    reference = None
    for family in ("Sans", "Serif"):
        for part in ("Unicode", "Han"):
            path = (
                ROOT
                / "CJKFont1/Unicode/0.111"
                / family
                / f"CJKFont1{part}{family}-Regular.ttc"
            )
            data = path.read_bytes()
            (row,) = [
                r
                for r in rows(ROOT / "CJKFont1/Unicode/0.111/coverage.tsv")
                if r["family"] == family and r["weight"] == "Regular"
            ]
            assert (
                sha256(data).hexdigest()
                == row["sha256" if part == "Unicode" else "han_sha256"]
            )
            blob = hb.Blob(data)
            for i in range(hb.Face(blob).count):
                face = hb.Font(hb.Face(blob, i))
                if part == "Unicode" and i < int(row["editions"]):
                    found = uvs(face)
                    assert all(found.values())
                    if reference is None:
                        reference = set(found)
                    assert set(found) == reference
                else:
                    assert not face.face.variation_selectors
    return reference


def read_dump(tar, filename, wanted=None):
    with tar.extractfile(filename) as source:
        for raw in source:
            if raw.count(b"|") != 2:
                continue
            key, _, strokes = raw.split(b"|")
            key = key.strip().replace(b"\\@", b"@").decode()
            if wanted is None or key in wanted:
                yield key, strokes.strip().decode()


def bank(tar, latest, roots, out):
    # Preserve old shapes and component pins, including references reached
    # from both generations of the data. Never replace an existing name.
    with lzma.open(SOURCES / "strokes.tsv.xz", "rt", encoding="utf-8") as f:
        ids = {r["source"]: r["form"] for r in csv.DictReader(f, delimiter="\t")}
    todo = set(roots)
    extra = {}
    while todo:
        unresolved = set()
        while todo:
            name = todo.pop()
            if name in ids or name in extra:
                continue
            if name not in latest:
                unresolved.add(name)
                continue
            extra[name] = latest[name]
            for stroke in latest[name].split("$"):
                parts = stroke.split(":")
                if parts[0] == "99":
                    todo.add(parts[7])
        if unresolved:
            assert all("@" in k for k in unresolved)
            latest.update(read_dump(tar, "dump_all_versions.txt", unresolved))
            assert unresolved <= latest.keys(), unresolved - latest.keys()
            todo = unresolved
    with lzma.open(out / "variants.tsv.xz", "wt", encoding="utf-8", newline="") as f:
        f.write("form\tsource\tstrokes\n")
        for i, key in enumerate(sorted(extra), 155856):
            ids[key] = f"g{i:08d}"
            f.write(f"{ids[key]}\t{key}\t{extra[key]}\n")
    return ids


def generate(cache, out):
    out.mkdir(exist_ok=True, parents=True)

    def checked(key):
        data = (cache / key).read_bytes()
        assert sha256(data).hexdigest() == INPUTS[key][1]
        return data.decode()

    iv = registry(checked("ivd"))
    names = defaultdict(dict)
    for coll, records in iv.items():
        for c, v, identifier in records:
            assert coll not in names[c, v]
            names[c, v][coll] = identifier
        assert {(c, v) for c, v, _ in records} == ivd()[coll]
    svs = {
        (c, v): s
        for c, v, s in sequences(
            {
                "StandardizedVariants.txt": checked("svs"),
                "emoji/emoji-variation-sequences.txt": "",
            },
            target("text"),
        )["SVS"]
    }
    before = measured()
    gap = names.keys() - before
    assert (
        len(names) == 29642
        and len(gap) == 12242
        and len(svs) == 1063
        and len(svs.keys() - before) == 635
    )
    assert before <= names.keys() | svs.keys()
    with (cache / "dump.tar.gz").open("rb") as f:
        assert sha256(f.read()).hexdigest() == DUMP
    with archive(cache / "dump.tar.gz", "r:gz") as tar:
        assert (
            tar.extractfile("LICENSE.txt").read()
            == (SOURCES / "GlyphWiki-LICENSE.txt").read_bytes()
        )
        data = dict(read_dump(tar, "dump_newest_only.txt"))

        def chain(key):
            path = []
            while True:
                assert key not in path and key != "u3013", key
                path.append(key)
                match = ALIAS.fullmatch(data[key])
                if not match:
                    return path
                key = match[1]

        paths = {p: chain("u%x-u%x" % p) for p in names}
        root = {p: path[-1] for p, path in paths.items()}
        ids = bank(tar, data, {root[p] for p in gap}, out)
    siblings = defaultdict(list)
    for p, collections in names.items():
        for coll in collections:
            siblings[coll, p[0], root[p]].append(p)
    old = defaultdict(list)
    audit = []
    for r in rows(MAP / "mj.tsv"):
        c, v, donor = (int(r[k], 16) for k in ("base", "selector", "donor"))
        p = c, v
        assert p in before and names[p]["Moji_Joho"] == r["MJ"]
        if not r["evidence"][0].isdigit():
            continue
        q = c, donor
        assert names[q]["Adobe-Japan1"] == "CID+" + r["evidence"].split("/")[1]
        old[c, root[q]].append(p)
        matches = siblings["Adobe-Japan1", c, root[p]]
        result = (
            "ambiguous"
            if len(matches) > 1
            else (
                "same-root"
                if q in matches
                else "other-AJ" if matches else "different-root"
            )
        )
        audit.append(
            [
                r["base"],
                r["selector"],
                r["MJ"],
                r["evidence"],
                r["donor"],
                root[p],
                root[q],
                result,
            ]
        )
    assert len(audit) == 2435
    table(
        out / "jis-audit.tsv",
        "base selector MJ provisional_JIS_CID donor pair_root donor_root check",
        audit,
    )
    inventory = []
    for p in sorted(gap):
        c, v = p
        n = names[p]
        key = root[p]
        sibling = {q for coll in n for q in siblings[coll, c, key] if q != p}
        prior = {q for q in old[c, key] if n.keys() & names[q].keys()}
        mj = n.get("Moji_Joho", "-")
        hd = n.get("Hanyo-Denshi", "-")
        indices = []
        if mj != "-":
            indices.append("jmj-" + mj[2:])
        if hd[:2] in HD_INDEX:
            indices.append(HD_INDEX[hd[:2]] + hd[2:].lower())
        checks = {k: chain(k)[-1] for k in indices if k in data}
        if sibling:
            action = "distinct-drawing"
        elif prior:
            action = "review-JIS"
        elif any(value != key for value in checks.values()):
            action = "review-index"
        else:
            action = "add"
        matches = siblings["Adobe-Japan1", c, key]
        aj = ",".join(
            f"{s:X}/" + names[c, s]["Adobe-Japan1"] for _, s in sorted(matches)
        )
        inventory.append(
            (
                f"{c:X}",
                f"{v:X}",
                mj,
                hd,
                n.get("CAAPH", "-"),
                action,
                ids[key],
                ">".join(paths[p]),
                aj or "-",
                ",".join(k + "=" + value for k, value in checks.items()) or "-",
                ",".join(f"{s:X}" for _, s in sorted(sibling | prior)) or "-",
            )
        )
    table(
        out / "ivs-gaps.tsv",
        "base selector MJ HD CAAPH action form path same_root_AJ index_roots conflicts",
        inventory,
    )
    comp = {
        (int(r["base"], 16), int(r["selector"], 16)): r["scalar"]
        for r in rows(MAP / "compat.tsv")
    }
    standard = []
    for p in sorted(svs.keys() - before):
        c, v = p
        if p in comp:
            assert svs[p] == "CJK COMPATIBILITY IDEOGRAPH-" + comp[p]
        standard.append(
            (
                f"{c:X}",
                f"{v:X}",
                comp.get(p, "-"),
                "add" if p in comp else "design-review",
                svs[p],
            )
        )
    table(out / "svs-gaps.tsv", "base selector scalar action description", standard)
    print(
        Counter(r[5] for r in inventory),
        Counter(r[3] for r in standard),
        Counter(r[-1] for r in audit),
    )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("cache", type=Path)
    cli.add_argument("out", type=Path)
    args = cli.parse_args()
    generate(args.cache, args.out)

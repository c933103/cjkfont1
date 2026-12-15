"""Reproduce the mapping and partition inputs. Only a refresh needs a network."""

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import sys
from urllib.request import urlopen
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from audit_japanese_admin import mj_rows, MJ_SHA
from audit_mark_codes import cmap_mappings
from release_repertoires import IRG_SHA256
from unicode_targets import LOCK, ranges, records, registry, table

MAP = ROOT / "work/mappings/unicode"
ADOBE = "f5cf3bca7fdfeaceb77aa82847e974f2306c20b4"
UCD = "https://raw.githubusercontent.com/unicode-org/unicodetools/" + LOCK["revision"]
INPUTS = {
    "ivd": (
        "https://www.unicode.org/ivd/data/" + LOCK["ivd"] + "/IVD_Sequences.txt",
        LOCK["sha256"]["IVD_Sequences.txt"],
    ),
    "svs": (
        UCD + "/unicodetools/data/ucd/18.0.0/StandardizedVariants.txt",
        LOCK["sha256"]["18.0.0/StandardizedVariants.txt"],
    ),
    "MJ.xlsx": ("https://moji.or.jp/wp-content/uploads/2024/01/mji.00602.xlsx", MJ_SHA),
    "UniJISX02132004-UTF32-H": (
        "https://raw.githubusercontent.com/adobe-type-tools/cmap-resources/"
        + ADOBE
        + "/Adobe-Japan1-7/CMap/UniJISX02132004-UTF32-H",
        "d884040ff6b96e3e9820072713d1b4d77c6b89b48c862f2bf8367e96d50a0c93",
    ),
    "unihan.zip": (
        "https://www.unicode.org/Public/18.0.0/ucd/Unihan.zip",
        "4c93ea9c1f636451729a840978f1667a53886af37ba854fdcce109721c63d43e",
    ),
}


def load(cache):
    cache.mkdir(exist_ok=True, parents=True)
    files = {}
    for key, (url, expected) in INPUTS.items():
        path = cache / key
        if not path.exists():
            with urlopen(url, timeout=120) as response:
                data = response.read()
            if sha256(data).hexdigest() != expected:
                raise ValueError(f"Review changed input {key}")
            path.write_bytes(data)
        data = path.read_bytes()
        if sha256(data).hexdigest() != expected:
            raise ValueError(f"Corrupt input {key}")
        files[key] = data
    return files


def jis_code(position):
    plane, row, cell = map(int, position.split("-"))
    if plane not in (1, 2) or not (1 <= row <= 94 and 1 <= cell <= 94):
        raise ValueError(position)
    data = (b"" if plane == 1 else b"\x8f") + bytes((row + 160, cell + 160))
    return ord(data.decode("euc_jis_2004"))


def pair(s):
    a, b = s.split("_")
    return int(a, 16), int(b, 16)


def mj_links(rows, ivd, cmap, compat):
    # Count every class-0 source, including records that have no IVS.
    counts = Counter(r["N"] for r in rows if r.get("P") == "0")
    aj = {(c, int(g[4:])): s for c, s, g in ivd["Adobe-Japan1"]}
    mj = {(c, s): g for c, s, g in ivd["Moji_Joho"]}
    hd = {(c, s): g for c, s, g in ivd["Hanyo-Denshi"]}
    for r in rows:
        if "F" not in r:
            continue
        for text in r["F"].split(";"):
            c, s = p = pair(text)
            if mj[p] != r["C"]:
                raise ValueError(f"Registration changed for {r['C']}")
            if "G" in r:
                # Both selectors are explicitly implemented for this one form.
                base, donor = pair(r["G"])
                if base != c or compat[base, donor] != int(r["E"][2:], 16):
                    raise ValueError(r)
                evidence = r["E"]
            elif (
                r.get("P") == "0"
                and counts[r["N"]] == 1
                and r.get("E") == f"U+{c:04X}"
                and jis_code(r["N"]) == c
                and (c, cmap.get(c)) in aj
            ):
                donor = aj[c, cmap[c]]
                evidence = r["N"] + "/" + str(cmap[c])
            elif r["C"] in ("MJ025760", "MJ022335"):
                # Individual chart comparisons, independent of the JIS-2004 route.
                cid = {"MJ025760": 3056, "MJ022335": 1481}[r["C"]]
                donor = aj[c, cid]
                evidence = "chart/" + str(cid)
            else:
                continue
            yield (f"{c:X}", f"{s:X}", f"{donor:X}", r["C"], hd.get(p, "-"), evidence)


def refresh(cache, out):
    raw = load(cache)
    ivd = registry(raw["ivd"].decode())
    aj = {(c, s): g for c, s, g in ivd["Adobe-Japan1"]}
    assert aj[0x31350, 0xE0100] == aj[0x793A, 0xE0100] == "CID+19130"
    assert aj[0x6CE8, 0xE0102] == "CID+12869"
    cmap = dict(cmap_mappings(raw["UniJISX02132004-UTF32-H"].decode()))
    assert cmap[0x31350] == 19130
    compat = {
        tuple(int(x, 16) for x in p.split()): int(name.split("-")[-1], 16)
        for p, name, *_ in records(raw["svs"].decode())
        if name.startswith("CJK COMPATIBILITY IDEOGRAPH-")
    }
    assert len(compat) == len(set(compat.values())) == 1002
    out.mkdir(parents=True, exist_ok=True)
    table(
        out / "compat.tsv",
        "base selector scalar",
        [(f"{c:X}", f"{s:X}", f"{k:X}") for (c, s), k in sorted(compat.items())],
    )
    rows = list(mj_rows(cache / "MJ.xlsx", ("C", "E", "F", "G", "N", "P")))
    assert len(rows) == len({r["C"] for r in rows}) == 58862
    links = sorted(mj_links(rows, ivd, cmap, compat))
    assert (
        len(links) == len({r[:2] for r in links}) == len({(r[0], r[2]) for r in links})
    )
    table(out / "mj.tsv", "base selector donor MJ HD evidence", links)
    irg = ZipFile(BytesIO(raw["unihan.zip"])).read("Unihan_IRGSources.txt")
    assert sha256(irg).hexdigest() == IRG_SHA256
    core = {
        int(l.split()[0][2:], 16)
        for l in irg.decode().splitlines()
        if "\tkIICore\t" in l
    }
    assert len(core) == 9810
    import csv

    with (MAP / "sans.tsv").open(encoding="utf-8") as f:
        planned = {
            r["base"]: set(r["whole_character_reference"].split())
            for r in csv.DictReader(f, delimiter="\t")
        }
    refs = {c: set() for c in planned}
    for line in irg.decode().splitlines():
        if line.startswith("U+") and "\tkIRG_" in line:
            base, field, ids = line.split("\t")
            if base[2:] in refs:
                refs[base[2:]].update(ids.split())
    assert refs == planned
    (out / "iicore.txt").write_text("\n".join(ranges(core)) + "\n")
    print(len(links), "MJ links,", sum(r[4] != "-" for r in links), "also Hanyo-Denshi")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("cache", type=Path)
    cli.add_argument("out", type=Path)
    args = cli.parse_args()
    refresh(args.cache, args.out)

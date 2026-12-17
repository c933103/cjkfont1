"""Check the offline regional evidence independently from the compiled fonts."""

import csv
import lzma
from hashlib import sha256
from fontTools.ttLib import TTFont

from extension import SOURCES, additions
from repertoire import MAP, REGIONS, WORK, expand, ivd, rows, target


def macao_sources():
    path = SOURCES / "Hei_MSCS.ttf"
    assert sha256(path.read_bytes()).hexdigest() == (
        "237127afc4cae0a815aab1d32c2a0afb5c722d843b2ae6cdedc882aeb9b6aa76"
    )
    with TTFont(path) as t:
        cmap = t.getBestCmap()
        uvs = {
            (c, v): glyph or cmap[c]
            for table in t["cmap"].tables
            if table.format == 14
            for v, variants in table.uvsDict.items()
            for c, glyph in variants
        }
    glyphs = {r["form"]: r["glyph"] for r in rows(SOURCES / "mscs.tsv")}
    assert len(glyphs) == len(set(glyphs.values())) == 427
    data = list(rows(MAP / "mscs.tsv"))
    assert len(data) == len({r["reference"] for r in data}) == 443
    scalars = set()
    pairs = set()
    for r in data:
        key = r["form"]
        if r["scalar"] != "-":
            c = int(r["scalar"], 16)
            scalars.add(c)
            if key != "-":
                assert c in target("Han")
                if r["selector"] != "FE00":
                    assert glyphs[key] == cmap[c]
            else:
                assert c in cmap and c not in target("Han")
        if r["selector"] != "-":
            p = int(r["base"], 16), int(r["selector"], 16)
            assert glyphs[key] == uvs[p]
            pairs.add(p)
    assert len(scalars) == 364 and pairs == set(uvs)
    assert (scalars & target("Han")) == irg("M")
    assert {p for p in pairs if p[1] >= 0xE0100} == ivd()["MSARG"]
    assert {r["form"] for r in data} - {"-"} == set(glyphs)
    return set(glyphs)


def irg(letter):
    return {
        c
        for r in rows(WORK / "reports/regional-targets-by-source.tsv")
        if r["property"] == f"kIRG_{letter}Source" and r["status"] != "added"
        for c in expand(r["inclusive_hex_ranges"])
    }


def check_variants():
    # No IVD or GlyphWiki network access is needed for an ordinary build.
    ids = {}
    for filename, lo, hi in [
        ("strokes.tsv.xz", 12906, 155855),
        ("variants.tsv.xz", 155856, 167705),
    ]:
        with lzma.open(SOURCES / filename, "rt", encoding="utf-8") as f:
            bank = list(csv.DictReader(f, delimiter="\t"))
        assert len(bank) == hi - lo + 1
        assert {r["form"] for r in bank} == {f"g{i:08d}" for i in range(lo, hi + 1)}
        for r in bank:
            assert r["source"] not in ids
            ids[r["source"]] = r["form"]
    # The full component closure is checked by strokes.cjs when rendering.
    previous = set.union(*(ivd()[name] for name in ("Adobe-Japan1", "KRName", "MSARG")))
    provisional = set()
    for row in rows(MAP / "mj.tsv"):
        p = int(row["base"], 16), int(row["selector"], 16)
        previous.add(p)
        if row["evidence"][0].isdigit():
            provisional.add(p)
    assert len(previous) == 17400 and len(provisional) == 2435
    assert provisional == {
        (int(r["base"], 16), int(r["selector"], 16))
        for r in rows(MAP / "jis-audit.tsv")
    }
    pending = set.union(*ivd().values()) - previous
    assert len(pending) == 12242
    served = set()
    for r in rows(MAP / "ivs-gaps.tsv"):
        p = int(r["base"], 16), int(r["selector"], 16)
        pending.remove(p)
        for field, name in [
            ("MJ", "Moji_Joho"),
            ("HD", "Hanyo-Denshi"),
            ("CAAPH", "CAAPH"),
        ]:
            assert (r[field] != "-") == (p in ivd()[name])
        path = r["path"].split(">")
        assert path[0] == "u%x-u%x" % p and ids[path[-1]] == r["form"]
        if r["action"] == "add":
            assert r["conflicts"] == "-"
            if r["index_roots"] != "-":
                assert all(
                    item.split("=")[1] == path[-1]
                    for item in r["index_roots"].split(",")
                )
            assert all(m[p] == r["form"] for m in additions())
            served.add(p)
        else:
            assert r["action"] in {"review-index", "review-JIS", "distinct-drawing"}
            assert all(p not in m for m in additions())
    assert not pending and len(served) == 10883
    svs = list(rows(MAP / "svs-gaps.tsv"))
    keys = {(int(r["base"], 16), int(r["selector"], 16)) for r in svs}
    assert len(svs) == len(keys) == 635
    for m in additions():
        assert m.keys() - served <= keys and len(m) == 11473
    print("12,242 distinct IVS gaps and 635 SVS gaps checked against offline evidence")


def check():
    old = {f"g{i:08d}" for i in range(1, 12468)}
    new = {r["form"] for r in rows(MAP / "hk.tsv")}
    assert len(new) == 11 and not new & old
    mo = macao_sources()
    assert not (old | new) & mo
    sources = {tag: irg(letter) for tag, letter in zip(REGIONS, "JKGTH")}
    with lzma.open(SOURCES / "strokes.tsv.xz", "rt") as source:
        forms = [r["form"] for r in csv.DictReader(source, delimiter="\t")]
    assert len(set(forms)) == len(forms) == 142950
    assert not (old | new | mo) & set(forms)
    ids = set(forms)
    with lzma.open(MAP / "han.tsv.xz", "rt") as source:
        seen = set()
        for row in csv.DictReader(source, delimiter="\t"):
            c = int(row["base"], 16)
            assert c not in seen and c in target("Han") and row["default"] in ids
            seen.add(c)
            for tag, region in sources.items():
                if row[tag] != "-":
                    assert c in region and row[tag] in ids, (tag, row)
    assert len(seen) == 72617
    check_variants()
    print("MSCS reference glyphs, stable form IDs and regional links verified")


if __name__ == "__main__":
    check()

"""Check the offline regional evidence independently from the compiled fonts."""

import csv
import lzma
from hashlib import sha256
from fontTools.ttLib import TTFont

from extension import SOURCES, additions
from repertoire import sans_overrides
from repertoire import (
    symbols,
    corrections,
    MAP,
    REGIONS,
    WORK,
    expand,
    ivd,
    rows,
    target,
)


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
    for name, lo, hi in [("review", 167706, 171035), ("adjustments", 171036, 171051)]:
        bank = list(rows(SOURCES / (name + ".tsv")))
        assert len(bank) == hi - lo + 1
        for i, r in enumerate(bank, lo):
            assert r["source"] not in ids and r["form"] == f"g{i:08d}"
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
    reviewed = {
        (int(r["base"], 16), int(r["selector"], 16)): r
        for r in rows(MAP / "review.tsv")
    }
    audit = list(rows(MAP / "jis-chart.tsv"))
    assert len(audit) == 2435 and len(reviewed) == 1359 and len(corrections()) == 5
    assert provisional == {(int(r["base"], 16), int(r["selector"], 16)) for r in audit}
    assert all(
        r["MJ_page"].isdigit()
        and r["AJ_page"].isdigit()
        and (r["status"] == "corrected-MJ") == (r["donor"] != r["chosen"])
        for r in audit
    )
    assert all(
        (int(r["base"], 16), int(r["chosen"], 16)) in ivd()["Adobe-Japan1"]
        for r in audit
        if not r["chosen"].startswith("g0")
    )

    def read_keys(name):
        items = list(rows(MAP / name))
        keys = {(int(r["base"], 16), int(r["selector"], 16)): r for r in items}
        assert len(keys) == len(items), name
        return keys

    before = read_keys("jis-audit.tsv")
    assert len(read_keys("symbols.tsv")) == 45
    assert len(read_keys("review.tsv")) == 1359
    measured = read_keys("regular-chart.tsv")
    assert measured.keys() == provisional | reviewed.keys()
    for p, r in measured.items():
        for name, tag in [("Moji_Joho", "MJ"), ("Hanyo-Denshi", "HD")]:
            covered = p in ivd()[name]
            assert r[tag + "_page"].isdigit() == covered
            for family in ("Sans", "Serif"):
                score = r[family + "_" + tag].split("/")[0]
                assert (
                    (score.isdigit() and 0 < int(score) <= 10000)
                    if covered
                    else score == "-"
                )
    for p, r in read_keys("jis-chart.tsv").items():
        assert r["donor"] == before[p]["donor"] and r["MJ"] == before[p]["MJ"]
        assert (r["MJ_page"], r["HD_page"]) == (
            measured[p]["MJ_page"],
            measured[p]["HD_page"],
        )
    candidates = list(rows(MAP / "chart-scores.tsv"))
    assert len(candidates) == 5177
    assert {
        (int(r["base"], 16), int(r["selector"], 16))
        for r in candidates
        if r["candidate"] == "pair"
    } == measured.keys()
    assert all(ids[r["root"]] == r["form"] for r in candidates)
    assert sans_overrides() == {(0x59FF, 0xE0103): "hooked-top"}
    assert corrections()[(0x92CC, 0xE0101)] == ids["u92cc-jn"]
    assert all(
        corrections()[c, 0xE0103] == 0xE0102 for c in [0x6B21, 0x59FF, 0x8AEE, 0x8CC7]
    )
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
            entry = reviewed[p]
            assert (entry["MJ"], entry["HD"]) == (r["MJ"], r["HD"])
            assert all(
                m[p] == entry["form"] == ids[entry["source"]] for m in additions()
            )
    assert not pending and len(served) == 10883
    svs = list(rows(MAP / "svs-gaps.tsv"))
    keys = {(int(r["base"], 16), int(r["selector"], 16)) for r in svs}
    assert len(svs) == len(keys) == 635
    assert len(symbols()) == 45 and symbols().keys() == {
        (int(r["base"], 16), int(r["selector"], 16))
        for r in svs
        if r["action"] == "design-review"
    }
    for m in additions():
        assert (
            m.keys() - served - reviewed.keys() - {(0x92CC, 0xE0101)} <= keys
            and len(m) == 12850
        )
        for p, r in symbols().items():
            if r["form"].startswith("g0"):
                assert m[p] == ids["u%x-u%x" % p]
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

"""In-memory experiment only. No fonts or private assignments are published."""
import csv
from io import BytesIO
from pathlib import Path
from unicodedata import normalize

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
import uharfbuzz as hb


def fixture():
    path = Path(__file__).resolve().parents[1] / "work/reports/future/collisions.tsv"
    with path.open(encoding="utf-8") as f:
        rows = {int(r["scalar"][2:], 16): r["assignments"].split()
                for r in csv.DictReader(f, delimiter="\t")}
    # Synthetic, local test tokens only. A profile applies to one edition.
    profiles = sorted({item.split("/")[0] for ids in rows.values() for item in ids})
    markers = {p: 0xE100 + i for i, p in enumerate(profiles)}
    cmap = {cp: f"unknown{cp:X}" for cp in rows}
    cmap[0xE200] = "plainControl"
    cmap.update({cp: f"marker{cp:X}" for cp in markers.values()})
    rules, tests = [], []
    order = [".notdef", "vsControl", "puaControl", *cmap.values()]
    for cp, ids in rows.items():
        for item in ids:
            mark = markers[item.split("/")[0]]
            result = f"result{len(tests)}"
            tests.append((cp, mark, item, len(order)))
            order.append(result)
            rules.append(f"sub {cmap[cp]} {cmap[mark]} by {result};")

    font = FontBuilder(1000, isTTF=True)
    font.setupGlyphOrder(order)
    # Deliberately unsupported controls. Do not put either pair in a release.
    font.setupCharacterMap(cmap, uvs=[(0xF0001, 0xE0100, "vsControl"),
                                      (0xF0001, 0xE200, "puaControl")])
    pen = TTGlyphPen(None)
    pen.moveTo((100, 100))
    pen.lineTo((100, 800))
    pen.lineTo((800, 800))
    pen.lineTo((800, 100))
    pen.closePath()
    box = pen.glyph()
    font.setupGlyf({n: box for n in order})
    font.setupHorizontalMetrics({n: (1000, 100) for n in order})
    font.setupHorizontalHeader(ascent=880, descent=-120)
    font.setupNameTable({"familyName": "Private marker test", "styleName": "Regular"})
    font.setupOS2()
    font.setupPost()
    font.setupMaxp()
    features = ["languagesystem DFLT dflt;", "languagesystem hani dflt;",
                "feature rlig {", *rules, "} rlig;"]
    addOpenTypeFeaturesFromString(font.font, "\n".join(features))
    buf = BytesIO()
    font.save(buf)
    return hb.Font(hb.Face(buf.getvalue())), tests, cmap, order


def main():
    font, tests, cmap, order = fixture()
    gid = {name: i for i, name in enumerate(order)}

    def shape(cps, direction="ltr", features=None):
        buf = hb.Buffer()
        buf.add_codepoints(cps)
        buf.direction = direction
        buf.script = "Hani"
        buf.language = "und"
        hb.shape(font, buf, features or {})
        return [g.codepoint for g in buf.glyph_infos]

    # A real VS may activate even an unassigned pair. A PUA token is not a VS.
    for selector in (0xE0100, 0xE0101, 0xE200):
        print(f"format 14 probe U+F0001 U+{selector:X}", shape([0xF0001, selector]))
    assert len(tests) == len({t[3] for t in tests}) == 4158
    inverse = {(cp, mark): item for cp, mark, item, _ in tests}
    assert len(inverse) == len(tests)
    assert len(set(inverse.values())) == len(tests)
    markers = {m for _, m in inverse}
    for cp, mark, item, target in tests:
        seq = [cp, mark]
        for form in ("NFC", "NFKC"):
            text = normalize(form, "".join(map(chr, seq)))
            assert inverse[tuple(map(ord, text))] == item
        for direction in ("ltr", "ttb"):
            assert shape(seq, direction) == [target], (item, direction)
            raw = [gid[cmap[cp]], gid[cmap[mark]]]
            assert shape(seq, direction, {"rlig": False}) == raw
            assert shape([cp], direction) == raw[:1]
            assert shape([mark], direction) == raw[1:]
            wrong = next(m for m in markers if (cp, m) not in inverse)
            assert shape([cp, wrong], direction) == [raw[0], gid[cmap[wrong]]]
    # Adjacent conflicting uses of one scalar must preserve order and selection.
    a, b = tests[:2]
    assert a[0] == b[0] and a[1] != b[1]
    for d in ("ltr", "ttb"):
        assert shape([*a[:2], *b[:2]], d) == [a[3], b[3]]
    print(f"HarfBuzz {hb.version_string()}: {len(tests):,} assignments, both directions passed.")


if __name__ == "__main__":
    main()

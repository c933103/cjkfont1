"""Demonstrate ambiguous private pairs. No fonts or assignments are published."""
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
    # A second synthetic font treats the same tokens as ordinary characters.
    # Pick the first owner of each base solely to model a conflicting lookup.
    literal = {cp: f"literal{cp:X}" for cp in markers.values()}
    cmap[0xE200] = "plainControl"
    cmap.update({cp: f"marker{cp:X}" for cp in markers.values()})
    rules, tests = [], []
    order = [".notdef", "vsControl", "puaControl", *cmap.values()]
    for cp, ids in rows.items():
        for item in ids:
            mark = markers[item.split("/")[0]]
            result = f"result{len(tests)}"
            literal.setdefault(cp, result)
            tests.append((cp, mark, item, len(order)))
            order.append(result)
            rules.append(f"sub {cmap[cp]} {cmap[mark]} by {result};")

    # Shared glyph order makes IDs comparable across these two fonts only.
    order.extend(literal[m] for m in markers.values())
    return build_font(order, cmap, rules), build_font(order, literal), tests, cmap, literal, order


def build_font(order, cmap, rules=None):
    font = FontBuilder(1000, isTTF=True)
    font.setupGlyphOrder(order)
    # Deliberately unsupported controls. Do not put either pair in a release.
    controls = [(0xF0001, 0xE0100, "vsControl"), (0xF0001, 0xE200, "puaControl")]
    font.setupCharacterMap(cmap, uvs=controls if rules else None)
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
    if rules:
        features = ["languagesystem DFLT dflt;", "languagesystem hani dflt;",
                    "feature rlig {", *rules, "} rlig;"]
        addOpenTypeFeaturesFromString(font.font, "\n".join(features))
    buf = BytesIO()
    font.save(buf)
    return hb.Font(hb.Face(buf.getvalue()))


def main():
    font, other, tests, cmap, literal, order = fixture()
    gid = {name: i for i, name in enumerate(order)}

    def shape(cps, direction="ltr", features=None, face=font, script="Hani"):
        buf = hb.Buffer()
        buf.add_codepoints(cps)
        buf.direction = direction
        if script:
            buf.script = script
        else:
            buf.guess_segment_properties()
        buf.language = "und"
        hb.shape(face, buf, features or {})
        return [g.codepoint for g in buf.glyph_infos]

    # A real VS may activate even an unassigned pair. A PUA token is not a VS.
    for selector in (0xE0100, 0xE0101, 0xE200):
        print(f"format 14 probe U+F0001 U+{selector:X}", shape([0xF0001, selector]))
    assert len(tests) == len({t[3] for t in tests}) == 4158
    inverse = {(cp, mark): item for cp, mark, item, _ in tests}
    assert len(inverse) == len(tests)
    assert len(set(inverse.values())) == len(tests)
    markers = {m for _, m in inverse}
    owners = {}
    for cp, mark, _, target in tests:
        owners.setdefault(cp, {})[mark] = target
    assert all(len(pair) == 2 for pair in owners.values())
    changed = 0
    for cp, mark, item, target in tests:
        seq = [cp, mark]
        (alternate,) = owners[cp].keys() - {mark}
        assert inverse[cp, alternate] != item
        independent = [gid[literal[cp]], gid[literal[mark]]]
        if independent[0] != target:
            assert independent[0] == owners[cp][alternate]
            changed += 1
        for form in ("NFC", "NFKC"):
            text = normalize(form, "".join(map(chr, seq)))
            assert inverse[tuple(map(ord, text))] == item
        for direction in ("ltr", "ttb"):
            assert shape(seq, direction) == [target], (item, direction)
            raw = [gid[cmap[cp]], gid[cmap[mark]]]
            assert shape(seq, direction, {"rlig": False}) == raw
            assert shape([cp], direction) == raw[:1]
            assert shape([mark], direction) == raw[1:]
            unused = next(m for m in markers if (cp, m) not in inverse)
            assert shape([cp, unused], direction) == [raw[0], gid[cmap[unused]]]
            assert shape([cp, unused], direction, face=other) == [independent[0], gid[literal[unused]]]
            # A valid but unintended source silently selects its own result.
            assert shape([cp, alternate], direction) == [owners[cp][alternate]]
            # No user opt-in, script hint or private protocol in the caller.
            assert shape(seq, direction, script=None) == [target]
            assert shape(seq, direction, face=other, script=None) == independent
            assert shape([cp], direction, face=other, script=None) == independent[:1]
    assert changed == len(owners)
    # Adjacent conflicting uses of one scalar must preserve order and selection.
    a, b = tests[:2]
    assert a[0] == b[0] and a[1] != b[1]
    for d in ("ltr", "ttb"):
        assert shape([*a[:2], *b[:2]], d) == [a[3], b[3]]
    assert shape([0xF0001, 0xE0100], face=other, script=None) == [gid[literal[0xF0001]]]
    print(f"HarfBuzz {hb.version_string()}: {len(tests):,} synthetic pairs in both directions.")
    print(f"U+{a[0]:X}: a valid token swap silently changes {a[2]} to {b[2]}.")
    print("Every literal pair collapsed with rlig. Every valid marker swap changed the ID.")
    print(f"After marker loss the second font selected another owner in {changed:,} cases.")


if __name__ == "__main__":
    main()

"""Check the four built faces. Supply the official HKSCS JSON and Unicode 18 Unihan.zip."""

import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

import uharfbuzz as hb
from fontTools.ttLib import TTFont

from build import RECIPES, ROOT, source

LOCALES = ("zh-HK", "zh-Hans", "zh-Hant", "ja", "ko", "und")
DIRECTIONS = ("ltr", "ttb")


def shape(font, names, text, locale, direction):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    buf.language = locale
    buf.direction = direction
    hb.shape(font, buf)
    return [
        (names[g.codepoint], p.x_advance, p.y_advance, p.x_offset, p.y_offset)
        for g, p in zip(buf.glyph_infos, buf.glyph_positions)
    ]


def sequences(font):
    cmap = font.getBestCmap()
    return {
        (cp, sel): glyph or cmap[cp]
        for t in font["cmap"].tables
        if t.format == 14
        for sel, rows in t.uvsDict.items()
        for cp, glyph in rows
    }


def check_face(output, family, region):
    original = source(family)
    otf = output / f"CJKFont1{family}{region}-Regular.otf"
    revised = TTFont(otf)
    source_path = ROOT / family / "OTC" / f"Noto{family}CJK-Regular.ttc"
    old = hb.Font(hb.Face(source_path.read_bytes(), 4))
    new = hb.Font(hb.Face(otf.read_bytes()))
    o, n = original.getGlyphOrder(), revised.getGlyphOrder()
    cm0, cm1 = original.getBestCmap(), revised.getBestCmap()
    assert set(cm0) <= set(cm1) and sequences(original) == sequences(revised)
    for cp, selector in sequences(original):
        text = chr(cp) + chr(selector)
        for lang in LOCALES:
            for direction in DIRECTIONS:
                assert shape(old, o, text, lang, direction) == shape(
                    new, n, text, lang, direction
                ), ("sequence", family, region, hex(cp), hex(selector), lang, direction)
    if region == "HK":
        assert all(cm1[cp] == cid for cp, cid in cm0.items())
        # Compare each original scalar's glyph AND placement in the default HK
        # locale. This covers punctuation with vertical substitutions as well.
        for cp in cm0:
            for direction in DIRECTIONS:
                assert shape(old, o, chr(cp), "zh-HK", direction) == shape(
                    new, n, chr(cp), "zh-HK", direction
                ), (hex(cp), direction)
        for text in (
            "香港骨令直「明月」，。、",
            "𢫏㗩𧃰岃",
            "office AV",
            "a\u0301",
            "あア한글",
            "㈱㋿",
        ):
            for lang in LOCALES:
                for direction in DIRECTIONS:
                    assert shape(old, o, text, lang, direction) == shape(
                        new, n, text, lang, direction
                    )
    else:
        col = 0 if family == "Sans" else 1
        expected = {ord(c): f"cid{row[col]:05}" for c, row in RECIPES["kx"].items()}
        assert cm1 == {**cm0, **expected}
        for cp, cid in expected.items():
            for lang in LOCALES:
                for direction in DIRECTIONS:
                    shaped = shape(new, n, chr(cp), lang, direction)
                    assert [g[0] for g in shaped] == [cid], (chr(cp), lang, direction, shaped, cid)
        changed = sum(cm0[cp] != cid for cp, cid in expected.items())
        print(
            f"{family}-KX: {len(expected)} selected, {changed} changed from the original HK defaults"
        )
    print(
        f"{region} {family}: {len(cm1)} mapped scalars; {len(sequences(revised))} source sequences"
    )
    return revised


def pinned(path, digest):
    assert (
        hashlib.sha256(path.read_bytes()).hexdigest() == digest
    ), f"Unexpected reference data: {path}"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output", type=Path)
    ap.add_argument("--hkscs", type=Path)
    ap.add_argument("--unihan", type=Path)
    args = ap.parse_args()
    groups = {}
    for line in Path(__file__).with_name("hk-inventory.txt").read_text().splitlines():
        if line.startswith("["):
            group = groups.setdefault(line.strip("[]"), set())
        else:
            for span in line.split():
                bounds = [int(v, 16) for v in span.split("..")]
                group.update(range(bounds[0], bounds[-1] + 1))
    inventory, hk = groups["HKSCS"], groups["Unihan-H"]
    if args.hkscs:
        pinned(args.hkscs, "a28a3b74e469726c7df2174346e9a3992760f5842c02ac07b834529bc5b931e5")
        rows = json.loads(args.hkscs.read_text(encoding="utf-8-sig"))
        assert inventory == {int(r["codepoint"], 16) for r in rows}
    if args.unihan:
        pinned(args.unihan, "4c93ea9c1f636451729a840978f1667a53886af37ba854fdcce109721c63d43e")
        with ZipFile(args.unihan) as database:
            assert hk == {
                int(line.split()[0][2:], 16)
                for line in database.read("Unihan_IRGSources.txt").splitlines()
                if b"\tkIRG_HSource\t" in line
            }
    face = check_face(args.output, "Serif", "HK")
    assert (len(inventory), len(hk)) == (5033, 17669)
    assert inventory | hk <= face.getBestCmap().keys()
    print(
        f"HK Serif: all {len(inventory)} HKSCS inventory entries and {len(hk)} H-source ideographs"
    )
    for family in ("Sans", "Serif"):
        check_face(args.output, family, "KX")
    from kai_regions import CONTROLS, REGIONS
    from fontTools.pens.recordingPen import RecordingPen

    src = Path(__file__).with_name("kai-strokes.txt").read_text(encoding="utf-8")
    ordinary = {
        ord(line.split("|")[0]) for line in src.splitlines() if line and not line.startswith("#")
    }
    hk_cmap = source("Serif").getBestCmap()
    # Compare compiled outlines across the six faces. Equal CIDs should have
    # identical brush outlines; different reference forms must stay distinct.
    by_cid = {}
    for index, region in enumerate(REGIONS):
        path = args.output / f"CJKFont1Kai{region}-Study.otf"
        kai = TTFont(path)
        if region == "KX":
            selected = {ord(c): f"cid{RECIPES['kx'][c][1]:05}" for c in CONTROLS}
            expected = set()
        else:
            cmap = source("Serif", index).getBestCmap()
            selected = {ord(c): cmap[ord(c)] for c in CONTROLS}
            expected = {cp for cp in ordinary if hk_cmap[cp] == cmap[cp]}
        assert set(kai.getBestCmap()) == expected | selected.keys()
        assert kai["OS/2"].fsType == 0
        pen_set = kai.getGlyphSet()
        for cp, cid in selected.items():
            pen = RecordingPen()
            pen_set[kai.getBestCmap()[cp]].draw(pen)
            if cid in by_cid:
                assert by_cid[cid] == pen.value
            else:
                assert pen.value not in by_cid.values()
                by_cid[cid] = pen.value
        print(f"{region} Kai study: {len(kai.getBestCmap())} mapped characters")
    assert len(by_cid) == 6


if __name__ == "__main__":
    main()

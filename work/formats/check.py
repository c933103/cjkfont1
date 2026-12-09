"""Verify published part assignments, variation maps, and the selected KX forms."""

from pathlib import Path
import argparse

from fontTools.ttLib import TTFont, TTCollection
import uharfbuzz as hb

from multipart import RECIPES, partition, ROOT


def sequences(font):
    return {
        (cp, sel)
        for table in font["cmap"].tables
        if table.format == 14
        for sel, rows in table.uvsDict.items()
        for cp, _ in rows
    }


def static(path, sources):
    for source in sorted(sources.glob("*.otf")):
        if not source.name.endswith(("-Regular.otf", "-Study.otf")):
            continue
        with TTFont(source) as original:
            family = original["name"].getDebugName(1)
            old = original.getBestCmap()
            target = dict(partition(set(old)))
            expected_uvs = sequences(original)
            old_hb = hb.Font(hb.Face(source.read_bytes()))
            found = set()
            for file in (path / "OTF").rglob("*.otf"):
                with TTFont(file) as part:
                    name = part["name"].getDebugName(1)
                    if name.rsplit(" Part ", 1)[0] != family:
                        continue
                    n = int(name.rsplit(" ", 1)[1])
                    found.add(n)
                    cmap = part.getBestCmap()
                    assert set(cmap) == target[n]
                    assert all(cmap[cp] == old[cp] for cp in cmap)
                    paired = sequences(part)
                    assert paired == {p for p in expected_uvs if p[0] in cmap}
                    new = hb.Font(hb.Face(file.read_bytes()))
                    for cp, selector in paired:
                        a = old_hb.get_variation_glyph(cp, selector)
                        b = new.get_variation_glyph(cp, selector)
                        assert original.getGlyphName(a) == part.getGlyphName(b)
            assert found == set(target), source
            if source.name == "CJKFont1SerifHK-Regular.otf":
                local = set()
                for file in (path / "SubsetOTF/Serif/HK").glob("*.otf"):
                    with TTFont(file) as part:
                        local.update(part.getBestCmap())
                with TTFont(ROOT / "Serif/OTC/NotoSerifCJK-Regular.ttc", fontNumber=4) as upstream:
                    additions = set(old) - set(upstream.getBestCmap())
                assert additions <= local and set(map(ord, "ŋɐɔɛɪɵʃʊˆ")) <= local


def shape(font, ch, language, direction):
    buf = hb.Buffer()
    buf.add_str(ch)
    buf.guess_segment_properties()
    buf.language = language
    buf.direction = direction
    hb.shape(font, buf)
    return [g.codepoint for g in buf.glyph_infos]


def variable(root, design):
    source_family = "Sans" if design == "SansMono" else design
    column = int(source_family == "Serif")
    filename = "Noto" + design + "CJKhk-VF"
    for ext in ("otf", "ttf"):
        src = ROOT / source_family / "Variable" / ext.upper()
        if design == "SansMono":
            src = src / "Mono"
        src = src / (filename + "." + ext)
        directory = root / "Variable" / ext.upper() / design
        with TTFont(src) as orig:
            expected = dict(partition(set(orig.getBestCmap())))
            axes = orig["fvar"].axes
            source_hb = hb.Font(hb.Face(src.read_bytes()))
            seen = set()
            for file in sorted(directory.glob("*." + ext)):
                with TTFont(file) as f:
                    name = f["name"].getDebugName(1)
                    i = int(name.rsplit(" ", 1)[1])
                    seen.add(i)
                    assert set(f.getBestCmap()) == expected[i]
                    assert sequences(f) == {
                        p for p in sequences(orig) if p[0] in expected[i]
                    }
                    assert ("CFF2" if ext == "otf" else "gvar") in f
                    check = hb.Font(hb.Face(file.read_bytes()))
                    for weight in [axes[0].minValue, 400, axes[0].maxValue]:
                        check.set_variations({"wght": weight})
                        source_hb.set_variations({"wght": weight})
                        for ch, row in RECIPES["kx"].items():
                            if ord(ch) not in expected[i]:
                                continue
                            gid = check.get_nominal_glyph(ord(ch))
                            for lang in (
                                "ja",
                                "ko",
                                "zh-Hans",
                                "zh-Hant",
                                "zh-HK",
                                "und",
                            ):
                                assert shape(check, ch, lang, "ltr") == [gid]
                            expected_id = row[column]
                            assert check.get_glyph_extents(
                                gid
                            ) == source_hb.get_glyph_extents(expected_id)
                            assert check.get_glyph_v_origin(
                                gid
                            ) == source_hb.get_glyph_v_origin(expected_id)
                    if design == "SansMono" and ord("A") in expected[i]:
                        assert (
                            check.get_glyph_h_advance(check.get_nominal_glyph(ord("A")))
                            * 2
                            == check.face.upem
                        )
            assert seen == set(expected)
    for f in (root / "KX-Reviewed-Static" / "SubsetOTF" / design).glob("*.otf"):
        with TTFont(f) as font:
            assert "CFF " in font and "fvar" not in font
            assert set(map(ord, RECIPES["kx"])) <= set(font.getBestCmap())


def collections(folder):
    for p in folder.rglob("*.ttc"):
        with TTCollection(p, lazy=True) as c:
            seen = set()
            for f in c.fonts:
                name = f["name"].getDebugName(6)
                assert name not in seen and len(f.getGlyphOrder()) <= 65535, (p, name)
                seen.add(name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind")
    parser.add_argument("directory", type=Path)
    parser.add_argument("sources", type=Path, nargs="?")
    args = parser.parse_args()
    if args.kind == "static":
        static(args.directory, args.sources)
    elif args.kind != "bitmap":
        variable(args.directory, args.kind)
    collections(args.directory)

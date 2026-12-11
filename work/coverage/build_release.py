"""Build the coverage edition from the previous published faces and the cloned TTC."""

import argparse
import csv
import hashlib
from itertools import groupby
from pathlib import Path
import shutil
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTCollection, TTFont
import uharfbuzz as hb

from serif import drawings
from kai_expand import additions, insert_regional_additions
from pixel import grids, make_fonts

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [
    str(HERE.parent / "regular"),
    str(HERE.parent / "regular/release"),
    str(HERE.parent / "formats"),
]
from legacy_kai import check_transfer
from build import extend_hk, standalone, FONT_DATE, select_kx, RECIPES
from build_off5 import convert
import multipart
import check
import kx_subsets

VERSION = (HERE / "version.txt").read_text().strip()
SOURCE = ROOT / "Serif/OTC/NotoSerifCJK-Regular.ttc"
REGIONS = ("JP", "KR", "SC", "TC", "HK")
HK_FILE = "CJKFont1SerifHK-Regular.otf"


def set_revision(font, version=VERSION):
    head = font["head"]
    head.fontRevision = float(version)
    head.modified = FONT_DATE
    table = font["name"]
    for record in list(table.names):
        if record.nameID in (3, 5):
            ps = table.getDebugName(6)
            value = version + ";" + ps if record.nameID == 3 else "Version " + version
            table.setName(value, record.nameID, record.platformID, record.platEncID, record.langID)


def stamp(path, version=VERSION):
    tmp = path.with_suffix(".tmp")
    if path.suffix == ".ttc":
        with TTCollection(path, lazy=True, recalcTimestamp=False) as collection:
            for font in collection.fonts:
                set_revision(font, version)
            collection.save(tmp)
    else:
        with TTFont(path, lazy=True, recalcTimestamp=False, recalcBBoxes=False) as font:
            set_revision(font, version)
            font.save(tmp, reorderTables=False)
    tmp.replace(path)


def glyphs(font):
    source = font.getGlyphSet()
    result = {}
    for cp, name in font.getBestCmap().items():
        recording = RecordingPen()
        source[name].draw(recording)
        result[cp] = recording
    return result


def build_faces(previous, out):
    out.mkdir(parents=True, exist_ok=True)
    with TTFont(SOURCE, fontNumber=4) as hk:
        recipes = HERE / "hk-serif.tsv"
        if hashlib.sha256(recipes.read_bytes()).hexdigest() != "1b15b26677eb9bfe8c26a33f06b9b092de43c3b6d3ff3a4470457787d5c40d03":
            raise ValueError("The translated-component inventory reproduces v0.102. Build new regional assignments with work/local-forms.")
        extra = {cp: g for cp, g, _ in drawings(hk, recipes)}
        assert len(extra) == len(recipes.read_text().splitlines()) - 1
        with TTFont(previous / HK_FILE, recalcTimestamp=False) as compat:
            assert not extra.keys() & compat.getBestCmap().keys()
            extend_hk(compat, extra, {})
            set_revision(compat)
            compat.save(out / HK_FILE)
        kai = additions(hk)
        old_kai = additions(hk, repair_confirmed=False)
        for index, region in enumerate(REGIONS):
            filename = f"CJKFont1Kai{region}-Study.otf"
            with TTFont(SOURCE, fontNumber=index, lazy=True) as source, TTFont(
                previous / filename
            ) as prior:
                local = source.getBestCmap()
                current = glyphs(prior)
                insert_regional_additions(current, kai, old_kai, local, hk.getBestCmap(), region=region)
                standalone(out / filename, prior["name"].getDebugName(1), current, prior)
                stamp(out / filename)
    kx_file = "CJKFont1KaiKX-Study.otf"
    with TTFont(previous / kx_file) as prior, TTFont(
        previous / "CJKFont1KaiHK-Study.otf"
    ) as old_hk, TTFont(SOURCE, fontNumber=4, lazy=True) as source:
        kai = glyphs(prior)
        hk_kai = glyphs(old_hk)
        for row in csv.DictReader((HERE / "kx-witnesses.tsv").open(), delimiter="\t"):
            cp = ord(row["character"])
            assert source.getBestCmap()[cp] == row["serif_cid"] and cp not in kai
            check_transfer("kx-legacy", "KX", cp, hk_kai[cp])
            kai[cp] = hk_kai[cp]
        standalone(out / kx_file, prior["name"].getDebugName(1), kai, prior)
        stamp(out / kx_file)
    for filename in ("CJKFont1SansKX-Regular.otf", "CJKFont1SerifKX-Regular.otf"):
        with TTFont(previous / filename, recalcTimestamp=False) as font:
            column = int('Serif' in filename)
            select_kx(font, {ord(c): f'cid{v[column]:05}' for c,v in RECIPES['kx'].items()})
            set_revision(font)
            font.save(out / filename)


def han_target():
    target = set()
    for row in (HERE / "han-18-ranges.txt").read_text().splitlines():
        if row and not row.startswith("#"):
            a, b = row.split("..")
            target.update(range(int(a, 16), int(b, 16) + 1))
    assert len(target) == 102999
    return target


def ranges(chars):
    for _, values in groupby(enumerate(sorted(chars)), key=lambda v: v[1] - v[0]):
        group = [item[1] for item in values]
        yield f"{group[0]:04X}..{group[-1]:04X}"


def verify(previous, faces, modern, pixel, out):
    han = han_target()
    rows, missing = [], []
    before_union, after_union, sequence_union = set(), set(), set()
    for path in sorted(faces.glob("*.otf")):
        with TTFont(path) as font, TTFont(previous / path.name) as prior:
            a, b = prior.getBestCmap(), font.getBestCmap()
            before_union.update(a)
            after_union.update(b)
            sequence_union.update(check.sequences(font))
            assert a.items() <= b.items() and check.sequences(prior) == check.sequences(font)
            legacy, current = hb.Font(hb.Face((previous / path.name).read_bytes())), hb.Font(
                hb.Face(path.read_bytes())
            )
            wide = hb.Font(hb.Face((modern / (path.stem + "-OFF5.ttf")).read_bytes()))
            assert set(wide.face.unicodes) == set(b)
            for cp in set(b) - set(a):
                gid, gid24 = current.get_nominal_glyph(cp), wide.get_nominal_glyph(cp)
                assert (
                    gid
                    and gid24
                    and current.get_glyph_extents(gid).width > 0
                    and wide.get_glyph_extents(gid24).width > 0
                )
                assert current.get_glyph_h_advance(gid) == wide.get_glyph_h_advance(gid24) == 1000
            for cp in a:
                g1, g2 = legacy.get_nominal_glyph(cp), current.get_nominal_glyph(cp)
                assert legacy.get_glyph_extents(g1) == current.get_glyph_extents(g2), (path, cp)
            for cp, sel in check.sequences(prior):
                assert prior.getGlyphName(legacy.get_variation_glyph(cp, sel)) == font.getGlyphName(
                    current.get_variation_glyph(cp, sel)
                )
            if "KX-Regular" in path.name:
                style = "sans" if "Sans" in path.name else "serif"
                for row in csv.DictReader((HERE / "kx-witnesses.tsv").open(), delimiter="\t"):
                    char = row["character"]
                    assert b[ord(char)] == row[style + "_cid"]
                    for lang in ("zh-HK", "zh-Hans", "zh-Hant", "ja", "ko", "und"):
                        for direction in ("ltr", "ttb"):
                            assert check.shape(current, char, lang, direction) == [
                                font.getGlyphID(b[ord(char)])
                            ]
            name = font["name"].getDebugName(1)
            covered = set(b) & han
            rows.append(
                (
                    name,
                    len(set(a) & han),
                    len(covered),
                    len(covered - set(a)),
                    len(han) - len(covered),
                    f"{len(covered)/len(han):.6%}",
                    len(b),
                    len(check.sequences(font)),
                )
            )
            missing.extend((name, r) for r in ranges(han - covered))
    for f in sorted((pixel / "OFF5").glob("*.ttf")):
        face = hb.Face(f.read_bytes())
        after_union.update(face.unicodes)
        count = len(set(face.unicodes) & han)
        assert count == len(face.unicodes)
        name = f.stem.removesuffix("-OFF5")
        rows.append(
            (name, 3, count, count - 3, len(han) - count, f"{count/len(han):.6%}", count, 0)
        )
        missing.extend((name, r) for r in ranges(han - set(face.unicodes)))
    for p in (HERE.parent / "formats/grids").glob("*.txt"):
        before_union.update(ord(block[0]) for block in p.read_text().strip().split("\n\n"))
    shared = after_union & han
    label = "Union of all listed faces"
    rows.append(
        (
            label,
            len(before_union & han),
            len(shared),
            len(shared - before_union),
            len(han - shared),
            f"{len(shared)/len(han):.6%}",
            len(after_union),
            len(sequence_union),
        )
    )
    missing.extend((label, r) for r in ranges(han - shared))
    for name, data, fields in [
        (
            "COVERAGE.csv",
            rows,
            "face v0.101_Han v0.102_Han new_Han missing_Han coverage all_nominal variation_sequences",
        ),
        ("MISSING-HAN.csv", missing, "face missing_range_inclusive_hex"),
    ]:
        with (out / name).open("w") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(fields.split())
            writer.writerows(data)
    print((out / "COVERAGE.csv").read_text(), flush=True)


def archive(dest, files):
    with ZipFile(dest, "w") as output:
        for name, path in sorted(files.items()):
            info = ZipInfo(name)
            info.external_attr = 0o100644 << 16
            output.writestr(info, path.read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=6)
    with ZipFile(dest) as check_zip:
        assert check_zip.testzip() is None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("previous", "build", "out"):
        parser.add_argument(arg, type=Path)
    a = parser.parse_args()
    faces, modern, static, pixel = (a.build / d for d in ("compat", "OFF5", "multipart", "pixel"))
    a.out.mkdir(exist_ok=True, parents=True)
    build_faces(a.previous, faces)
    modern.mkdir(exist_ok=True)
    for path in sorted(faces.glob("*.otf")):
        dest = modern / (path.stem + "-OFF5.ttf")
        convert(path, dest, SOURCE if path.name == HK_FILE else None)
        stamp(dest)
    multipart.static(faces, static)
    kx_subsets.regional_static(faces, static)
    check.static(static, faces)
    grids(a.build / "grids", SOURCE, HERE / "pixel-hk.tsv")
    make_fonts(pixel, a.build / "grids")
    for folder in (static, pixel):
        for p in sorted(folder.rglob("*")):
            if p.suffix in (".ttc", ".otf", ".ttf"):
                stamp(p)
        check.collections(folder)
    kx_subset_dir = a.build / "kx-subsets"
    kx_subsets.build(a.previous, kx_subset_dir, stamp)
    check.collections(kx_subset_dir)
    verify(a.previous, faces, modern, pixel, a.out)
    from coverage_proof import specimen

    specimen(faces, a.build / "grids", a.out / "Glyph-proofs.pdf")
    for label, folder in [
        ("OFF5", modern),
        ("Compatibility-OTF", faces),
        ("KX-Regional-Subsets", kx_subset_dir),
        ("Pixel-8-10-12", pixel),
    ] + [(f"Static-{d}", static / d) for d in ("OTF", "SubsetOTF", "OTC", "SuperOTC")]:
        files = {f.relative_to(folder).as_posix(): f for f in folder.rglob("*") if f.is_file()}
        if "Pixel" in label:
            files.update({"grids/" + f.name: f for f in (a.build / "grids").glob("*.txt")})
        files.update(
            {
                "OFL.txt": ROOT / "Serif/LICENSE",
                "README.md": HERE / "README.md",
                "COVERAGE.csv": a.out / "COVERAGE.csv",
            }
        )
        archive(a.out / f"CJKFont1-{VERSION}-{label}.zip", files)
    with (a.out / "SHA256SUMS").open("w") as sums:
        for p in sorted(a.out.iterdir()):
            if p.name != "SHA256SUMS":
                with p.open("rb") as f:
                    sums.write(hashlib.file_digest(f, "sha256").hexdigest() + "  " + p.name + "\n")


if __name__ == "__main__":
    main()

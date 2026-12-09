"""Refresh the regional subsets from the full, checksummed KX multipart faces."""

import csv
import io
from pathlib import Path
from zipfile import ZipFile

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
import uharfbuzz as hb

from multipart import COMMON, RECIPES, collect, partition, selection, write
from variable import WEIGHTS, verify_weights
from check import shape

HERE = Path(__file__).resolve().parent


def reviewed():
    witness = {
        ord(row["character"])
        for row in csv.DictReader((HERE / "kx-witnesses.tsv").open(), delimiter="\t")
    }
    return set(map(ord, RECIPES["kx"])) | witness


def regional_static(source, folder):
    for design in ("Serif", "Sans"):
        p = source / f"CJKFont1{design}KX-Regular.otf"
        with TTFont(p, recalcTimestamp=False) as font:
            chars = (COMMON | reviewed()) & set(font.getBestCmap())
            family = font["name"].getDebugName(1) + " Subset"
            ((part, group),) = partition(chars)
            selection(font, group)
            dest = write(font, folder / "SubsetOTF" / design / "KX", family, part, "otf")
        with TTFont(dest) as font:
            assert set(font.getBestCmap()) == chars


def build(previous, folder, stamp):
    for design in ("Sans", "Serif", "SansMono"):
        title = "Sans Mono" if design == "SansMono" else design
        family = "CJKFont1 " + title + "-KX"
        weights = []
        for fmt, flavor, ext in [("CFF2", "OTF", "otf"), ("TrueType", "TTF", "ttf")]:
            source = previous / f"CJKFont1-0.101-r1-{design}-KX-Variable-{fmt}.zip"
            with ZipFile(source) as archive:
                segment = f"Variable/{flavor}/{design}/"
                (member,) = [
                    n for n in archive.namelist() if n.startswith(segment) and "Part1-" in n
                ]
                full = archive.read(member)
            with TTFont(io.BytesIO(full), recalcTimestamp=False) as f:
                expected = (reviewed() | COMMON) & set(f.getBestCmap())
                assert reviewed() <= expected
                style = f["name"].getDebugName(17) or f["name"].getDebugName(2)
                instances = sorted({int(i.coordinates["wght"]) for i in f["fvar"].instances})
                selection(f, expected)
                path = write(
                    f,
                    folder / "Variable" / flavor / "Subset" / design,
                    family + " Subset",
                    1,
                    ext,
                    style,
                )
            stamp(path)
            verify_weights(path, ord("骨"))
            shaper = hb.Font(hb.Face(path.read_bytes()))
            assert set(shaper.face.unicodes) == expected
            for cp in reviewed():
                for language in ("und", "ja", "ko", "zh-Hans", "zh-Hant", "zh-HK"):
                    for direction in ("ltr", "ttb"):
                        assert shape(shaper, chr(cp), language, direction) == [
                            shaper.get_nominal_glyph(cp)
                        ], (design, cp)
            if flavor == "TTF":
                if design != "SansMono":
                    dest = (
                        folder
                        / "google-fonts"
                        / design
                        / (path.stem.rsplit("-", 1)[0] + "[wght].ttf")
                    )
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(path.read_bytes())
                continue
            for weight in instances:
                with TTFont(path, recalcTimestamp=False) as f:
                    shaper.set_variations({"wght": weight})
                    origins = [
                        shaper.get_glyph_v_origin(gid)[1] for gid in range(len(f.getGlyphOrder()))
                    ]
                    f = instantiateVariableFont(
                        f, {"wght": weight}, inplace=True, downgradeCFF2=True
                    )
                    if "VORG" in f:
                        vorg = f["VORG"]
                        vorg.VOriginRecords = {
                            g: y
                            for g, y in zip(f.getGlyphOrder(), origins, strict=True)
                            if y != vorg.defaultVertOriginY
                        }
                    p = write(
                        f,
                        folder / "KX-Reviewed-Static/SubsetOTF" / design,
                        family + " Reviewed",
                        1,
                        "otf",
                        WEIGHTS[weight],
                    )
                    stamp(p)
                with TTFont(p) as static:
                    assert set(static.getBestCmap()) == expected and "fvar" not in static
                weights.append(p)
                collect(
                    [p], folder / "KX-Reviewed-Static/OTC" / design / (WEIGHTS[weight] + ".ttc")
                )
        collect(weights, folder / "KX-Reviewed-Static/SuperOTC" / (design + "-AllWeights.ttc"))

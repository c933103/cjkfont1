"""Export named KX parts from the fork's original CFF2 and glyf variable masters."""

import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont, TTCollection
from fontTools.varLib.instancer import instantiateVariableFont

from multipart import ROOT, RECIPES, collect, names, partition, selection, write

REVIEWED = set(map(ord, RECIPES["kx"]))
COMMON = set(range(0x20, 0x7F)) | {0x3000, 0x3001, 0x3002}
WEIGHTS = {
    100: "Thin",
    200: "ExtraLight",
    300: "Light",
    350: "DemiLight",
    400: "Regular",
    500: "Medium",
    600: "SemiBold",
    700: "Bold",
    900: "Black",
}


def map_kx(font, design):
    order = font.getGlyphOrder()
    column = 1 if design == "Serif" else 0
    mapped = {ord(ch): order[row[column]] for ch, row in RECIPES["kx"].items()}
    old = font.getBestCmap().copy()
    for sub in font["cmap"].tables:
        if sub.format == 14:
            for sel, rows in sub.uvsDict.items():
                sub.uvsDict[sel] = [
                    (cp, old[cp] if glyph is None and cp in mapped else glyph)
                    for cp, glyph in rows
                ]
        elif sub.isUnicode() and sub.format in (4, 12):
            sub.cmap.update(mapped)
    table = font["GSUB"].table
    index = {
        i
        for f in table.FeatureList.FeatureRecord
        if f.FeatureTag == "locl"
        for i in f.Feature.LookupListIndex
    }
    for i in index:
        for sub in table.LookupList.Lookup[i].SubTable:
            mapping = getattr(getattr(sub, "ExtSubTable", sub), "mapping", {})
            for name in mapped.values():
                mapping.pop(name, None)


def axis(path):
    with TTFont(path) as f:
        (a,) = f["fvar"].axes
        assert a.axisTag == "wght"
        return a.minValue, a.defaultValue, a.maxValue


def verify_weights(path, sample):
    font = hb.Font(hb.Face(path.read_bytes()))
    glyph = font.get_nominal_glyph(sample)
    assert glyph, (path, sample)
    lo, _, hi = axis(path)
    bounds = []
    for w in [lo, hi]:
        font.set_variations({"wght": w})
        bounds.append(font.get_glyph_extents(glyph))
    assert bounds[0] != bounds[1], (path, sample, bounds)


def web_collection(files, dest):
    collect(files, dest)
    # Upstream Android WOFF2 is a collection. Use Google's collection encoder.
    with tempfile.TemporaryDirectory() as folder:
        raw = Path(folder) / "font.ttc"
        shutil.copyfile(dest, raw)
        subprocess.run(["woff2_compress", str(raw)], check=True)
        woff = raw.with_suffix(".woff2")
        assert woff.read_bytes()[:8] == b"wOF2ttcf"
        shutil.copyfile(woff, dest.with_suffix(".woff2"))
        decoded = Path(folder) / "decoded.ttc"
        subprocess.run(
            ["cjkfont1-decode", str(woff), str(raw), str(decoded)], check=True
        )
        with TTCollection(decoded) as new:
            assert len(new.fonts) == len(files)
            for f, source in zip(new.fonts, files):
                with TTFont(source) as original:
                    assert set(f.getBestCmap()) == set(original.getBestCmap())
                    assert f["name"].getDebugName(6) == original["name"].getDebugName(6)
                    assert f["fvar"].axes[0].minValue == 400
                    assert f["fvar"].axes[0].maxValue == 900


def build(design, out):
    mono = design == "SansMono"
    base = "Sans" if mono else design
    title = "Sans Mono" if mono else design
    family = "CJKFont1 " + title + " KX"
    for flavor, ext in (("OTF", "otf"), ("TTF", "ttf")):
        source = ROOT / base / "Variable" / flavor
        if mono:
            source = source / "Mono"
        source = source / f"Noto{design}CJKhk-VF.{ext}"
        with TTFont(source) as f:
            all_cps = set(f.getBestCmap())
            static_weights = sorted(
                {int(i.coordinates["wght"]) for i in f["fvar"].instances}
            )
        regional = (REVIEWED | COMMON) & all_cps
        assert REVIEWED <= regional
        # Reuse the full-repertoire exports as the source for smaller packages.
        # The fontTools subsetter closes over layout, variation and composite dependencies.
        full_files = []
        android_files = []
        all_weights = []
        for part, group in partition(all_cps):
            with TTFont(source, recalcTimestamp=False) as f:
                map_kx(f, base)
                selection(f, group)
                style = f["name"].getDebugName(17) or f["name"].getDebugName(2)
                path = write(
                    f, out / "Variable" / flavor / design, family, part, ext, style
                )
            full_files.append(path)
            with TTFont(path) as f:
                cp = ord("骨") if part == 1 else min(group)
                if part == 2:
                    cp = next((g for g in (0x20BB7, 0x20000) if g in group), cp)
            verify_weights(path, cp)
            print(path.name, len(group), flush=True)
            if flavor == "TTF" and not mono:
                with TTFont(path, recalcTimestamp=False) as f:
                    # Both shipped proportional masters go through weight 900.
                    f = instantiateVariableFont(
                        f, {"wght": (400, 400, 900)}, inplace=True
                    )
                    android_files.append(
                        write(
                            f,
                            out / "android" / design / "parts",
                            family + " Android",
                            part,
                            ext,
                        )
                    )
            sub_group = regional & group
            if not sub_group:
                continue
            with TTFont(path, recalcTimestamp=False) as f:
                selection(f, sub_group)
                small = write(
                    f,
                    out / "Variable" / flavor / "Subset" / design,
                    family + " Subset",
                    part,
                    ext,
                    style,
                )
            verify_weights(small, ord("骨"))
            if flavor == "TTF" and not mono:
                with TTFont(small, recalcTimestamp=False) as f:
                    # Google Fonts distributes a region-specific weight-variable TTF.
                    gf = write(
                        f,
                        out / "google-fonts" / design,
                        family + " GF Subset",
                        part,
                        ext,
                        style,
                    )
                    gf.rename(gf.with_name(gf.stem.rsplit("-", 1)[0] + "[wght].ttf"))
            if flavor == "OTF":
                for weight in static_weights:
                    with TTFont(small, recalcTimestamp=False) as f:
                        master = hb.Font(hb.Face(small.read_bytes()))
                        master.set_variations({"wght": weight})
                        origins = {
                            name: master.get_glyph_v_origin(gid)[1]
                            for gid, name in enumerate(f.getGlyphOrder())
                        }
                        f = instantiateVariableFont(
                            f, {"wght": weight}, inplace=True, downgradeCFF2=True
                        )
                        if "VORG" in f:
                            vorg = f["VORG"]
                            vorg.VOriginRecords = {
                                name: y
                                for name, y in origins.items()
                                if y != vorg.defaultVertOriginY
                            }
                        name = WEIGHTS[weight]
                        static = write(
                            f,
                            out / "KX-Reviewed-Static" / "SubsetOTF" / design,
                            family + " Reviewed",
                            part,
                            "otf",
                            name,
                        )
                        all_weights.append(static)
        collect(
            full_files, out / "Variable" / "OTC" / design / f"{design}KX-VF.{ext}.ttc"
        )
        if all_weights:
            for weight in static_weights:
                label = WEIGHTS[weight]
                collect(
                    [p for p in all_weights if p.stem.endswith("-" + label)],
                    out / "KX-Reviewed-Static" / "OTC" / design / (label + ".ttc"),
                )
            collect(
                all_weights,
                out / "KX-Reviewed-Static" / "SuperOTC" / (design + "-AllWeights.ttc"),
            )
        if android_files:
            web_collection(
                android_files,
                out / "android" / design / (design + "KX-wght-400-900.ttf.ttc"),
            )

    if mono:
        full_mono(out)


def full_mono(out):
    weights = []
    for style in ("Regular", "Bold"):
        source = ROOT / "Sans" / "Mono" / f"NotoSansMonoCJKhk-{style}.otf"
        with TTFont(source) as f:
            cps = set(f.getBestCmap())
        group_files = []
        for part, group in partition(cps):
            with TTFont(source, recalcTimestamp=False) as f:
                map_kx(f, "Sans")
                selection(f, group)
                group_files.append(
                    write(
                        f,
                        out / "Mono" / style,
                        "CJKFont1 Sans Mono-KX",
                        part,
                        "otf",
                        style,
                    )
                )
        collect(group_files, out / "Mono" / "OTC" / (style + ".ttc"))
        weights.extend(group_files)
    collect(weights, out / "Mono" / "SuperOTC" / "SansMonoKX-AllWeights.ttc")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("design", choices=("Sans", "Serif", "SansMono"))
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    build(args.design, args.out)

"""Build named compatibility parts. Each Unicode base owns its variation selectors."""

from collections import defaultdict
from pathlib import Path
import json
import sys

from fontTools import subset
from fontTools.ttLib import TTCollection, TTFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RECIPES = json.loads((HERE.parent / "regular/regional.json").read_text())
COMMON = set(range(0x20, 0x7F)) | {0x3000, 0x3001, 0x3002}
REGIONS = ("JP", "KR", "SC", "TC", "HK", "KX")
# Keep previously assigned characters in the same named part in every edition.
CORE = set()
for entry in (HERE / "core-ranges.txt").read_text().split():
    first, last = (int(value, 16) for value in entry.split("-"))
    CORE.update(range(first, last + 1))


def selection(font, codepoints):
    options = subset.Options()
    options.layout_features = ["*"]
    options.name_IDs = ["*"]
    options.name_languages = ["*"]
    options.notdef_outline = True
    options.glyph_names = True
    selectors = set()
    for table in font["cmap"].tables:
        if table.format == 14:
            selectors.update(table.uvsDict)
    sub = subset.Subsetter(options=options)
    sub.populate(unicodes=codepoints | selectors)
    sub.subset(font)
    assert set(font.getBestCmap()) == codepoints
    assert len(font.getGlyphOrder()) <= 65535


def names(font, family, style="Regular"):
    tab = font["name"]
    ps = family.replace(" ", "") + "-" + style
    values = {
        1: family,
        2: style,
        3: "0.101;" + ps,
        4: family + " " + style,
        6: ps,
        16: family,
        17: style,
        18: family + " " + style,
        21: family,
        22: style,
        25: family.replace(" ", ""),
    }
    if "fvar" in font:
        for instance in font["fvar"].instances:
            if instance.postscriptNameID != 0xFFFF:
                values[instance.postscriptNameID] = (
                    family.replace(" ", "")
                    + "-"
                    + tab.getDebugName(instance.subfamilyNameID).replace(" ", "")
                )
    for rec in list(tab.names):
        if rec.nameID in values:
            tab.setName(
                values[rec.nameID],
                rec.nameID,
                rec.platformID,
                rec.platEncID,
                rec.langID,
            )
    for i in (1, 2, 3, 4, 6, 16, 17):
        tab.setName(values[i], i, 3, 1, 0x409)
    if "fvar" in font:
        tab.setName(values[25], 25, 3, 1, 0x409)
    if "CFF " in font:
        cff = font["CFF "].cff
        cff.fontNames[0] = ps
        top = cff.topDictIndex[0]
        top.FullName, top.FamilyName = family + " " + style, family
        for i, fd in enumerate(getattr(top, "FDArray", [])):
            fd.FontName = ps + f"-FD{i}"


def write(font, folder, family, part, extension, style="Regular"):
    family = f"{family} Part {part}"
    names(font, family, style)
    folder.mkdir(exist_ok=True, parents=True)
    path = folder / (family.replace(" ", "") + "-" + style + "." + extension)
    font.save(path)
    return path


def collect(paths, dest):
    if not paths:
        return
    dest.parent.mkdir(exist_ok=True, parents=True)
    collection = TTCollection()
    collection.fonts = [TTFont(p, lazy=True, recalcTimestamp=False) for p in paths]
    try:
        collection.save(dest)
    finally:
        collection.close()


def partition(cps):
    groups = defaultdict(set)
    for cp in cps:
        if cp in CORE:
            part = 1 if cp <= 0xFFFF else 2
        else:
            # Reserve a stable part for each 8,192-code-point growth range.
            part = 3 + cp // 8192
        groups[part].add(cp)
    return sorted(groups.items())


def static(source_dir, out):
    rows = defaultdict(list)
    for p in sorted(source_dir.glob("*.otf")):
        if not p.name.endswith(("-Regular.otf", "-Study.otf")):
            continue
        with TTFont(p) as f:
            original = f.getBestCmap()
            family = f["name"].getDebugName(1)
        region = next(r for r in REGIONS if r in p.stem)
        design = next(d for d in ("Serif", "Sans", "Kai") if d in p.stem)
        if design == "Kai":
            local = set(original)
        elif region == "KX":
            local = COMMON | set(map(ord, RECIPES["kx"]))
        else:
            with TTFont(ROOT / "Serif/SubsetOTF/HK/NotoSerifHK-Regular.otf") as hk:
                local = set(hk.getBestCmap())
            with TTFont(ROOT / "Serif/OTC/NotoSerifCJK-Regular.ttc", fontNumber=4) as upstream:
                local.update(set(original) - set(upstream.getBestCmap()))
        for label, cps in (
            ("OTF", set(original)),
            ("SubsetOTF", local & set(original)),
        ):
            for part, group in partition(cps):
                with TTFont(p, recalcTimestamp=False) as f:
                    selection(f, group)
                    subfamily = family if label == "OTF" else family + " Subset"
                    file = write(
                        f, out / label / design / region, subfamily, part, "otf"
                    )
                    if label == "OTF":
                        rows[design].append(file)
        print(p.name, len(original), "Unicode mappings", flush=True)
    for design, files in rows.items():
        collect(files, out / "OTC" / (design + "-Regular.ttc"))
        # Each design currently has one completed static weight in these faces.
        # The all-weight group is populated from every supplied weight below for VFs.
        collect(files, out / "SuperOTC" / (design + "-AllAvailableWeights.ttc"))


if __name__ == "__main__":
    if sys.argv[1] == "static":
        static(Path(sys.argv[3]), Path(sys.argv[2]))

"""Export the Regular faces and a full-capacity HK Serif check in Open Font Format 5."""
import argparse
import json
import struct
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.reverseContourPen import ReverseContourPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.sfnt import SFNTWriter
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable


class Outlines:
    def __init__(self):
        self.data = bytearray()
        self.offsets = [0]
        self.horizontal = bytearray()
        self.vertical = bytearray()
        self.max_points = self.max_contours = 0
        self.bounds = [0, 0, 0, 0]
        self.h_limits = [0, 0, 0, 0]
        self.v_limits = [0, 0, 0, 0]

    @staticmethod
    def update_limits(limits, advance, bearing, size):
        limits[0] = max(limits[0], advance)
        limits[1] = min(limits[1], bearing)
        limits[2] = min(limits[2], advance - bearing - size)
        limits[3] = max(limits[3], bearing + size)

    def append(self, hb_font, gid, advance, height, origin):
        pen = TTGlyphPen(None)
        hb_font.draw_glyph_with_pen(gid, ReverseContourPen(pen))
        glyph = pen.glyph()
        data = glyph.compile(None)
        self.data.extend(data)
        if len(self.data) % 2:
            self.data.append(0)
        self.offsets.append(len(self.data))
        if glyph.numberOfContours:
            x0, y0, x1, y1 = glyph.xMin, glyph.yMin, glyph.xMax, glyph.yMax
            self.max_points = max(self.max_points, len(glyph.coordinates))
            self.max_contours = max(self.max_contours, glyph.numberOfContours)
            self.bounds = [min(self.bounds[0], x0), min(self.bounds[1], y0),
                           max(self.bounds[2], x1), max(self.bounds[3], y1)]
        else:
            x0 = y0 = x1 = y1 = 0
        top_bearing = origin - y1
        self.horizontal.extend(struct.pack(">Hh", advance, x0))
        self.vertical.extend(struct.pack(">Hh", height, top_bearing))
        self.update_limits(self.h_limits, advance, x0, x1 - x0)
        self.update_limits(self.v_limits, height, top_bearing, y1 - y0)


def metric_header(old, count, limits):
    return old[:10] + struct.pack(">Hhhh", *limits) + old[18:34] + struct.pack(">I", count)


def export(out, base, compat, outlines, original_count, extras, gap, *, name_table=None, gsub_table=None):
    count = len(outlines.offsets) - 1 + gap
    if not 0 < count <= 0xFFFFFF:
        raise ValueError(f"Glyph count outside the 24-bit range: {count}")
    tables = {tag: base.reader[tag] for tag in ("BASE", "GDEF", "GPOS", "GSUB", "post") if tag in base}
    tables["OS/2"] = compat.reader["OS/2"]
    if gsub_table is not None:
        tables["GSUB"] = gsub_table
    # Existing layout uses the original GIDs. Keep these stable; append new
    # glyphs after them. Only the capacity test inserts empty, unencoded slots.
    names = base.getGlyphOrder().copy()
    names.extend(f"reserved{i}" for i in range(gap))
    extra_names = {cp: f"added{cp:06X}" for cp in extras}
    names.extend(extra_names.values())
    compiler = TTFont(recalcTimestamp=False)
    compiler.setGlyphOrder(names)
    cmap = base["cmap"]
    if not any(t.format == 12 for t in cmap.tables):
        for pid, eid in ((0, 4), (3, 10)):
            table = CmapSubtable.newSubtable(12)
            table.platformID, table.platEncID, table.language = pid, eid, 0
            table.cmap = base.getBestCmap().copy()
            cmap.tables.append(table)
    for table in cmap.tables:
        if table.isUnicode() and table.format == 12:
            table.cmap.update(extra_names)
    tables["cmap"] = cmap.compile(compiler)
    head = compat["head"]
    # Preserve the timestamps of the first published OFF5 files. Future
    # versions inherit the deterministic timestamp of the compatibility face.
    metadata = Path(__file__).resolve().parent
    version = (metadata / "version.txt").read_text().strip()
    times = metadata / f"off5-head-times-{version}.json"
    if times.exists():
        head.modified = json.loads(times.read_text()).get(out.name, head.modified)
    head.indexToLocFormat = 1
    head.xMin, head.yMin, head.xMax, head.yMax = outlines.bounds
    tables["head"] = head.compile(compiler)
    name = compat["name"]
    family = name.getDebugName(1).removesuffix(" OFF5") + " OFF5"
    ps_name = family.replace(" ", "") + "-Regular"
    values = {1: family, 3: "0.101;" + ps_name, 4: family + " Regular", 6: ps_name, 16: family}
    for rec in list(name.names):
        if rec.nameID in values:
            name.setName(values[rec.nameID], rec.nameID, rec.platformID, rec.platEncID, rec.langID)
    tables["name"] = name.compile(compiler) if name_table is None else name_table
    # OFF 5 uses the uppercase tags. MAXP's glyph count is uint24; the
    # extended metric headers store their counts as uint32.
    tables["MAXP"] = (struct.pack(">I", 0x10000) + count.to_bytes(3, "big") +
                      struct.pack(">13H", outlines.max_points, outlines.max_contours,
                                  0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0))
    tables["GLYF"] = outlines.data
    offsets = outlines.offsets[:original_count] + [outlines.offsets[original_count]] * gap + outlines.offsets[original_count:]
    tables["LOCA"] = struct.pack(f">{len(offsets)}I", *offsets)
    for tag, header, limits, metrics in (
        ("HMTX", "HHEA", outlines.h_limits, outlines.horizontal),
        ("VMTX", "VHEA", outlines.v_limits, outlines.vertical),
    ):
        cut = original_count * 4
        tables[tag] = metrics[:cut] + bytes(4 * gap) + metrics[cut:]
        tables[header] = metric_header(base.reader[header.lower()], count, limits)
    with out.open("wb") as stream:
        writer = SFNTWriter(stream, len(tables))
        for tag in sorted(tables):
            writer[tag] = bytes(tables[tag])
        writer.close()
    print(f"{out.name}: {count:,} GIDs, {len(compat.getBestCmap()):,} mapped characters")


def convert(compat_path, out_path, ttc=None, probe=None):
    path = ttc if ttc else compat_path
    index = 4 if ttc else 0
    with TTFont(path, fontNumber=index, recalcTimestamp=False) as base, TTFont(compat_path, recalcTimestamp=False) as compat:
        if ttc and (base["name"].getDebugName(6) != "NotoSerifCJKhk-Regular" or compat["name"].getDebugName(6) != "CJKFont1SerifHK-Regular"):
            raise ValueError("Expected the fork's HK Serif source and HK Serif compatibility build")
        original = base.getGlyphOrder()
        bmap, cmap = base.getBestCmap(), compat.getBestCmap()
        if any(cmap.get(cp) != name for cp, name in bmap.items()):
            raise ValueError("The compatibility build must retain the inherited mapping")
        extras = sorted(cmap.keys() - bmap.keys())
        outlines = Outlines()
        for tt, ids, source, face_index in ((base, original, path, index),
                                            (compat, [cmap[cp] for cp in extras], compat_path, 0)):
            if not ids:
                continue
            font = hb.Font(hb.Face(source.read_bytes(), face_index))
            widths, heights = tt["hmtx"], tt["vmtx"]
            for name in ids:
                gid = tt.getGlyphID(name)
                origin = font.get_glyph_v_origin(gid)[1]
                outlines.append(font, gid, widths[name][0], heights[name][0], origin)
        export(out_path, base, compat, outlines, len(original), extras, 0)
        if probe:
            export(probe, base, compat, outlines, len(original), extras, 131072 - len(original))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_ttc", type=Path)
    parser.add_argument("compatibility_dir", type=Path)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--capacity-probe", type=Path, help="Test-only output with high GIDs above 131071")
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    faces = sorted(p for p in args.compatibility_dir.glob("*.otf") if p.stem.endswith(("-Study", "-Regular")))
    if len(faces) != 9:
        raise ValueError("Expected nine Regular development faces")
    for path in faces:
        is_hk = path.name == "CJKFont1SerifHK-Regular.otf"
        convert(path, args.output_dir / (path.stem + "-OFF5.ttf"),
                args.source_ttc if is_hk else None, args.capacity_probe if is_hk else None)


if __name__ == "__main__":
    main()

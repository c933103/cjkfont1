"""Draw the confirmed repairs beside their actual source glyphs and regional host characters."""

import argparse
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import freetype as ft
from correct_existing import HERE, chart_glyph, find_glyph
from export import read
from local_drawing import Native, shape, LANG, split, source_structures

PPEM = 120
INK = (30, 38, 46)
BLUE = (13, 83, 153)


def draw_glyph(canvas, center, top, glyph, cut=None):
    face, gid = glyph
    face.set_pixel_sizes(0, PPEM)
    face.load_glyph(gid, ft.FT_LOAD_RENDER | ft.FT_LOAD_NO_HINTING | ft.FT_LOAD_NO_BITMAP)
    bm = face.glyph.bitmap
    alpha = Image.frombytes("L", (bm.width, bm.rows), bytes(bm.buffer), "raw", "L", bm.pitch)
    color = Image.new("RGB", alpha.size, INK if cut is None else (159, 164, 170))
    if cut is not None:
        # All four reviewed examples have left/right layout. Use the native
        # separation coordinate, adjusted for the raster's left side bearing.
        switch = round(cut * PPEM / 1000) - face.glyph.bitmap_left
        ImageDraw.Draw(color).rectangle((switch, 0, bm.width, bm.rows), fill=BLUE)
    canvas.paste(color, (center - bm.width // 2, top + (125 - bm.rows) // 2), alpha)


def proof(inputs, studies, previous, output):
    local, _, _ = source_structures(inputs)
    rows = {
        (r["target"], r["style"], r["region"]): r for r in read(HERE / "EXISTING-DISAGREEMENTS.tsv")
    }
    repairs = [
        r for r in read(HERE / "repairs.tsv") if (r["style"], r["region"]) != ("SansMono", "JP")
    ]
    centers = (248, 450, 652, 854, 1056)
    canvas = Image.new("RGB", (1150, 144 + len(repairs) * 165), "white")
    draw = ImageDraw.Draw(canvas)
    title = ImageFont.truetype("DejaVuSans-Bold.ttf", 30)
    strong = ImageFont.truetype("DejaVuSans-Bold.ttf", 17)
    normal = ImageFont.truetype("DejaVuSans.ttf", 15)
    draw.text((22, 15), "Regional component evidence", font=title, fill=INK)
    draw.text(
        (23, 62),
        "Blue shows the right-hand component in each donor and corroborating example, rendered in the destination face.",
        font=normal,
        fill=INK,
    )
    for x, title_ in zip(
        centers,
        [
            "Previous Regular",
            "Regional correction",
            "Component donor",
            "Local corroboration",
            "Chart reference",
        ],
    ):
        draw.text((x, 111), title_, font=strong, fill=INK, anchor="mm")
    natives = {}
    for i, r in enumerate(repairs):
        style, region, target = r["style"], r["region"], r["target"]
        edition = style + "-" + region
        cp = int(target[2:], 16)
        row = rows[target, style, region]
        folder = studies / edition
        receipt = next(v for v in read(folder / (edition + ".tsv")) if v["target"] == target)
        y = 135 + i * 165
        draw.line((20, y, 1130, y), fill=(214, 219, 224))
        draw.text(
            (22, y + 35),
            region + " " + style.replace("SansMono", "Sans Mono"),
            font=strong,
            fill=INK,
        )
        draw.text((22, y + 64), target, font=normal, fill=INK)
        native = natives.get(edition)
        if native is None:
            native = natives[edition] = Native(style, region)
        old = find_glyph((previous / style / "OTF" / region).glob("*.otf"), cp)
        new = find_glyph(folder.glob("*.ttf"), cp)
        new[0].set_var_design_coords([400])
        draw_glyph(canvas, centers[0], y + 5, old)
        draw_glyph(canvas, centers[1], y + 5, new)
        for j, key in enumerate(("second_host", "second_parallel"), start=2):
            host = int(receipt[key][2:], 16)
            gid = shape(native.hb, host, LANG[region])
            (form,) = local[region][host]
            piece = split(native.ft, host, gid, form, native.edition)[1]
            draw_glyph(canvas, centers[j], y + 5, (native.ft, gid), cut=piece.cut)
            draw.text((centers[j], y + 145), receipt[key], font=normal, fill=BLUE, anchor="mm")
        draw_glyph(canvas, centers[4], y + 5, chart_glyph(inputs, row, cp))
        draw.text((centers[4], y + 145), row["comparison"], font=normal, fill=INK, anchor="mm")
    canvas.save(output, optimize=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("inputs", "studies", "previous", "output"):
        parser.add_argument(field, type=Path)
    proof(**vars(parser.parse_args()))

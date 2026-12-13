"""Render source contours, their initial join and the actual fitted font at two weights."""

from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont
import freetype as ft
from measure import keyed
from local_drawing import Native
from segments import paint
from contrast import render


def run(studies, out):
    native = Native("SansMono", "SC")
    edition = studies / "SansMono-SC"
    rows = keyed(edition / "recipes.tsv")
    faces = [ft.Face(str(f)) for f in sorted(edition.glob("*.ttf"))]
    targets = ["U+2A540", "U+2A55A", "U+2A54F", "U+2A56C"]
    proof = Image.new("RGB", (1220, 1040), "white")
    pen = ImageDraw.Draw(proof)
    bold = ImageFont.truetype("DejaVuSans-Bold.ttf", 23)
    medium = ImageFont.truetype("DejaVuSans-Bold.ttf", 18)
    normal = ImageFont.truetype("DejaVuSans.ttf", 17)
    dark = "#152f41"
    ink = "#007869"
    pen.text(
        (25, 18), "SC Sans Mono    /    Keeping the final hook of U+9F20", font=bold, fill=dark
    )
    pen.text(
        (25, 55),
        "Teal marks selected contours. Red marks overlapping ink before fitting.",
        font=normal,
        fill=dark,
    )
    for j, h in enumerate(
        ["Target", "Left source", "Right source", "Before at 700", "Built at 400", "Built at 700"]
    ):
        pen.text((106 + 201 * j, 106), h, font=medium, fill=dark, anchor="mm")
    for i, target in enumerate(targets):
        row = rows[target]
        y = 128 + 225 * i
        pen.line((22, y, 1198, y), fill="#ccd8dd")
        pen.text((106, y + 79), target, font=medium, fill=dark, anchor="mm")
        pen.text(
            (106, y + 111),
            "Shorten" if row["fitting"] == "shorten" else "Reposition",
            font=normal,
            fill=ink,
            anchor="mm",
        )
        before = Image.new("RGB", (300, 300), "white")
        masks = []
        for j in (1, 2):
            k = "source" + str(j)
            gid = int(row[k + "_gid"])
            native.ft.set_var_design_coords([700])
            full = render(native.ft, gid, 300)[75:375, 75:375]
            part = paint(
                native.ft.glyph.outline._FT_Outline,
                tuple(map(int, row[k + "_indices"].split(","))),
                300,
                (0, 36),
            )
            masks.append(part)
            cell = Image.new("RGB", (300, 300), "white")
            cell.paste("#afbdc6", (0, 0, 300, 300), Image.fromarray(full))
            cell.paste(ink, (0, 0, 300, 300), Image.fromarray(part))
            before.paste(dark, (0, 0, 300, 300), Image.fromarray(part))
            x = 106 + j * 201
            proof.paste(cell.resize((170, 170), Image.Resampling.LANCZOS), (x - 85, y + 10))
            pen.text((x, y + 198), row[k], font=normal, fill=ink, anchor="mm")
        before.paste(
            "#e24125",
            (0, 0, 300, 300),
            Image.fromarray(((masks[0] >= 96) & (masks[1] >= 96)).astype("uint8") * 255),
        )
        proof.paste(before.resize((170, 170), Image.Resampling.LANCZOS), (624, y + 10))
        pen.text((709, y + 198), "No adjustment", font=normal, fill=dark, anchor="mm")
        cp = int(target[2:], 16)
        face = next(f for f in faces if f.get_char_index(cp))
        for j, weight in enumerate((400, 700)):
            face.set_var_design_coords([weight])
            tile = Image.new("RGB", (300, 300), "white")
            tile.paste(
                dark,
                (0, 0, 300, 300),
                Image.fromarray(render(face, face.get_char_index(cp), 300)[75:375, 75:375]),
            )
            proof.paste(
                tile.resize((170, 170), Image.Resampling.LANCZOS), (825 + j * 201, y + 10)
            )
        strip = row["strip2"]
        desc = (
            "Right span shortened by " + strip.split(",")[1] + " units"
            if strip != "-"
            else "Source widths retained"
        )
        pen.text((1010, y + 198), desc, font=normal, fill=dark, anchor="mm")
    native.font.close()
    proof.save(out, optimize=True)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

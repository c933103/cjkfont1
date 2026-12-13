"""Trace a change in contour assignment back to the source glyphs."""

import sys
from pathlib import Path
import csv
import freetype as ft
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "local-forms"))
from local_drawing import Native
from segments import paint
from contrast import render


def run(first, second, out, hook=False):
    style, region = ("SansMono", "SC") if hook else ("Sans", "TC")
    native = Native(style, region)
    target = 0x2A539 if hook else 0x201F4
    heading = "U+2A539   /   SC Sans Mono" if hook else "U+201F4   /   Taiwan Sans"
    labels = ["Left", "Left witness", "Right"] if hook else ["Upper right", "Lower right", "Left"]
    keys = ["source1", "witness1", "source2"] if hook else ["source1", "source2", "source3"]
    canvas = Image.new("RGB", (1070, 540), "white")
    pen = ImageDraw.Draw(canvas)
    strong = ImageFont.truetype("DejaVuSans-Bold.ttf", 23)
    label = ImageFont.truetype("DejaVuSans.ttf", 17)
    ink = "#162b3d"
    pen.text((26, 16), heading + "   /   weight 400", font=strong, fill=ink)
    for j, title in enumerate(["Part assignment", *labels, "Result"]):
        pen.text((111 + 211 * j, 74), title, font=label, anchor="mm", fill=ink)
    for i, root in enumerate((first, second)):
        folder = root / (style + "-" + region)
        y = 98 + 218 * i
        color = ["#b23d2a", "#007567"][i]
        with (folder / "recipes.tsv").open() as f:
            row = next(
                r for r in csv.DictReader(f, delimiter="\t") if r["target"] == f"U+{target:X}"
            )
        pen.line((18, y, 1052, y), fill="#d4dee4")
        pen.text(
            (111, y + 90), ["First cut", "Revised cut"][i], anchor="mm", font=strong, fill=color
        )
        for j in (1, 2, 3, 4):
            x = 111 + 211 * j
            if j <= 3:
                key = keys[j - 1]
                gid = int(row[key + "_gid"])
                full = Image.fromarray(render(native.ft, gid, 256)[64:320, 64:320])
                part = Image.fromarray(
                    paint(
                        native.ft.glyph.outline._FT_Outline,
                        tuple(map(int, row[key + "_indices"].split(","))),
                        256,
                        (0, 31),
                    )
                )
                cell = Image.new("RGB", (256, 256), "white")
                cell.paste("#adb8c0", (0, 0, 256, 256), full)
                cell.paste(color, (0, 0, 256, 256), part)
                pen.text((x, y + 189), row[key], font=label, anchor="mm", fill=color)
            else:
                for path in folder.glob("*.ttf"):
                    face = ft.Face(str(path))
                    gid = face.get_char_index(target)
                    if gid:
                        break
                assert gid
                face.set_var_design_coords([400])
                result = Image.fromarray(render(face, gid, 256)[64:320, 64:320])
                cell = Image.new("RGB", (256, 256), "white")
                cell.paste(ink, (0, 0, 256, 256), result)
            canvas.paste(cell.resize((158, 158), Image.Resampling.LANCZOS), (x - 79, y + 10))
    canvas.save(out, optimize=True)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:4]), hook=sys.argv[4:] == ["--hook"])

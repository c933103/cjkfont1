"""Show the native source contours and the actual compiled glyph next to a chart reference."""

import sys
import sqlite3
import zlib
from pathlib import Path
import csv
import freetype as ft
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "local-forms"))
from local_drawing import Native
from contrast import render
from segments import paint


def proof(studies, db, out):
    cases = [
        ("Sans-TC", "U+201F4"),
        ("Sans-TC", "U+2020D"),
        ("Serif-SC", "U+2022C"),
        ("Sans-JP", "U+2022C"),
    ]
    image = Image.new("RGB", (1120, 220 * len(cases) + 120), "white")
    pen = ImageDraw.Draw(image)
    head = ImageFont.truetype("DejaVuSans-Bold.ttf", 22)
    body = ImageFont.truetype("DejaVuSans.ttf", 17)
    dark = "#162b3d"
    accent = "#006f70"
    pen.text((26, 17), "Nested forms   /   selected contours in teal", fill=dark, font=head)
    for i, label in enumerate(
        ["Edition", "Inner 1", "Inner 2", "Outer", "Built at 400", "Chart figure"]
    ):
        pen.text((90 + 187 * i, 78), label, fill=dark, anchor="mm", font=body)
    with sqlite3.connect(db) as con:
        for i, (edition, target) in enumerate(cases):
            cp = int(target[2:], 16)
            folder = studies / edition
            with (folder / "recipes.tsv").open() as f:
                row = next(r for r in csv.DictReader(f, delimiter="\t") if r["target"] == target)
            n = Native(*edition.split("-"))
            y = 100 + 220 * i
            pen.line((22, y, 1098, y), fill="#c5d4db")
            pen.text((90, y + 74), edition, fill=dark, font=body, anchor="mm")
            pen.text((90, y + 105), target, fill=accent, font=body, anchor="mm")
            for j in range(1, 4):
                key = f"source{j}"
                gid = int(row[key + "_gid"])
                full = Image.fromarray(render(n.ft, gid, 256)[64:320, 64:320])
                part = Image.fromarray(
                    paint(
                        n.ft.glyph.outline._FT_Outline,
                        tuple(map(int, row[key + "_indices"].split(","))),
                        256,
                        (0, 31),
                    )
                )
                example = Image.new("RGB", (256, 256), "white")
                example.paste("#a9b6c1", (0, 0, 256, 256), full)
                example.paste(accent, (0, 0, 256, 256), part)
                x = 90 + 187 * j
                image.paste(example.resize((150, 150), Image.Resampling.LANCZOS), (x - 75, y + 16))
                pen.text((x, y + 188), row[key], font=body, anchor="mm", fill=accent)
            for path in folder.glob("*.ttf"):
                face = ft.Face(str(path))
                gid = face.get_char_index(cp)
                if gid:
                    break
            assert gid
            face.set_var_design_coords([400])
            glyph = Image.fromarray(render(face, gid, 256)[64:320, 64:320])
            image.paste(
                dark,
                (763, y + 16, 913, y + 166),
                glyph.resize((150, 150), Image.Resampling.LANCZOS),
            )
            region = {"TC": "T", "SC": "G", "JP": "J"}[edition.split("-")[1]]
            label, pixels = con.execute(
                "SELECT label,pixels FROM reference WHERE cp=? AND label LIKE ? ORDER BY label LIMIT 1",
                (cp, region + "%"),
            ).fetchone()
            ref = Image.frombytes("L", (88, 88), zlib.decompress(pixels))
            image.paste(
                dark, (950, y + 16, 1100, y + 166), ref.resize((150, 150), Image.Resampling.LANCZOS)
            )
            pen.text((1025, y + 188), label, font=body, anchor="mm", fill=dark)
            n.font.close()
    image.save(out, optimize=True)


if __name__ == "__main__":
    proof(*map(Path, sys.argv[1:]))

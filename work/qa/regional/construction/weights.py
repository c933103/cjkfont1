"""Render one newly constructed character in all 15 editions from the compiled fonts."""

import sys
from pathlib import Path
import csv
import freetype as ft
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "local-forms"))
from contrast import render


def proof(root, out):
    cp = 0x26A17
    image = Image.new("RGB", (1440, 1010), "white")
    pen = ImageDraw.Draw(image)
    title = ImageFont.truetype("DejaVuSans-Bold.ttf", 26)
    normal = ImageFont.truetype("DejaVuSans.ttf", 18)
    small = ImageFont.truetype("DejaVuSans.ttf", 16)
    ink = "#172d40"
    pen.text((30, 18), "U+26A17    /    Regional construction study", font=title, fill=ink)
    pen.text(
        (1412, 26),
        "Weights 300, 400 and 700     •     Sources shown below each group",
        anchor="ra",
        font=normal,
        fill="#176571",
    )
    for i, style in enumerate(("Sans", "SansMono", "Serif")):
        x = 100 + i * 445
        pen.text((x + 222, 85), style, font=title, anchor="mm", fill=ink)
        for j, region in enumerate(("JP", "KR", "SC", "TC", "HK")):
            y = 112 + j * 177
            if not i:
                pen.text((48, y + 70), region, font=title, anchor="mm", fill="#176571")
                pen.line((20, y, 1420, y), fill="#ccd9e5")
            folder = root / (style + "-" + region)
            with (folder / "recipes.tsv").open() as f:
                row = next(
                    (r for r in csv.DictReader(f, delimiter="\t") if r["target"] == f"U+{cp:X}"),
                    None,
                )
            if not row:
                pen.text((x + 222, y + 70), "No construction", font=normal, anchor="mm", fill=ink)
                continue
            for path in sorted(folder.glob("*.ttf")):
                face = ft.Face(str(path))
                gid = face.get_char_index(cp)
                if gid:
                    break
            assert gid and row["structure"] == "⿰舟攴"
            for k, weight in enumerate((300, 400, 700)):
                face.set_var_design_coords([weight])
                mask = Image.fromarray(render(face, gid, 256)[64:320, 64:320]).resize(
                    (132, 132), Image.Resampling.LANCZOS
                )
                x0 = x + 15 + 141 * k
                image.paste(ink, (x0, y + 7, x0 + 132, y + 139), mask)
            pen.text(
                (x + 222, y + 154),
                row["first"] + "    +    " + row["second"],
                anchor="mm",
                font=small,
                fill="#176571",
            )
    image.save(out, optimize=True)


if __name__ == "__main__":
    proof(*map(Path, sys.argv[1:]))

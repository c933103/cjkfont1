"""Trace the exact old and new donors next to frozen control reconstructions."""

import sys
from types import SimpleNamespace
from tempfile import TemporaryDirectory
from pathlib import Path
import freetype as ft
from PIL import Image, ImageDraw, ImageFont
from components import key, Native, render, shape, LANG, paint
from local_drawing import at, factor
from assembly import combine
from screen import trial

CASES = [("TC", "峬"), ("SC", "鱺"), ("JP", "椀"), ("KR", "飥"), ("HK", "奶"), ("HK", "杪")]


def rebuild(native, row):
    parts = []
    cuts = []
    moves = []
    for i in (1, 2):
        k = "source" + str(i)
        parts.append(
            SimpleNamespace(
                gid=int(row[k + "_gid"]),
                cp=int(row[k][2:], 16),
                edition=native.edition,
                side=i - 1,
                ids=row["structure"],
                contours=tuple(map(int, row[k + "_indices"].split(","))),
            )
        )
        moves.append(tuple(map(int, row["move" + str(i)].split(","))))
        s = row["strip" + str(i)]
        cuts.append(None if s == "-" else tuple(map(int, s.split(","))))
    return at(combine(native, parts, moves, cuts), factor(native.font, 400))


def run(studies, out):
    canvas = Image.new("RGB", (1380, 178 + len(CASES) * 222), "white")
    pen = ImageDraw.Draw(canvas)
    title = ImageFont.truetype("DejaVuSans-Bold.ttf", 29)
    bold = ImageFont.truetype("DejaVuSans-Bold.ttf", 22)
    normal = ImageFont.truetype("DejaVuSans.ttf", 19)
    navy = "#172d43"
    teal = "#04776f"
    rust = "#a3482a"
    pen.text(
        (27, 19), "Regional component choice    /    Noto Sans CJK at 400", fill=navy, font=title
    )
    pen.text(
        (27, 69),
        "Coloured contours show the part used. Percentages measure agreement on regional differences at 384 ppem.",
        fill=navy,
        font=normal,
    )
    for j, t in enumerate(
        ["Control", "Old donor", "New donor", "Before", "After", "Hidden original"]
    ):
        pen.text((115 + j * 230, 127), t, font=bold, fill=navy, anchor="mm")
    for i, (region, c) in enumerate(CASES):
        native = Native("Sans", region)
        target = f"U+{ord(c):X}"
        folder = studies / ("Sans-" + region)
        control = key(folder / "controls.tsv")[target]
        decision = key(folder / "control-choices.tsv")[target]
        before, after = (key(folder / f)[target] for f in ("before.tsv", "after.tsv"))
        y = 158 + 222 * i
        pen.line((22, y, 1358, y), fill="#c4d4da")
        pen.text((115, y + 79), region, font=title, fill=navy, anchor="mm")
        pen.text((115, y + 121), target, font=normal, fill=navy, anchor="mm")
        for j, (row, col) in enumerate(((before, rust), (after, teal))):
            k = "source" + str(int(decision["side"]) + 1)
            gid = int(row[k + "_gid"])
            native_image = Image.fromarray(render(native.ft, gid, 320)[80:400, 80:400])
            part = paint(
                native.ft.glyph.outline._FT_Outline,
                tuple(map(int, row[k + "_indices"].split(","))),
                320,
                (0, 38),
            )
            tile = Image.new("RGB", (320, 320), "white")
            tile.paste("#afbcc7", (0, 0, 320, 320), native_image)
            tile.paste(col, (0, 0, 320, 320), Image.fromarray(part))
            x = 345 + 230 * j
            canvas.paste(tile.resize((168, 168), Image.Resampling.LANCZOS), (x - 84, y + 10))
            pen.text((x, y + 197), row[k], font=normal, anchor="mm", fill=col)
        with TemporaryDirectory() as tmp:
            font = Path(tmp) / "samples.ttf"
            trial(font, {65: rebuild(native, before), 66: rebuild(native, after)})
            face = ft.Face(str(font))
            for j, (source, gid) in enumerate(
                [
                    (face, face.get_char_index(65)),
                    (face, face.get_char_index(66)),
                    (native.ft, shape(native.hb, ord(c), LANG[region])),
                ]
            ):
                x = 805 + 230 * j
                tile = Image.new("RGB", (320, 320), "white")
                tile.paste(
                    navy,
                    (0, 0, 320, 320),
                    Image.fromarray(render(source, gid, 320)[80:400, 80:400]),
                )
                canvas.paste(tile.resize((168, 168), Image.Resampling.LANCZOS), (x - 84, y + 10))
                if j < 2:
                    val = float(control[["old", "new"][j] + "_local_share_384"])
                    pen.text((x, y + 197), f"{val:.1%}", font=normal, fill=navy, anchor="mm")
        native.font.close()
    canvas.save(out, optimize=True)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

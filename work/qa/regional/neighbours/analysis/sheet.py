"""Render clipped donor contours and paired comparisons directly from the fonts."""

from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import freetype as ft
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from neighbours import Native, key, LANG, shape, code

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "treatment"))
from proof import rebuild, trial, render, paint


def run(root, out):
    navy, teal, red = "#142f47", "#007765", "#a04620"
    page = Image.new("RGB", (1150, 1200), "white")
    pen = ImageDraw.Draw(page)

    def text(x, y, label, size=20, color=navy, bold=False, anchor="mm"):
        pen.text(
            (x, y),
            label,
            font=ImageFont.truetype("DejaVuSans" + ("-Bold" if bold else "") + ".ttf", size),
            fill=color,
            anchor=anchor,
        )

    def tile(x, y, face, gid, indices=None):
        m = Image.fromarray(render(face, gid, 320)[80:400, 80:400])
        im = Image.new("RGB", (320, 320), "white")
        im.paste("#b5c1cb" if indices else navy, (0, 0, 320, 320), m)
        if indices:
            ink = paint(face.glyph.outline._FT_Outline, indices, 320, (0, 38))
            im.paste(teal, (0, 0, 320, 320), Image.fromarray(ink))
        page.paste(im.resize((142, 142), Image.Resampling.LANCZOS), (x - 71, y - 71))

    text(30, 35, "How the same component behaves across editions", 30, bold=True, anchor="lm")
    text(
        30,
        81,
        "Noto Sans CJK at weight 400. Green marks the contours taken from each local source.",
        20,
        anchor="lm",
    )
    for j, s in enumerate(
        ["Edition", "First source", "Second source", "Rebuilt", "Hidden original"]
    ):
        text(115 + 230 * j, 134, s, 21, bold=True)
    for i, (reg, c) in enumerate(
        [("JP", "淆"), ("SC", "淆"), ("HK", "襚"), ("KR", "襚"), ("HK", "𠆯")]
    ):
        n = Native("Sans", reg)
        t = f"U+{ord(c):X}"
        path = root / ("Sans-" + reg)
        control = i < 4
        r = key(path / ("recovered.tsv" if control else "recipes.tsv"))[t]
        y = 235 + 204 * i
        pen.line((25, y - 77, 1125, y - 77), fill="#c1ced7")
        text(115, y - 10, reg, 28, bold=True)
        text(115, y + 27, t, 19)
        for j, k in enumerate(["source1", "source2"]):
            x = 345 + 230 * j
            tile(x, y, n.ft, int(r[k + "_gid"]), tuple(map(int, r[k + "_indices"].split(","))))
            text(x, y + 95, r[k], 18, teal)
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / "test.ttf"
            trial(p, {65: rebuild(n, r)})
            ftface = ft.Face(str(p))
            tile(805, y, ftface, ftface.get_char_index(65))
        if control:
            tile(1035, y, n.ft, shape(n.hb, ord(c), LANG[reg]))
            s = float(r["local_share_384"])
            text(805, y + 95, f"{s:.1%} local", 18, teal if s >= 0.6 else red, True)
        else:
            text(1035, y, "No local original", 19)
            text(805, y + 95, "New candidate", 18, teal)
        n.font.close()
    text(
        30,
        1173,
        "Local share counts only pixels where the original and the strongest rival differ at 384 ppem.",
        19,
        anchor="lm",
    )
    page.save(out, optimize=True)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

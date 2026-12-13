"""Recreate the measured controls from the original build receipts."""

from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from PIL import Image, ImageDraw, ImageFont
import freetype as ft
import json

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from draw import Native, Builder, combine, old_parts, key, shape, LANG, code
from components import render, paint
from screen import trial
from local_drawing import at, factor


def run(choice, extra, bank, study, dest):
    blue = "#16344b"
    teal = "#007267"
    rust = "#aa381d"
    sheet = Image.new("RGB", (1260, 1050), "white")
    draw = ImageDraw.Draw(sheet)

    def label(x, y, s, size=19, c=blue, b=False, anchor="mm"):
        draw.text(
            (x, y),
            s,
            fill=c,
            font=ImageFont.truetype("DejaVuSans" + ("-Bold" if b else "") + ".ttf", size),
            anchor=anchor,
        )

    def tile(x, y, face, gid, ix=None):
        im = Image.new("RGB", (400, 400), "white")
        m = Image.fromarray(render(face, gid, 400)[100:500, 100:500])
        im.paste("#bfcad4" if ix else blue, (0, 0, 400, 400), m)
        if ix:
            im.paste(
                teal,
                (0, 0, 400, 400),
                Image.fromarray(paint(face.glyph.outline._FT_Outline, ix, 400, (0, 48))),
            )
        sheet.paste(im.resize((156, 156), Image.Resampling.LANCZOS), (x - 78, y - 78))

    label(25, 32, "Rebuilding the joins inside a component", 31, blue, True, "lm")
    label(
        25,
        75,
        "Green shows the contours used from two native hosts. Scores use only pixels differing between regions at 384 ppem.",
        19,
        anchor="lm",
    )
    for j, s in enumerate(
        ["Edition", "Local source A", "Local source B", "Previous", "Rebuilt", "Hidden original"]
    ):
        label(105 + 210 * j, 123, s, 21, blue, True)
    for j, (ed, c) in enumerate(
        [("Sans-SC", "淆"), ("Sans-KR", "隘"), ("Sans-TC", "螖"), ("SansMono-KR", "姶")]
    ):
        t = f"U+{ord(c):X}"
        n = Native(*ed.split("-"))
        b = Builder(n, json.loads((bank / (ed + ".json")).read_text()))
        r = key(study / ed / "controls.tsv")[t]
        row = key(
            choice / ed / "before.tsv" if r["base"] == "fit" else extra / ed / "recovered.tsv"
        )[t]
        z, (_, moves, new, _) = b.propose(row)
        assert all(str(z[k]) == r[k] for k in ["target", "source", "second", "side"])
        old = combine(n, old_parts(n, row), moves)
        side = int(r["side"])
        for g in new:
            boundary = g.endPtsOfContours[len(r["source1_indices"].split(",")) - 1] + 1
            for idx in (range(boundary) if side else range(boundary, len(g.coordinates))):
                x, y = g.coordinates[idx]
                delta = int(r["adjustment"])
                g.coordinates[idx] = (
                    (x + delta, y) if r["structure"][0] == "⿰" else (x, y - delta)
                )
            g.recalcBounds(None)
        y = 230 + 221 * j
        draw.line((20, y - 83, 1240, y - 83), fill="#c5d3dc")
        label(105, y - 14, ed, 20, blue, True)
        label(105, y + 23, t, 19)
        for k, (src, idx) in enumerate(
            [("source", "first_indices"), ("second", "second_indices")]
        ):
            x = 315 + 210 * k
            tile(
                x,
                y,
                n.ft,
                shape(n.hb, code(r[src]), LANG[n.edition[1]]),
                tuple(map(int, r[idx].split(","))),
            )
            label(x, y + 103, r[src], 18, teal)
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "control.ttf"
            trial(path, {65 + i: at(p, factor(n.font, 400)) for i, p in enumerate([old, new])})
            f = ft.Face(str(path))
            for i, mode in enumerate(["old", "new"]):
                x = 735 + 210 * i
                tile(x, y, f, f.get_char_index(65 + i))
                label(
                    x, y + 103, format(float(r[mode + "_local_share_384"]), ".1%"), 20, blue, True
                )
        tile(1155, y, n.ft, shape(n.hb, ord(c), LANG[n.edition[1]]))
        ok = r["new_topology"] == "matches" and r["new_legacy_pass"] == "True"
        label(
            1155,
            y + 103,
            "Ink check passed" if ok else "Ink check failed",
            17,
            teal if ok else rust,
        )
        n.font.close()
    sheet.save(dest, optimize=True)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

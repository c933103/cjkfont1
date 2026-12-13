"""Render two holdout examples from each repeated role, plus a placement-sensitive comparison."""

import argparse
from pathlib import Path
import sys
import tempfile

import freetype as ft
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "local-forms"))
from local_drawing import Native, LANG, at, factor, source_structures, shape, split
from contrast import render
from export import read
from screen import trial


def proof(inputs, results, output):
    local, _, _ = source_structures(inputs)
    examples = [("Sans", "TC", "艀艒娟捐岻"), ("SansMono", "HK", "眠")]
    canvas = Image.new(
        "RGB", (1000, 168 * sum(len(chars) for _, _, chars in examples) + 110), "white"
    )
    draw = ImageDraw.Draw(canvas)
    text = ImageFont.truetype("DejaVuSans.ttf", 16)
    title = ImageFont.truetype("DejaVuSans-Bold.ttf", 16)
    for j, col in enumerate(
        [
            "Edition",
            "First donor",
            "Second donor",
            "Reconstruction",
            "Hidden original",
            "Other region",
        ]
    ):
        draw.text((85 + 166 * j, 30), col, fill="#183853", font=title, anchor="mm")
    idx = 0
    for style, region, chars in examples:
        native = Native(style, region)
        rows = read(results / (style + "-" + region) / "control.contrast.tsv")
        for ch in chars:
            cp = ord(ch)
            row = next(x for x in rows if x["target"] == f"U+{cp:X}")
            rivals = row["rival_384"].split("/")
            hosts = [int(x[2:], 16) for x in row["hosts"].split()[::2]]
            ids = [shape(native.hb, h, LANG[region]) for h in hosts]
            pieces = []
            for side, (h, gid) in enumerate(zip(hosts, ids)):
                (form,) = local[region][h]
                pieces.append(split(native.ft, h, gid, form, native.edition)[side])
            pair = native.assemble(*pieces)
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "proof.ttf"
                trial(path, {cp: at(pair, factor(native.font, 400))})
                face = ft.Face(str(path))
                cases = [
                    (native.ft, ids[0]),
                    (native.ft, ids[1]),
                    (face, face.get_char_index(cp)),
                    (native.ft, shape(native.hb, cp, LANG[region])),
                    (native.ft, shape(native.hb, cp, LANG[rivals[0]])),
                ]
                y = 55 + idx * 168
                idx += 1
                draw.line((20, y, 980, y), fill="#c7d3dd")
                for j, name in enumerate(
                    (
                        style + " " + region,
                        row["target"],
                        "Old test passed" if row["legacy_pass"] == "True" else "Old test failed",
                    )
                ):
                    draw.text((82, y + 46 + 27 * j), name, fill="#183853", font=text, anchor="mm")
                labels = [
                    f"U+{hosts[0]:X}",
                    f"U+{hosts[1]:X}",
                    row["counters_384"] + " counters",
                    region,
                    "/".join(rivals),
                ]
                for j, (face, gid) in enumerate(cases):
                    mask = render(face, gid, 240)[60:300, 60:300]
                    scaled = Image.fromarray(mask).resize((125, 125), Image.Resampling.LANCZOS)
                    canvas.paste("#14222f", (189 + 166 * j, y + 5, 314 + 166 * j, y + 130), scaled)
                    draw.text(
                        (251 + j * 166, y + 146), labels[j], fill="#135e8d", font=text, anchor="mm"
                    )
    draw.text(
        (22, canvas.height - 24),
        "Counters give enclosed spaces in the reconstruction and hidden original, respectively, at 384 ppem.",
        font=text,
        fill="#183853",
        anchor="lm",
    )
    canvas.save(output, optimize=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("inputs", "results", "output"):
        p.add_argument(name, type=Path)
    proof(**vars(p.parse_args()))

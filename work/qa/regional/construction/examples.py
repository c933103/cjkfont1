"""Repeat the original Taiwan controls with the contour-group constructor."""

import sys
from pathlib import Path
import tempfile
import freetype as ft
from PIL import Image, ImageFont, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "local-forms"))
from local_drawing import Native, LANG, source_structures, shape, split, at, factor
from component_index import indexed
from compose import representatives, Composer
from check_controls import eligible_controls
from contrast import render
from screen import trial
from export import read


def run(inputs, cache, reports, output):
    face = Native("Sans", "TC")
    local, _, sec = source_structures(inputs)
    sample = dict(eligible_controls(face, local, sec)[:250])
    prior = {int(r["target"][2:], 16): r for r in read(reports / "Sans-TC/control.contrast.tsv")}
    pool = indexed(cache, face, local["TC"], sec, interlocking=True)
    gids = {shape(face.hb, cp, LANG["TC"]) for cp in sample}
    excluded = set(sample) | {p.cp for ps in pool.values() for p in ps if p.gid in gids}
    chars = list(map(ord, "艀艒娟捐岻"))
    roles = {(sample[c][0], i, v) for c in chars for i, v in enumerate(sample[c][1:])}
    engine = Composer(face, representatives(face, pool, excluded, roles))
    old = {}
    new = {}
    data = {}
    ratio = factor(face.font, 400)
    for cp in chars:
        hosts = [int(h[2:], 16) for h in prior[cp]["hosts"].split()[::2]]
        pieces = []
        for i, h in enumerate(hosts):
            (form,) = local["TC"][h]
            gid = shape(face.hb, h, LANG["TC"])
            pieces.append(split(face.ft, h, gid, form, face.edition)[i])
        old[cp] = at(face.assemble(*pieces), ratio)
        d = engine.draw(cp, sample[cp])
        if d:
            assert all(x.cp not in excluded and x.gid not in gids for x in d[:4])
            new[cp] = at(d[4], ratio)
            data[cp] = (d[0], d[2], d[5])
            print(chr(cp), chr(d[0].cp), chr(d[2].cp), d[5], flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        trial(folder / "old.ttf", old)
        trial(folder / "new.ttf", new)
        a, b = ft.Face(str(folder / "old.ttf")), ft.Face(str(folder / "new.ttf"))
        image = Image.new("RGB", (1100, 1010), "white")
        pen = ImageDraw.Draw(image)
        title = ImageFont.truetype("DejaVuSans-Bold.ttf", 24)
        body = ImageFont.truetype("DejaVuSans.ttf", 18)
        ink = "#162c40"
        pen.text((24, 18), "Taiwan Sans   /   hidden originals at weight 400", font=title, fill=ink)
        for i, label in enumerate(
            ("Target", "Earlier build", "New donor 1", "New donor 2", "New build", "Original")
        ):
            pen.text((90 + i * 184, 82), label, font=body, anchor="mm", fill=ink)
        for j, cp in enumerate(chars):
            y = 105 + j * 180
            pen.line((20, y, 1080, y), fill="#c8d7e4")
            pen.text((90, y + 70), f"U+{cp:04X}", font=body, anchor="mm", fill=ink)
            entries = [(a, a.get_char_index(cp), "")]
            if cp in data:
                p, q, shift = data[cp]
                entries.extend([(face.ft, h.gid, f"U+{h.cp:04X}") for h in (p, q)])
                entries.append((b, b.get_char_index(cp), f"Shift {shift:+d}"))
            else:
                entries.extend([(None, None, "")] * 2 + [(None, None, "Withheld")])
            entries.append((face.ft, shape(face.hb, cp, LANG["TC"]), ""))
            for i, (font, gid, label) in enumerate(entries, 1):
                x = 90 + i * 184
                if font:
                    mask = Image.fromarray(render(font, gid, 280)[70:350, 70:350]).resize(
                        (134, 134), Image.Resampling.LANCZOS
                    )
                    image.paste(ink, (x - 67, y + 9, x + 67, y + 143), mask)
                pen.text((x, y + 157), label, font=body, anchor="mm", fill="#086470")
        image.save(output, optimize=True)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

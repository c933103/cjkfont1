"""Compare completed drawings to source-labelled Unicode 18 multicolumn Han charts."""

import io
import argparse
import re
from collections import defaultdict
from pathlib import Path
import numpy as np
import pymupdf
import freetype as ft
from PIL import Image
from assess_release import bitmap, counter_signature, distance, tsv, write_rows


def normalized(im):
    ys, xs = np.where(im > 112)
    if len(ys) == 0:
        return None
    image = Image.fromarray(im[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1])
    return np.pad(np.asarray(image.resize((80, 80), Image.Resampling.BOX)), 4)


def source_cells(page, embedded=False):
    cp = None
    pending = None
    for s in page.get_texttrace():
        if not s["chars"]:
            continue
        text = "".join(chr(c[0]) for c in s["chars"])
        if s["font"] == "Arial" and 9.5 < s["size"] < 10.5 and re.fullmatch("[0-9A-F]{5}", text):
            cp = int(text, 16)
            pending = None
        elif cp is not None and 17 < s["size"] < 24 and len(s["chars"]) == 1:
            pending = (s["chars"][0][2], s["size"], s["font"], s["chars"][0][1])
        elif (
            pending
            and s["font"] == "UnihanInfo"
            and re.match(r"^[A-Z][A-Za-z0-9]*(?:-|[0-9])", text)
        ):
            (x, y), em, font_name, gid = pending
            pending = None
            # Associate only the caption beneath this specific printed glyph.
            lx, ly = s["chars"][0][2]
            if abs(lx - x) <= 12 and 2 < ly - y < 16:
                if embedded:
                    yield cp, text, font_name, gid
                else:
                    yield cp, text, (x - 0.03 * em, y - 0.94 * em, x + 1.03 * em, y + 0.19 * em)


def chart_images(folder, wanted):
    result = defaultdict(list)
    for file in sorted(folder.glob("U*.pdf")):
        with pymupdf.open(file) as doc:
            faces = {}
            for page in doc:
                cells = [c for c in source_cells(page, embedded=True) if c[0] in wanted]
                if not cells:
                    continue
                names = defaultdict(list)
                for resource in page.get_fonts():
                    names[resource[3].split("+")[-1]].append(resource[0])
                for cp, source, name, gid in cells:
                    ids = set(names[name])
                    assert len(ids) == 1, (file.stem, page.number, name, ids)
                    xref = ids.pop()
                    if xref not in faces:
                        faces[xref] = ft.Face(io.BytesIO(doc.extract_font(xref)[-1]))
                        faces[xref].set_pixel_sizes(0, 128)
                    face = faces[xref]
                    face.load_glyph(
                        gid, ft.FT_LOAD_RENDER | ft.FT_LOAD_NO_HINTING | ft.FT_LOAD_NO_BITMAP
                    )
                    bm = face.glyph.bitmap
                    im = np.frombuffer(bytes(bm.buffer), dtype="uint8").reshape(bm.rows, bm.pitch)[
                        :, : bm.width
                    ]
                    image = normalized(im)
                    if image is not None:
                        result[cp].append((file.stem, page.number + 1, source, image))
    return result


def run(inputs, out, audit, fonts):
    rows = tsv(audit)
    target = {int(r["target"][2:], 16): r for r in rows}
    for f in fonts:
        face = ft.Face(str(f))
        for cp, gid in face.get_chars():
            if cp in target and gid:
                target[cp]["im"] = normalized(bitmap(face, cp))
    pictures = chart_images(inputs, target.keys())
    # Compare with independently charted code points sharing a positional
    # component, including when no third-party comparison font covers the target.
    peers = defaultdict(set)
    reduced = {}

    def small(im):
        return (
            np.asarray(
                Image.fromarray(im).resize((24, 24), Image.Resampling.BOX), dtype=np.float32
            ).ravel()
            / 255
        )

    for cp, forms in pictures.items():
        if not forms:
            continue
        ids = target[cp]["ids"]
        for side in (1, 2):
            peers[ids[0], side, ids[side]].add(cp)
        reduced[cp] = np.stack([small(ref) for _, _, _, ref in forms])
    details = []
    for cp, r in target.items():
        im = r["im"]
        rendered = pictures.get(cp, [])
        if not rendered:
            continue
        ids = r["ids"]
        pool = (peers[ids[0], 1, ids[1]] | peers[ids[0], 2, ids[2]]) - {cp}
        thumb = small(im)
        ranked = sorted(
            pool, key=lambda other: float(np.min(np.mean((reduced[other] - thumb) ** 2, axis=1)))
        )[:4]
        if r["closest_tested"]:
            rival = int(r["closest_tested"], 16)
            if rival in pictures and rival not in ranked:
                ranked.append(rival)
        wrong, foil = min(
            ((distance(im, ref), k) for k in ranked for _, _, _, ref in pictures[k]),
            default=(None, None),
        )
        for chart, p, src, w in rendered:
            score = distance(im, w)
            details.append(
                dict(
                    target=r["target"],
                    batch=r["batch"],
                    chart=chart,
                    page=p,
                    source=src,
                    drawing_counters=counter_signature(im),
                    chart_counters=counter_signature(w),
                    symmetric_distance_px=round(score, 3),
                    foil=f"{foil:X}" if foil else "",
                    tested_foil_characters=len(ranked),
                    margin_against_foil_px=round(wrong - score, 3) if wrong is not None else "",
                )
            )
    write_rows(out, details)
    print("Official chart comparisons", len(details), "targets", len(pictures), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("inputs", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("audit", type=Path)
    p.add_argument("fonts", type=Path, nargs="+")
    a = p.parse_args()
    run(a.inputs, a.out, a.audit, a.fonts)

"""Compare held-out reconstructions with genuine localized alternatives in the same typeface."""

import ctypes
import freetype as ft
import numpy as np
from scipy.ndimage import label

from local_drawing import LANG, shape


def alternatives(native, cp):
    region = native.edition[1]
    default = shape(native.hb, cp, LANG[region])
    variants = {}
    for other, lang in LANG.items():
        gid = shape(native.hb, cp, lang)
        if gid and gid != default:
            variants.setdefault(gid, []).append(other)
    return variants


def render(face, gid, size):
    face.set_pixel_sizes(0, size)
    face.load_glyph(gid, ft.FT_LOAD_NO_HINTING | ft.FT_LOAD_NO_BITMAP | ft.FT_LOAD_RENDER)
    glyph = face.glyph
    bm = glyph.bitmap
    data = ctypes.string_at(bm._FT_Bitmap.buffer, bm.pitch * bm.rows)
    image = np.frombuffer(data, dtype="uint8").reshape(bm.rows, bm.pitch)[:, : bm.width]
    # Keep common em coordinates including sidebearings and overshoots.
    pad = size // 4
    grid = np.zeros((size + 2 * pad, size + 2 * pad), dtype="uint8")
    x = pad + glyph.bitmap_left
    y = pad + round(0.88 * size) - glyph.bitmap_top
    grid[y : y + bm.rows, x : x + bm.width] = image
    return grid


def topology(image, size):
    # Keep the area cutoff constant in em units, ignoring single-pixel specks.
    bg, _ = label(np.pad(image < 128, 1, constant_values=True))
    return int((np.bincount(bg.ravel())[2:] >= 6 * (size / 96) ** 2).sum())


def compare(rows, donors, trial, native):
    results = []
    region = native.edition[1]
    for row in rows:
        cp = int(row["target"][2:], 16)
        if cp not in donors:
            continue
        gid = shape(native.hb, cp, LANG[region])
        variants = alternatives(native, cp)
        record = dict(
            target=row["target"],
            structure=row["structure"],
            legacy_pass=row["pass_identity_screen"],
            hosts=" ".join(f"U+{p.cp:X}" for p in donors[cp]),
        )
        winners = []
        holes = []
        for size in (192, 384):
            candidate = render(trial, trial.get_char_index(cp), size)
            local = render(native.ft, gid, size)
            a, b = topology(candidate, size), topology(local, size)
            holes.append(a == b)
            record[f"counters_{size}"] = f"{a}/{b}"
            comparisons = []
            for alt, regions in variants.items():
                other = render(native.ft, alt, size)
                # Vote only where the two authentic regional renderings differ.
                mask = (local >= 128) != (other >= 128)
                area = int(mask.sum())
                if area < 6 * (size / 96) ** 2:
                    continue
                support = np.mean((candidate[mask] >= 128) == (local[mask] >= 128))
                comparisons.append((float(support), "/".join(regions)))
            support, rival = min(comparisons, default=(None, ""))
            record[f"local_share_{size}"] = round(support, 4) if support is not None else ""
            record[f"rival_{size}"] = rival
            winners.append((support, rival))
        if not variants:
            verdict = "shared"
        elif any(v is None for v, _ in winners):
            verdict = "indistinguishable"
        elif all(v >= 0.6 for v, _ in winners):
            verdict = "local preference"
        elif winners[0][1] == winners[1][1] and all(v <= 0.4 for v, _ in winners):
            verdict = "other preference"
        else:
            verdict = "ambiguous"
        record["regional_test"] = verdict
        record["topology"] = (
            "matches" if all(holes) else "disagrees" if not any(holes) else "size sensitive"
        )
        results.append(record)
    return results

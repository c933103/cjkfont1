"""Extract complete contour groups even where adjacent radicals overhang each other."""

import ctypes as ct

import freetype as ft
import numpy as np
from PIL import Image
from scipy.ndimage import label, maximum_filter

from local_drawing import Piece, bounds, seams


def partition(boxes, spans, vertical):
    # Nested contours (e.g. counters) must travel with their exterior.
    if len(spans) < 2:
        return
    centres = []
    for x, y, u, v in boxes:
        outer = max(
            (i for i, (a, b, c, d) in enumerate(boxes) if a <= x and b <= y and c >= u and d >= v),
            key=lambda i: spans[i][1] - spans[i][0],
        )
        centres.append(sum(spans[outer]) // 2)
    values = sorted(set(centres))
    options = []
    for lo, hi in zip(values, values[1:]):
        if hi - lo < 26:
            continue
        left = tuple(i for i, t in enumerate(centres) if t <= lo)
        right = tuple(i for i, t in enumerate(centres) if t >= hi)
        a = max(spans[i][1] for i in left)
        b = min(spans[i][0] for i in right)
        middle = (a + b) // 2 + (880 if vertical else 0)
        if b - a < -160 or not 190 <= middle <= 810:
            continue
        # Prefer broad separation of stroke centres with minimal overhang.
        merit = 3 * (b - a) + (hi - lo) - abs(middle - 470) // 3
        options.append((merit, left, right, middle))
    if options:
        _, left, right, middle = max(options)
        return left, right, middle


def paint(outline, contours, size=96, offset=(0, 11)):
    # Copy selected scaled contours into independent storage. Keep the source intact.
    if (
        not contours
        or len(set(contours)) != len(contours)
        or min(contours) < 0
        or max(contours) >= outline.n_contours
    ):
        raise ValueError("Invalid source contours")
    vec = ft.FT_Vector
    coords = (vec * outline.n_points)()
    tags = (ct.c_ubyte * outline.n_points)()
    ends = (ct.c_short * len(contours))()
    n = 0
    for j, i in enumerate(contours):
        start = 0 if i == 0 else outline.contours[i - 1] + 1
        length = outline.contours[i] + 1 - start
        for src, dst, unit in ((outline.points, coords, ct.sizeof(vec)), (outline.tags, tags, 1)):
            ct.memmove(
                ct.addressof(dst) + n * unit,
                ct.addressof(src.contents) + start * unit,
                length * unit,
            )
        n += length
        ends[j] = n - 1
    sub = ft.FT_Outline(len(ends), n, coords, tags, ends, 0)
    ft.FT_Outline_Translate(ct.byref(sub), offset[0] * 64, offset[1] * 64)
    image = np.zeros((size, size), dtype=np.uint8)
    dest = ft.FT_Bitmap(
        size,
        size,
        size,
        image.ctypes.data_as(ct.POINTER(ct.c_ubyte)),
        256,
        ft.FT_PIXEL_MODE_GRAY,
        b"\0",
        None,
    )
    err = ft.FT_Outline_Get_Bitmap(ft.get_handle(), ct.byref(sub), ct.byref(dest))
    if err:
        raise ft.FT_Exception(err)
    return image


def segment(face, cp, gid, form, edition):
    _, boxes, spans = seams(face, gid, form)
    result = partition(boxes, spans, form[0] == "⿱")
    if not result:
        return ()
    left, right, middle = result
    parts = (left, right)
    ext = [bounds([boxes[i] for i in ix]) for ix in parts]
    if any(b[2] - b[0] < 130 or b[3] - b[1] < 130 for b in ext):
        return ()
    face.set_pixel_sizes(0, 96)
    face.load_glyph(gid, ft.FT_LOAD_NO_HINTING | ft.FT_LOAD_NO_BITMAP)
    outline = face.glyph.outline._FT_Outline
    views = [paint(outline, ix) for ix in parts]
    if np.any((views[0] >= 128) & (views[1] >= 128)):
        return ()
    pieces = []
    for i, view in enumerate(views):
        bg, _ = label(np.pad(view < 128, 1, constant_values=True))
        holes = int((np.bincount(bg.ravel())[2:] >= 6).sum())
        fg, _ = label(view >= 128, structure=np.ones((3, 3)))
        islands = int((np.bincount(fg.ravel())[1:] >= 6).sum())
        mask = np.asarray(Image.fromarray(view).resize((32, 32), Image.Resampling.BOX)) > 88
        ink = int.from_bytes(np.packbits(mask).tobytes(), "little")
        if not ink:
            return ()
        halo = int.from_bytes(np.packbits(maximum_filter(mask, 3)).tobytes(), "little")
        pieces.append(
            Piece(
                edition,
                cp,
                gid,
                form,
                i,
                middle,
                parts[i],
                ext[i],
                ext[1 - i],
                ink,
                halo,
                holes,
                islands,
            )
        )
    return pieces

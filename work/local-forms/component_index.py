"""Reusable regional component measurements. No candidate or holdout decisions are cached."""

from collections import defaultdict
from dataclasses import astuple
import hashlib
import json
import os
from pathlib import Path
import tempfile
import zlib

import freetype as ft
import PIL
import scipy
import uharfbuzz as hb
from local_drawing import WORK, PRIMARY, SECONDARY, LANG, Piece, build_bank, variable_path


def key_for(native):
    style, region = native.edition
    digest = hashlib.sha256()
    for path in (
        Path(__file__),
        WORK / "local-forms/local_drawing.py",
        WORK / "noto-regions/masters.py",
        WORK.parent / "tools/check_glyph_identity.py",
        variable_path(style, region),
    ):
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    digest.update(
        json.dumps(
            [
                style,
                region,
                LANG[region],
                PRIMARY,
                SECONDARY,
                ft.version(),
                hb.version_string(),
                PIL.__version__,
                scipy.__version__,
            ]
        ).encode()
    )
    return digest.hexdigest()


def indexed(cache, native, local, secondary, *, interlocking=False):
    """Keep the complete pool per face. Apply exclusions before finding witnesses."""
    cache.mkdir(parents=True, exist_ok=True)
    key = key_for(native)
    options = {}
    if interlocking:
        from segments import segment

        options["splitter"] = segment
        key += (
            "-" + hashlib.sha256(Path(__file__).with_name("segments.py").read_bytes()).hexdigest()
        )
    file = cache / ("-".join(native.edition) + "-" + key + ".z")
    if file.exists():
        try:
            payload = zlib.decompress(file.read_bytes())
            header, body = payload.split(b"\n", 1)
            if header.decode() != key + hashlib.sha256(body).hexdigest():
                raise ValueError("stale index")
            result = defaultdict(list)
            for row in json.loads(body):
                for j in (0, 6, 7, 8):
                    row[j] = tuple(row[j])
                piece = Piece(*row)
                if piece.edition != native.edition or piece.ids not in local[piece.cp]:
                    raise ValueError("wrong component source")
                result[piece.ids[0], piece.side, piece.ids[piece.side + 1]].append(piece)
            return result
        except (ValueError, KeyError, IndexError, TypeError, zlib.error):
            pass
    bank = build_bank(native, local, secondary, **options)
    body = json.dumps(
        [astuple(piece) for pieces in bank.values() for piece in pieces], separators=(",", ":")
    ).encode()
    data = (key + hashlib.sha256(body).hexdigest()).encode() + b"\n" + body
    with tempfile.TemporaryDirectory(dir=cache) as tmp:
        staged = Path(tmp) / "bank.z"
        staged.write_bytes(zlib.compress(data, level=3))
        os.replace(staged, file)
    return bank

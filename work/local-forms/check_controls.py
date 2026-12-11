"""Exercise the constructor on actual held-out glyphs and explicit wrong-edition controls."""

from collections import Counter
from dataclasses import replace
import argparse
import hashlib
from pathlib import Path
import numpy as np
from local_drawing import (
    WORK,
    REGIONS,
    STYLES,
    Native,
    read_targets,
    source_structures,
    build_bank,
    corroborated,
    choose,
    at,
    factor,
    shape,
    LANG,
)
import sys

sys.path.insert(0, str(WORK / "hk-growth"))
from evidence import bitmap
from chart import normalized
from assess_release import counter_signature, distance, write_rows
from screen import trial
import freetype as ft


def run(style, region, inputs, out):
    native = Native(style, region)
    local, _, secondary = source_structures(inputs)
    targets = {(f[0], i, c) for f in read_targets().values() for i, c in enumerate(f[1:])}

    def usable(fs):
        if len(fs) != 1:
            return False
        form = next(iter(fs))
        return len(form) == 3 and all((form[0], i, c) in targets for i, c in enumerate(form[1:]))

    eligible = [
        (cp, next(iter(fs)))
        for cp, fs in local[region].items()
        if usable(fs) and cp in native.cmap and next(iter(fs)) in secondary.get(cp, ())
    ]
    eligible.sort(key=lambda item: hashlib.sha256(str(item[0]).encode()).digest())
    # Exclude every control from both the source and corroborating host pool.
    controls = dict(eligible[:250])
    sources = {cp: fs for cp, fs in local[region].items() if cp not in controls}
    roles = {(f[0], i, c) for f in controls.values() for i, c in enumerate(f[1:])}
    bank = corroborated(build_bank(native, sources, secondary, roles))
    rows = []
    glyphs = {}
    wrong_tests = 0
    for cp, form in controls.items():
        status, data = choose(native, form, bank, cp)
        row = dict(
            target=f"U+{cp:X}",
            structure=form,
            status=status,
            enclosures_equal="",
            ink_distance_px="",
            pass_identity_screen="",
        )
        if data:
            p, p2, q, q2, pair = data
            assert not {p.cp, p2.cp, q.cp, q2.cp} & controls.keys()
            # Re-label the very same donor as another region/style/position. Even an
            # outline-identical substitute must not pass solely on visual identity.
            for invalid in (
                replace(p, edition=(style, "KX")),
                replace(p, edition=("Kai", region)),
                replace(p, side=1),
            ):
                try:
                    native.assemble(invalid, q)
                except ValueError:
                    wrong_tests += 1
                else:
                    raise AssertionError("Unsupported donor was accepted")
            glyphs[cp] = at(pair, factor(native.font, 400))
        rows.append(row)
    if glyphs:
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "control.ttf"
            trial(path, glyphs)
            face = ft.Face(str(path))
            for row in rows:
                cp = int(row["target"][2:], 16)
                if cp not in glyphs:
                    continue
                expected = normalized(bitmap(native.ft, shape(native.hb, cp, LANG[region]), True))
                actual = normalized(bitmap(face, cp))
                score = distance(actual, expected)
                same = counter_signature(actual) == counter_signature(expected)
                row.update(
                    enclosures_equal=same,
                    ink_distance_px=round(score, 3),
                    pass_identity_screen=bool(same and score <= 1.6),
                )
    write_rows(out, rows)
    print(
        "Held out",
        style,
        region,
        len(controls),
        "reconstructed",
        len(glyphs),
        "matched",
        sum(r["pass_identity_screen"] is True for r in rows),
        "negative checks",
        wrong_tests,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("style", choices=STYLES)
    p.add_argument("region", choices=REGIONS)
    for n in ("inputs", "out"):
        p.add_argument(n, type=Path)
    run(**vars(p.parse_args()))

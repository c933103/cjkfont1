"""Exercise the constructor on actual held-out glyphs and explicit wrong-edition controls."""

from dataclasses import replace
from contrast import alternatives, compare
import argparse
import hashlib
from pathlib import Path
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


def eligible_controls(native, local, secondary):
    region = native.edition[1]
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
    return eligible


def run(style, region, inputs, out, cache=None, *, challenge=False, prepared=None):
    if prepared is None:
        native = Native(style, region)
        local, _, secondary = source_structures(inputs)
    else:
        native, (local, _, secondary) = prepared
    eligible = eligible_controls(native, local, secondary)
    if challenge:
        # A fresh sample of same-codepoint variants. No reference geometry is
        # visible to the constructor. Exclude the original 250 from this test.

        controls = {}
        for cp, form in eligible[250:]:
            if alternatives(native, cp):
                controls[cp] = form
                if len(controls) == 750:
                    break
    else:
        controls = dict(eligible[:250])
    excluded = set(controls)
    withheld = {shape(native.hb, cp, LANG[region]) for cp in controls}
    roles = {(f[0], i, c) for f in controls.values() for i, c in enumerate(f[1:])}
    if cache is None:
        pool = build_bank(native, local[region], secondary, roles)
    else:
        from component_index import indexed

        pool = indexed(cache, native, local[region], secondary)
    # Exclude glyph aliases as well as the codepoints in the holdout.
    excluded.update(p.cp for role in roles for p in pool.get(role, ()) if p.gid in withheld)
    bank = corroborated(pool, excluded, roles)
    donors = {}
    rows = []
    glyphs = {}
    wrong_tests = 0
    actual_substitutions = 0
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
            assert not {p.cp, p2.cp, q.cp, q2.cp} & excluded
            donors[cp] = (p, p2, q, q2)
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
            # Keep the original metadata and insert a genuine alternate GID.
            for side, donor in enumerate((p, q)):
                for rival in alternatives(native, donor.cp):
                    swap = [p, q]
                    swap[side] = replace(donor, gid=rival)
                    try:
                        native.assemble(*swap)
                    except ValueError as exc:
                        if "destination shaping" not in str(exc):
                            raise
                        actual_substitutions += 1
                    else:
                        raise AssertionError("An actual localized substitution escaped detection")
            glyphs[cp] = at(pair, factor(native.font, 400))
        rows.append(row)
    detail = out.with_suffix(".contrast.tsv")
    if not glyphs and (cache is not None or challenge):
        detail.write_text("target\tstructure\tlegacy_pass\thosts\tregional_test\ttopology\n")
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
            if cache is not None or challenge:

                records = compare(rows, donors, face, native)
                if records:
                    write_rows(detail, records)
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
        "alternate GIDs rejected",
        actual_substitutions,
    )
    return actual_substitutions


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("style", choices=STYLES)
    p.add_argument("region", choices=REGIONS)
    for n in ("inputs", "out"):
        p.add_argument(n, type=Path)
    p.add_argument("--cache", type=Path)
    p.add_argument("--challenge", action="store_true")
    run(**vars(p.parse_args()))

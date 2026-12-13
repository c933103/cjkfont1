"""Run blind controls, source replay and discovery together, without publishing a font."""

import argparse
import gc
from pathlib import Path
from tempfile import TemporaryDirectory

from check_controls import run as controls
from local_drawing import Native, REGIONS, STYLES, WORK, source_structures, run as construct
from plan_coverage import scan
from export import read, check_trial
from fontTools.ttLib import TTFont
from assess_release import write_rows
from collections import Counter


def verify_release(folder, trial, name):
    # The reference file is part of the checksummed published archive.
    # A future candidate list can be larger than this historical one.
    source = {r["target"]: r for r in read(trial / (name + ".tsv"))}
    for old in read(folder / (name + ".tsv")):
        if source.get(old["target"]) != old:
            raise ValueError(f"Recipe drift in {name} {old['target']}")
    wanted = {int(r["target"][2:], 16) for r in read(folder / (name + "-sources.tsv"))}
    pairs = {}
    for path in trial.glob("*.ttf"):
        with TTFont(path) as font:
            axis = font["fvar"].axes[0]
            layers = [
                font.getGlyphSet(location={"wght": w}) for w in (axis.minValue, axis.maxValue)
            ]
            for cp, gn in font.getBestCmap().items():
                if cp in wanted:
                    glyphs = []
                    for layer in layers:
                        glyph, dx = layer[gn]._getGlyphAndOffset()
                        if dx:
                            raise ValueError("Unexpected offset in trial")
                        glyphs.append(glyph)
                    pairs[cp] = glyphs
    checked = set()
    for path in (folder / "Variable-TTF").rglob("*.ttf"):
        with TTFont(path) as font:
            codes = set(font.getBestCmap())
            if checked & codes:
                raise ValueError("Duplicate variable part")
            checked.update(codes)
        check_trial(path, pairs)
    if checked != wanted or pairs.keys() != wanted:
        raise ValueError(f"Incomplete variable outlines for {name}")


def run(style, inputs, archive, out, cache, ranges):
    structures = source_structures(inputs)
    for region in REGIONS:
        name = f"{style}-{region}"
        native = Native(style, region)
        dest = out / name
        dest.mkdir(parents=True, exist_ok=True)
        prepared = (native, structures)
        # No target or alternate is inspected during candidate selection.
        rows = []
        for cohort in ("control", "challenge"):
            path = dest / (cohort + ".tsv")
            rejected = controls(
                style,
                region,
                inputs,
                path,
                cache,
                challenge=cohort == "challenge",
                prepared=prepared,
            )
            records = read(path.with_suffix(".contrast.tsv"))
            counts = Counter(r["regional_test"] for r in records)
            rows.append(
                dict(
                    edition=name,
                    cohort=cohort,
                    withheld=len(read(path)),
                    assembled=len(records),
                    old_pass=sum(r["legacy_pass"] == "True" for r in records),
                    local=counts["local preference"],
                    opposite=counts["other preference"],
                    ambiguous=counts["ambiguous"],
                    shared=counts["shared"],
                    indistinguishable=counts["indistinguishable"],
                    wrong_gids_blocked=rejected,
                )
            )
        write_rows(dest / "tests.tsv", rows)
        if (dest / "control.tsv").read_bytes() != (archive / name / "control.tsv").read_bytes():
            raise ValueError(f"Original blind controls changed for {name}")
        with TemporaryDirectory() as tmp:
            construct(style, region, inputs, Path(tmp), cache, prepared=prepared)
            verify_release(archive / name, Path(tmp), name)
        scan(native, dest, cache, ranges, structures)
        native.coordinates.cache_clear()
        native.font.close()
        del prepared, native
        gc.collect()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("style", choices=STYLES)
    for field in ("inputs", "archive", "out", "cache"):
        parser.add_argument(field, type=Path)
    parser.add_argument("--ranges", type=Path, default=WORK / "coverage/han-18-ranges.txt")
    run(**vars(parser.parse_args()))

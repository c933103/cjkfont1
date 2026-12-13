"""Compare isolated components only after freezing every drawing and its evidence."""

from pathlib import Path
import sys
import numpy as np
from PIL import Image
from charts_test import read, write
from local_drawing import Native, LANG, shape, WORK
from contrast import render
from segments import paint, segment

sys.path.insert(0, str(WORK / "nested-forms"))
from families import apply


def unit(face, gid, indices):
    render(face, gid, 256)
    raw = paint(face.glyph.outline._FT_Outline, indices, 256, (0, 31))
    y, x = np.where(raw >= 128)
    if not len(y):
        raise ValueError("empty component")
    cut = raw[y.min() : y.max() + 1, x.min() : x.max() + 1]
    return np.asarray(Image.fromarray(cut).resize((96, 96), Image.Resampling.BOX)) >= 128


def donor(native, recipe, i):
    prefix = f"source{i+1}"
    return unit(
        native.ft,
        int(recipe[prefix + "_gid"]),
        tuple(map(int, recipe[prefix + "_indices"].split(","))),
    )


def key(path):
    return {r["target"]: r for r in read(path)}


def run(studies, destination):
    records = []
    for path in sorted(studies.glob("*/after.tsv")):
        folder = path.parent
        native = Native(*folder.name.split("-"))
        old, new = key(folder / "before.tsv"), key(path)
        decisions = key(folder / "control-choices.tsv")
        for target, row in new.items():
            cp = int(target[2:], 16)
            form = row["structure"]
            i = int(decisions[target]["side"])
            gid = shape(native.hb, cp, LANG[native.edition[1]])
            groups = segment(native.ft, cp, gid, form, native.edition)
            record = dict(
                edition=folder.name,
                target=target,
                component=form[i + 1],
                position=i,
                before="-",
                after="-",
                result="unavailable",
            )
            if groups:
                pool = {(form[0], j, c): [groups[j]] for j, c in enumerate(form[1:])}
                apply(native, pool)
                slot = pool[form[0], i, form[i + 1]]
                if slot:
                    reference = unit(native.ft, gid, slot[0].contours)

                    def error(recipe):
                        a = donor(native, recipe, i)
                        return int((a ^ reference).sum())

                    x, y = error(old[target]), error(row)
                    record.update(
                        before=x,
                        after=y,
                        result="closer" if y < x else "farther" if y > x else "equal",
                    )
            records.append(record)
        native.font.close()
    write(destination / "component-tests.tsv", records)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

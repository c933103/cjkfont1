"""Fix the chart figure before comparing two drawings of the same target."""

from pathlib import Path
import sys, sqlite3, zlib
from collections import defaultdict
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "treatment"))
from charts_test import read, write, source_region, verdict, features, index


def run(fit, extra, study, inputs, db, out):
    targets = {
        int(r["target"][2:], 16) for file in study.glob("*/recipes.tsv") for r in read(file)
    }
    index(inputs, db, targets)
    ref = defaultdict(list)
    with sqlite3.connect(db) as con:
        for cp, src, title, page, blob in con.execute(
            "select * from reference order by cp,label,chart,page"
        ):
            if cp in targets:
                ref[cp].append(
                    (
                        src,
                        title,
                        page,
                        np.frombuffer(zlib.decompress(blob), dtype="uint8").reshape(88, 88),
                    )
                )
    data = []
    for file in sorted(study.glob("*/recipes.tsv")):
        ed = file.parent.name
        region = ed.split("-")[1]
        rows = {int(r["target"][2:], 16): r for r in read(file)}
        new = features(file.parent.glob("*.ttf"), True, rows.keys())
        old = {}
        for label, root in [("fit", fit), ("neighbour", extra)]:
            wanted = {cp for cp, r in rows.items() if r["base"] == label}
            old.update(features((root / ed).glob("*.ttf"), True, wanted))
        if new.keys() != old.keys() or rows.keys() != new.keys():
            raise ValueError("Mismatched draws")
        for cp, r in rows.items():
            local = [v for v in ref[cp] if source_region(v[0]) == region]
            src, title, page, image = (local or ref[cp] or [("-", "-", "-", None)])[0]
            a, x = verdict(old[cp], image)
            b, y = verdict(new[cp], image)
            data.append(
                dict(
                    edition=ed,
                    target=r["target"],
                    reference="local" if local else "identity" if image is not None else "none",
                    label=src,
                    chart=title,
                    page=page,
                    before=a,
                    after=b,
                    old_distance=x,
                    new_distance=y,
                )
            )
    write(out, data)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

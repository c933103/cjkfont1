"""Screen the final assembled outlines against the witness, and measure held-out Noto controls."""

import argparse, csv
from pathlib import Path
from tempfile import TemporaryDirectory

from fontTools.ttLib import TTFont
from select_serif import bitmap, SIZE
from serif import drawings, standalone
import freetype
import numpy as np
from scipy.ndimage import maximum_filter


def score(a, b):
    aa, bb = a > 75, b > 75

    def measure(p, q):
        return min(
            np.count_nonzero(p & maximum_filter(q, 3)) / p.sum(),
            np.count_nonzero(q & maximum_filter(p, 3)) / q.sum(),
        )

    # Check the full drawing and both halves separately so a large correct
    # component cannot compensate for a bad small one.
    cut = int(SIZE * 0.41)
    return [measure(aa, bb), measure(aa[:, :cut], bb[:, :cut]), measure(aa[:, cut:], bb[:, cut:])]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("source", "reference", "candidates", "controls", "out", "control_out"):
        p.add_argument(key, type=Path)
    a = p.parse_args()
    donor = TTFont(a.source, fontNumber=4)
    reference = freetype.Face(str(a.reference))
    reference.set_pixel_sizes(0, SIZE)
    original = freetype.Face(str(a.source), index=4)
    original.set_pixel_sizes(0, SIZE)
    for path, out, control in [(a.candidates, a.out, False), (a.controls, a.control_out, True)]:
        rows = list(drawings(donor, path))
        with TemporaryDirectory() as tmp:
            font = Path(tmp) / "proof.otf"
            standalone(font, "CJKFont1 HK Validation", {cp: g for cp, g, r in rows}, donor)
            rendered = freetype.Face(str(font))
            rendered.set_pixel_sizes(0, SIZE)
            accepted = []
            for cp, g, row in rows:
                img = bitmap(rendered, cp)
                scores = score(img, bitmap(reference, cp))
                if min(scores) < 0.80 or scores[0] < 0.86:
                    continue
                row["whole_match"] = f"{scores[0]:.4f}"
                if control:
                    row["held_out_noto_match"] = f"{score(img,bitmap(original,cp))[0]:.4f}"
                accepted.append(row)
            with out.open("w") as f:
                writer = csv.DictWriter(f, delimiter="\t", fieldnames=list(accepted[0]))
                writer.writeheader()
                writer.writerows(accepted)
            print(path.name, "whole contours", len(rows), "accepted", len(accepted), flush=True)


if __name__ == "__main__":
    main()

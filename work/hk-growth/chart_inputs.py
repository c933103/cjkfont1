"""Index Unicode chart cells for measurement. No chart outlines are used as font artwork."""

from pathlib import Path
import sqlite3, sys, zlib
import numpy as np
from PIL import Image
import pymupdf
from chart import source_cells
from evidence import N, ASC


class ChartReference:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.entries = {
            cp: (src, chart, page)
            for cp, src, chart, page in self.db.execute("SELECT cp,source,chart,page FROM forms")
        }

    def image(self, cp):
        raw = self.db.execute("SELECT image FROM forms WHERE cp=?", (cp,)).fetchone()[0]
        return np.frombuffer(zlib.decompress(raw), dtype=np.uint8).reshape(N, N)


def index(inputs, out):
    db = sqlite3.connect(out)
    db.execute(
        "CREATE TABLE IF NOT EXISTS forms (cp INTEGER PRIMARY KEY,source TEXT,chart TEXT,page INTEGER,image BLOB)"
    )
    for file in sorted(inputs.glob("U*.pdf")):
        with pymupdf.open(file) as doc:
            for page in doc:
                cells = list(source_cells(page))
                if not cells:
                    continue
                group = {}
                for cp, source, box in cells:
                    prefer = next(
                        (
                            i
                            for i, s in enumerate(("H-", "T", "G", "J", "K", "V"))
                            if source.startswith(s)
                        ),
                        6,
                    )
                    if cp not in group or prefer < group[cp][0]:
                        group[cp] = (prefer, source, box)
                pm = page.get_pixmap(
                    matrix=pymupdf.Matrix(4.5, 4.5), colorspace=pymupdf.csGRAY, alpha=False
                )
                sheet = Image.frombytes("L", (pm.width, pm.height), pm.samples)
                for cp, (_, source, box) in group.items():
                    em = (box[2] - box[0]) / 1.06
                    x = box[0] + 0.03 * em
                    y = box[1] + 0.94 * em
                    b = (x, y - ASC * em / N, x + em, y + (N - ASC) * em / N)
                    crop = sheet.crop(tuple(round(t * 4.5) for t in b)).resize(
                        (N, N), Image.Resampling.BOX
                    )
                    im = 255 - np.asarray(crop)
                    if im.max() > 160:
                        db.execute(
                            "INSERT OR REPLACE INTO forms VALUES(?,?,?,?,?)",
                            (
                                cp,
                                source,
                                file.stem,
                                page.number + 1,
                                zlib.compress(im.tobytes(), 1),
                            ),
                        )
            db.commit()
            print(file.stem, flush=True)


if __name__ == "__main__":
    index(*map(Path, sys.argv[1:]))

"""Run the existing Unicode figure check on every additional mapping."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "nested"))
from charts import tsv, index, compare

if __name__ == "__main__":
    root, inputs, db, out = map(Path, sys.argv[1:])
    targets = {int(r["target"][2:], 16) for path in root.glob("*/recipes.tsv") for r in tsv(path)}
    index(inputs, db, targets)
    compare(root, db, out, include=lambda r: True)

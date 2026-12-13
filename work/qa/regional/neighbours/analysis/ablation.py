"""Replay the placement search without the host partition checks for comparison."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import expand

if __name__ == "__main__":
    expand.guard = lambda native, pool, rules: pool
    expand.run(*map(Path, sys.argv[1:]))

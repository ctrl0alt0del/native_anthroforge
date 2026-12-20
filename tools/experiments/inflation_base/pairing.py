"""Pair existing clipped torso footprints with untouched primary reference components."""
import sys
from pathlib import Path

import numpy as np


def pair(root):
    out = root / "transfer"
    out.mkdir(exist_ok=True)
    for file in sorted((root / "input").glob("*.npz")):
        target = root / "original" / file.name
        if target.exists():
            with np.load(file) as foot, np.load(target) as raw:
                carried = {k: foot[k] for k in ("a", "f", "v", "t", "checkpoint")}
                np.savez(out / file.name, p=raw["p"], g=raw["g"], parts=raw["parts"], **carried)


if __name__ == "__main__":
    pair(Path(sys.argv[1]))

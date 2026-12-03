"""Find complete interacting material supports for a tissue-only edit."""

from typing import Any

import numpy as np


def changed(guide: Any, rows: Any, arrays: Any, previous: Any) -> Any:
    dirty = np.zeros(guide.counts[0], dtype=bool)
    current = {row.key: (row.signature, arrays[f"indices{i}"]) for i, row in enumerate(rows)}
    for key in previous.keys() | current.keys():
        old, new = previous.get(key), current.get(key)
        if old is not None and new is not None and old[0] == new[0]:
            continue
        if old is not None:
            dirty[old[1]] = True
        if new is not None:
            dirty[new[1]] = True
    return connected(guide.array(3), dirty, [value[1] for value in current.values()])


def connected(faces: Any, dirty: Any, supports: Any) -> Any:
    while dirty.any():
        boundary = dirty.copy()
        boundary[faces[dirty[faces].any(axis=1)]] = True
        additions = [ids for ids in supports if boundary[ids].any() and not dirty[ids].all()]
        if not additions:
            break
        for ids in additions:
            dirty[ids] = True
    return dirty

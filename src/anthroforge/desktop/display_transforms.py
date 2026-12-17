"""Native query transforms retained only for the currently displayed frames."""

import numpy as np

from anthroforge.native.scene import geometry_matrix


def key(row):
    return tuple(row["matrix"]), tuple(row["geometry_offset"])


class DisplayTransforms:
    def __init__(self):
        self.values = {}
        self.batches = {}

    def retain(self, rows):
        current = {key(row) for row in rows}
        self.values = {k: v for k, v in self.values.items() if k in current}

    def batch(self, name, engine, rows):
        signature = tuple((row["handle"], key(row)) for row in rows)
        previous = self.batches.get(name)
        if previous is None or previous[0] != signature:
            handles = np.array([row["handle"] for row in rows], dtype=np.uint64)
            values = np.ascontiguousarray([self.matrix(engine, row) for row in rows], np.float64)
            self.batches[name] = signature, handles, values
        return self.batches[name][1:]

    def matrix(self, engine, row):
        identity = key(row)
        if identity not in self.values:
            self.values[identity] = geometry_matrix(engine, *identity)
        return self.values[identity]

"""Entry point for an isolated, cancellable guide geometry computation."""

import sys
from pathlib import Path


def correct(data, library):
    import scipy.sparse as sp
    from harmonic_runtime.bump import Bump
    from harmonic_runtime.contacts import Contacts
    from harmonic_runtime.correction import solve
    from harmonic_runtime.patch import adjacency
    from harmonic_runtime.quality import redistribute

    adj = adjacency(data["x"], data["f"])
    lap = sp.diags(adj.sum(1).A1) - adj
    contact = Contacts(data)
    x = solve(Bump(data, library), data, contact, adj, lap, data["prediction"])
    return {"vertices": redistribute(x, data, contact, adj, lap)}


def main(operation, folder, library):
    import numpy as np
    import warp as wp
    from harmonic_runtime.binding import capture

    wp.init()
    wp.set_device("cuda:0")
    with np.load(folder / "input.npz", allow_pickle=False) as data:
        result = capture(data) if operation == "capture" else correct(data, library)
    np.savez(folder / "output.npz", **result)


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    sys.path[:0] = [str(root.parent), str(root / "packages")]
    main(sys.argv[1], Path(sys.argv[2]), sys.argv[3])

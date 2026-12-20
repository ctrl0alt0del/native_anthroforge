"""How much does a byte of construction detail per vertex buy at neutral shape?"""
import sys
from pathlib import Path

import numpy as np
from preset_bank import Score, bank, best
from preset_geometry import PRIMARY
from preset_study import geometry, read_case
from study import write_table


def pack(values):
    low, high = values.min(), values.max()
    step = (high-low)/255
    if step == 0:
        return low, step, np.zeros(len(values), dtype=np.uint8)
    return low, step, np.rint((values-low)/step).astype(np.uint8)


def unpack(low, step, codes):
    return low+step*codes.astype(float)


def reconstructed(height, baseline):
    detail = unpack(*pack(height-baseline))
    return np.maximum(baseline+detail, height.min())


def compare(key, fit, mesh, score, winner):
    h = fit['thickness']
    fraction = winner.rmse / np.linalg.norm(score.norm*h)
    for kind, baseline in [('residual', winner.height), ('direct', 0.)]:
        height = reconstructed(h, baseline)
        quality = geometry(mesh, fit, height)
        yield dict(case=key, signal=kind, relative_rmse=round(fraction, 5),
                   max_error=round(np.max(abs(height-h)), 6), **quality)


def details(root):
    for key in PRIMARY:
        fit, mesh = read_case(root, key)
        score = Score(fit)
        pool, _, _ = bank(score, 32)
        yield from compare(key, fit, mesh, score, best(pool))


if __name__ == '__main__':
    root, output = map(Path, sys.argv[1:])
    output.mkdir(exist_ok=True, parents=True)
    write_table(output/'preset-detail.csv', list(details(root)))

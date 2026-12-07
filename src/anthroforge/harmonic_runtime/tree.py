import numpy as np


def spread(vals):
    n = vals.astype(np.uint64) & 1023
    n = (n | (n << 16)) & 0x030000FF
    n = (n | (n << 8)) & 0x0300F00F
    n = (n | (n << 4)) & 0x030C30C3
    return (n | (n << 2)) & 0x09249249


def morton(p):
    scale = np.maximum(np.ptp(p, axis=0), 1e-16)
    v = np.rint((p - p.min(axis=0)) * 1023 / scale).astype(np.uint32)
    return spread(v[:, 0]) | (spread(v[:, 1]) << 1) | (spread(v[:, 2]) << 2)


def levels(data, leaves, operation, fill):
    padded = np.full((8 * leaves, 3), fill)
    padded[: len(data)] = data
    heap = np.full((2 * leaves, 3), fill)
    heap[leaves:] = operation.reduce(padded.reshape(-1, 8, 3), axis=1)
    size = leaves
    while size > 1:
        heap[size // 2 : size] = operation(heap[size : 2 * size : 2], heap[size + 1 : 2 * size : 2])
        size //= 2
    return heap

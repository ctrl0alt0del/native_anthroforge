"""Lift accepted direction samples through the same base triangles as the shell."""

import numpy as np

from anthroforge.native.skin_guides import Guides

from . import membrane_directions, membrane_field, membrane_geometry


def capture(doc, resources, item, base, rest, frame, cancel):
    source = doc.object(item.source)
    if source.result.status != "ready" or item.rest_result.status != "ready":
        raise ValueError("Membrane direction guidance is outdated.")
    if source.attachments and source.attachments.enabled and not source.arrows:
        from . import membrane_attachments
        return membrane_attachments.capture(source, base, rest, frame)
    membrane_field.require_arrows(source)
    source = membrane_geometry.current(doc, resources, source, cancel)
    guide, sheet = membrane_field.sheet(doc, resources, source, base, cancel)
    paths = membrane_field.samples(guide, source, cancel)
    lifted = [lift(sheet, rest, frame, p if u[0] < u[-1] else p[::-1], cancel) for p, u in paths]
    samples = np.vstack([flow_samples(row) for row in lifted])
    return Guides(samples, np.vstack(lifted), np.r_[0, np.cumsum(list(map(len, lifted)))])


def lift(sheet, rest, frame, points, cancel):
    placed, corners, weights = membrane_directions.projected(sheet, points, cancel)
    if np.linalg.norm(placed-points, axis=1).max() > 1e-6:
        raise ValueError("Repair direction guidance on the changed sheet.")
    local = np.einsum("ijk,ij->ik", rest.array(0)[corners], weights)
    matrix = np.asarray(frame).reshape(4, 4)
    return local @ matrix[:3, :3].T + matrix[:3, 3]


def flow_samples(xyz):
    delta = np.diff(xyz, axis=0)
    length = np.linalg.norm(delta, axis=1)
    mid = (xyz[1:] + xyz[:-1]) / 2
    if (length <= 1e-12).any():
        raise ValueError("A direction segment collapsed on the shell.")
    return np.column_stack((mid, delta/length[:, None], np.zeros((len(mid), 4))))

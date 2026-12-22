"""Intersection-aware decimation and an independent refit against its working surface."""

import igl
import numpy as np

from anthroforge.application.mesh_fit import intake
from anthroforge.core.bone_resolution import face_target
from anthroforge.native import bone_mesh

from .quality import compare, crossings, volume


def guarded(engine, target, percent, smooth):
    p, g = target
    raw = intake.triangles(engine, p/1000., g)
    source, info = bone_mesh.surface(raw, len(g), smooth)
    if not info.closed_manifold or info.pieces != 1:
        raise ValueError('Expected a single closed manifold')
    count = face_target(len(p), len(g), percent)
    v, f, _, _ = igl.qslim(source.array(0)*1000., source.array(3), count, True)
    if not len(f) or not np.isfinite(v).all():
        raise ValueError('QSlim produced no usable surface')
    report = bone_mesh.check(intake.triangles(engine, v/1000., f))
    return (v, f), report.closed_manifold


def topology(points, faces):
    return (igl.facet_components(faces)[0], len(points)-len(igl.edges(faces))+len(faces))


def shape_metrics(original, working, closed):
    dist = compare(original, working, 20000).max(axis=0)
    drift = volume(*working)/volume(*original)-1
    return dict(faces=len(working[1]), closed=closed, same_topology_counts=(
        topology(*original) == topology(*working)), self_pairs=crossings(*working),
        volume_change_pct=round(100*drift, 4), surface_p95=round(dist[2], 4),
        surface_p99=round(dist[3], 4), sample_max=round(dist[4], 4))


def screen(row):
    return (row['closed'] and row['same_topology_counts'] and row['self_pairs'] == 0
            and row['surface_p95'] <= .5 and row['surface_p99'] <= 1.
            and abs(row['volume_change_pct']) <= 2.)

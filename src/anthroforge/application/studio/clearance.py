"""Construction-time repair on fixed projection rays. Always recheck the native result."""
import igl
import numpy as np
from scipy.spatial import cKDTree

from .. import guide_overlap, outer_guide, skin_avbd_capture
from . import audit, calibration, geometry, quality


def contacts(solid, bone, key):
    v, f, _ = outer_guide.bone_surface(bone)
    lo, hi = np.array(solid.bounding_box()).reshape(2, 3)
    if np.any(np.minimum(hi, v.max(0)) <= np.maximum(lo, v.min(0))):
        return None
    other = guide_overlap.closed_solid(v, f, key)
    tolerance = np.linalg.norm(np.ptp(v, axis=0))*1e-8
    if not guide_overlap.intersection_volume(solid, other, tolerance, 'Tissue', key):
        return None
    return (solid ^ other).to_mesh64().vert_properties[:, :3].copy()*1000.


def lift(fit, points):
    b, f, rays = fit['b'], fit['f'], fit['direction']
    _, ids, closest = igl.point_mesh_squared_distance(points, b, f)
    corners = f[ids]
    offset = np.einsum('ij,ij->i', points-closest, rays[corners].mean(1))
    delta = np.zeros(len(b))
    np.maximum.at(delta, corners, np.maximum(.15, offset[:, None]+.15))
    # Extend to nearby vertices with a compact, smooth envelope.
    tree = cKDTree(b)
    for i in np.flatnonzero(delta).tolist():
        near = tree.query_ball_point(b[i], max(6, delta[i]*3))
        r = np.linalg.norm(b[near]-b[i], axis=1)/max(6, delta[i]*3)
        delta[near] = np.maximum(delta[near], delta[i]*(1-r*r)**2)
    return delta


def correction(fit, heights, bones, cancel):
    _, shell = geometry.checked_surface(fit, heights)
    solid = guide_overlap.closed_solid(shell[0]/1000, shell[1], 'Tissue')
    delta = np.zeros(len(heights))
    for key, bone in bones:
        calibration.check(cancel)
        points = contacts(solid, bone, key)
        if points is not None:
            delta = np.maximum(delta, lift(fit, points))
    return delta


def repair(stage, state, data, cancel):
    support = state['preview'].surface.support_layer
    bones = [(skin_avbd_capture.identity(b.identity), b) for b in audit.earlier(stage, support)]
    fit = state['fit']
    original = np.asarray(data['neutral'].thickness)*1000
    moved = np.zeros(len(original))
    for _ in range(10):
        heights = np.maximum(.1, original-moved)
        delta = correction(fit, heights, bones, cancel)
        if not delta.any():
            return repaired(state, data, fit, heights, moved)
        moved += delta
        fit = dict(fit, b=fit['b']+delta[:, None]*fit['direction'])
    raise ValueError('Could not clear earlier SCPs. Adjust placement or elevation.')


def repaired(state, data, fit, heights, moved):
    from dataclasses import replace

    _, shell = geometry.checked_surface(fit, heights)
    error = quality.compare(state['reference'], shell)
    placement = calibration.membrane_elevation.encode(state['binding'], fit['a']/1000, fit['f'],
                                                      (fit['b']-fit['a'])/1000, fit['direction'])
    neutral = replace(data['neutral'], thickness=tuple((heights/1000).tolist()))
    return dict(data, placement=placement, neutral=neutral, shell=shell, error=error,
                p95=float(error[:, 2].max()), clearance_mm=float(moved.max()))

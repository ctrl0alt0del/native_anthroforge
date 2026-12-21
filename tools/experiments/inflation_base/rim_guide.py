"""Replay one experimental tissue through the application's native guide path."""
import sys
from functools import partial
from pathlib import Path

import igl
import numpy as np
from capture import private
from chart import norm
from falloff import DELTOID, Profiles, load
from scipy.spatial import cKDTree
from six_batch import FIRST, inspect
from study import write_table

from anthroforge.application import guide_audit, guide_contributions, outer_guide
from anthroforge.core.guide_clearance import Lengths
from anthroforge.core.tissue_settings import TissueInflation
from anthroforge.native import construction, guide_displacement, tissue_shapes


def indexed_support(vertices, faces, a, f):
    # Full guide triangles can be extremely thin near a Boolean seam. Verify
    # their indices directly before relying on centroid proximity.
    gaps, ids = cKDTree(vertices).query(a)
    if gaps.max() > 1e-10 or len(np.unique(ids)) != len(a):
        return None
    lookup = {tuple(row): i for i, row in enumerate(faces)}
    mapped = [lookup.get(tuple(row)) for row in ids[f]]
    if None not in mapped:
        return np.unique(mapped)
    return None


def support(guide, a, f):
    vertices, faces = guide.array(0)*1000, guide.array(3)
    exact = indexed_support(vertices, faces, a, f)
    if exact is not None:
        return exact
    distance, ids, _ = igl.point_mesh_squared_distance(a[f].mean(axis=1), vertices, faces)
    if distance.max() > 1e-12:
        raise ValueError('Footprint is not on this checkpoint')
    triangles = faces[np.unique(ids)]
    error = igl.point_mesh_squared_distance(a, vertices, triangles)[0]
    if error.max() > 1e-12:
        raise ValueError('Missing material support')
    return np.unique(ids)


def contribution(engine, fit, c, ids, key):
    b, a, f = fit['b'], fit['a'], fit['f']
    face = engine.create_mesh(b/1000, f.ravel(), np.arange(0, f.size+1, 3))
    tissue = tissue_shapes.normal(face, TissueInflation(), np.ones(len(a)))
    mesh = construction.deformed(tissue, np.vstack((c, b))/1000, 0)
    samples = np.vstack((a, a))/1000
    return guide_contributions.Contribution(key, key, key, mesh, samples, ids)


def before_clearance(guide, proposal, audit):
    try:
        audit(construction.deformed(guide, proposal, 0))
    except ValueError as error:
        return str(error)
    return 'pass'


class Replay:
    def __init__(self, session, fit, capture, checkpoint=2, resources=None):
        self.engine, doc = session.engine, session.document
        resources = resources if resources is not None else session.resources
        layer = doc.guiding_surface.layer(inspect(session)[checkpoint]['id'])
        self.guide = resources.meshes[layer.stage.asset].mesh
        np.testing.assert_array_equal(self.guide.array(0)*1000, capture['v'])
        np.testing.assert_array_equal(self.guide.array(3), capture['t'])
        bones, frame = outer_guide.skeleton(self.engine, doc, resources, 0, layer.sources)
        lengths = Lengths.from_extent(frame[3])
        self.lengths = outer_guide.margin(layer, lengths)
        self.audit = partial(guide_audit.run, self.engine, bones=bones, frame=frame,
                             clearance=lengths.clearance, cancel=0)
        self.ids = support(self.guide, fit['a'], fit['f'])
        self.fit = fit
        self.key = f'g{checkpoint}-study'

    def measure(self, top):
        row = contribution(self.engine, self.fit, top, self.ids, self.key)
        delta, mask, _ = outer_guide.compose(self.guide, [row], {}, self.lengths, 0)
        proposal = self.guide.array(0) + delta
        audit = partial(self.audit, tissues=[row])
        first = before_clearance(self.guide, proposal, audit)
        xyz = proposal.copy()
        guide_displacement.correct(self.guide, [row.mesh], mask, self.lengths, xyz, 0)
        final, receipt = outer_guide.checked(self.guide, [row], xyz, mask, self.lengths, 0, audit)
        points = final.array(0).copy()
        quality = self.report(proposal, points, receipt)
        return dict(before=first, **quality), points*1000, proposal*1000

    def report(self, proposal, final, receipt):
        tissue = receipt['tissues'][self.key]
        support_ids = np.unique(self.guide.array(3)[self.ids])
        moved = norm(final - self.guide.array(0)) > 1e-8
        outside = np.setdiff1d(np.flatnonzero(moved), support_ids)
        adjusted = norm(final-proposal)*1000
        return dict(moved=int(moved.sum()), outside_support=len(outside),
                    adjusted=int(sum(adjusted > 1e-5)), max_mm=round(adjusted.max(), 4),
                    bones=receipt['bones']['valid'], fold_repair='fold_repair' in receipt,
                    minimum_mm=round(1000*tissue['min_distance'], 6), final='pass')


def replay(root, session, profiles):
    field = profiles.field
    with np.load(root/'six-batch/g2/FMA34682.npz') as capture:
        test = Replay(session, field.fit, capture)
    rows, data = [], {}
    for name, h in profiles.variants():
        top = field.b + field.d*h[:, None]
        row, final, proposal = test.measure(top)
        data[name], data[name+'_first'], data[name+'_top'] = final, proposal, top
        rows.append(dict(method=name, **row))
        print(name, row['before'][:100], row['final'], flush=True)
    np.savez(root/'falloff/guide.npz', **data)
    write_table(root/'falloff/guide.csv', rows)


if __name__ == '__main__':
    root, project = map(Path, sys.argv[1:])
    fit, _, heights = load(root, DELTOID)
    with private(project, FIRST) as session:
        replay(root, session, Profiles(fit, heights))

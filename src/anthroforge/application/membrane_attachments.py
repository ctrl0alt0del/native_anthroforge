"""Partition a sheet by material dividers and transfer axes to the accepted outer panel."""
import igl
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components, dijkstra

from anthroforge.core.attachment_pairs import AttachmentField, AttachmentPair
from anthroforge.native.skin_guides import Guides

from . import attachment_field as af
from . import fiber_trace
from .studio.chart import norm, unit
from .studio.painting import neighbors


def divider(uv, faces, rim, ends):
    a, b = ends
    edges = igl.edges(faces)
    blocked = np.setdiff1d(rim, [a, b])
    edges = edges[~np.isin(edges, blocked).any(axis=1)]
    axis = unit(uv[b]-uv[a])
    dist = abs((uv-uv[a]) @ np.array([-axis[1], axis[0]]))
    cost = norm(uv[edges[:, 1]]-uv[edges[:, 0]])*(1+(dist[edges].mean(1)/5)**2)
    graph = csr_matrix((cost, edges.T), shape=(len(uv),)*2)
    length, prev = dijkstra(graph, directed=False, indices=a, return_predecessors=True)
    if not np.isfinite(length[b]):
        raise ValueError("The divider cannot cross the interior of this footprint.")
    return path(prev, a, b)


def path(previous, start, end):
    ids = [int(end)]
    while ids[-1] != start:
        ids.append(int(previous[ids[-1]]))
    return tuple(ids[::-1])


def partitions(faces, lines):
    cuts = {tuple(sorted((a,b))) for line in lines for a,b in zip(line, line[1:], strict=False)}
    i, j, edges = neighbors(faces)
    keep = np.array([tuple(row) not in cuts for row in edges])
    links = csr_matrix((np.ones(keep.sum()), (i[keep],j[keep])), shape=(len(faces),)*2)
    count, labels = connected_components(links, directed=False)
    if count != len(lines)+1:
        raise ValueError("Dividers must separate connected regions without crossing.")
    return labels


def loads(ids, v, faces, pairs):
    boundary = {tuple(sorted(edge)) for edge in igl.boundary_facets(faces)[0]}
    rhs = np.zeros(len(v))
    for pair in pairs:
        start = af.arc_load(pair.origin, ids, v, boundary)
        end = af.arc_load(pair.insertion, ids, v, boundary)
        rhs += pair.load*(end-start)
    return rhs


def solve(b, triangles, pairs):
    ids, inverse = np.unique(triangles, return_inverse=True)
    f, v = inverse.reshape(-1, 3), b[ids]
    af.check_domain(f)
    grad, k = af.operators(v, f, None)
    rhs = loads(ids, v, f, pairs)
    if not np.any(rhs):
        return np.zeros((len(f), 2))
    phi = af.solve_fixed(k, rhs, [0], 0.)
    vectors = (grad @ phi).reshape(3, -1).T
    return af.encode(v, f, vectors)[0]


def assign(faces, labels, pairs):
    groups = {}
    for pair in pairs:
        edge = np.flatnonzero(np.isin(faces, pair.origin[:2]).sum(1) == 2)
        if len(edge) != 1:
            raise ValueError("Origin must follow a boundary edge.")
        groups.setdefault(labels[edge[0]], []).append(pair)
    if len(groups) != len(set(labels)):
        raise ValueError("Assign at least one attachment pair to every compartment.")
    return groups


def arc(rim, ends):
    a, b = ends
    if not 0 <= a < len(rim) or not 0 <= b < len(rim) or a == b:
        raise ValueError("Select two different points on the rim.")
    return tuple(map(int, rim[np.arange(a, b+1 if b>a else b+1+len(rim)) % len(rim)]))


def connections(rim, rows):
    return tuple(AttachmentPair(str(r['id']), arc(rim, r['origin']), arc(rim, r['insertion']),
                                str(r.get('group', r['id'])), float(r.get('load', 1))) for r in rows)


def cut_positions(pairs, options, rim):
    if options['mode'] == 'Shared':
        return []
    cuts = options.get('dividers', ())
    if len(cuts) != len(pairs)-1:
        raise ValueError("Specify a divider between each successive pair.")
    return [rim[[a, b]] for i, (a, b) in enumerate(cuts)
            if options['mode'] == 'Separate' or pairs[i].group != pairs[i+1].group]


def prepare(state, options):
    from .studio.base_filters import DepthField

    fit = state['fit']
    b, f = fit['b'], fit['f']
    rim, uv = igl.boundary_loop(f), DepthField(fit).uv
    pairs = connections(rim, options['pairs'])
    lines = tuple(divider(uv, f, rim, ends) for ends in cut_positions(pairs, options, rim))
    labels = partitions(f, lines)
    coordinates = np.zeros((len(f), 2))
    for key, group in assign(f, labels, pairs).items():
        coordinates[labels == key] = solve(b, f[labels == key], group)
    domain = fiber_trace.domain(state['preview'].mesh)
    return AttachmentField(domain, options['mode'], pairs, lines, tuple(map(tuple, coordinates.tolist())),
                           options.get('enabled', False))


def transported(field, v, f):
    if len(f) != len(field.coordinates):
        raise ValueError("Rebind the attachment pairs after changing the footprint.")
    vectors = np.einsum('nij,nj->ni', af.edge_basis(v, f), field.coordinates)
    active = np.any(np.array(field.coordinates) != 0, axis=1)
    if not np.isfinite(vectors).all() or np.any(norm(vectors[active]) <= 1e-15):
        raise ValueError("Collapsed topology direction.")
    return active, unit(vectors[active])


def capture(source, base, rest, frame):
    field = source.attachments
    if field.domain != fiber_trace.domain(base):
        raise ValueError("Rebind attachment regions on the current footprint.")
    matrix = np.asarray(frame).reshape(4, 4)
    v = rest.array(0)[:base.counts[0]] @ matrix[:3, :3].T + matrix[:3, 3]
    f = base.array(3)
    active, axes = transported(field, v, f)
    centers = v[f[active]].mean(1)
    spans = np.sqrt(igl.doublearea(v, f[active]))[:, None]*.2
    rows = np.column_stack((centers, axes, np.zeros((len(axes), 4))))
    paths = np.stack((centers-axes*spans, centers+axes*spans), axis=1).reshape(-1, 3)
    return Guides(rows, paths, np.arange(0, len(paths)+1, 2))


def decode(data):
    if not data:
        return None
    pairs = tuple(AttachmentPair(**dict(row, origin=tuple(row['origin']), insertion=tuple(row['insertion'])))
                  for row in data['pairs'])
    return AttachmentField(**dict(data, pairs=pairs, dividers=tuple(map(tuple, data['dividers'])),
                                  coordinates=tuple(map(tuple, data['coordinates']))))

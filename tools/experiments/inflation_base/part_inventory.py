"""Keep all named sources and native pieces. No inference of anatomical names from islands."""
import csv
import sys
from hashlib import sha256
from pathlib import Path

import numpy as np
from anthroforge.application.mesh_fit import intake
from study import write_table

from anthroforge.native import bone_mesh
from anthroforge.native.mesh import GeometryEngine


def sources(folder):
    with (folder/'Revised-sources.csv').open(encoding='utf-8-sig') as stream:
        records = list(csv.DictReader(stream))
    ids = [r['ID'] for r in records]
    if len(set(ids)) != len(ids) or not all(key.isalnum() for key in ids):
        raise ValueError('Expected unique atlas source identifiers')
    return records


def export_part(engine, cleaned, raw, index, path):
    mesh = intake.selected(engine, cleaned, index)
    report = bone_mesh.check(mesh)
    xyz, faces = mesh.array(0)*1000, mesh.array(3)
    rows = np.flatnonzero(cleaned.labels == index)
    parent = np.unique(raw.labels[rows])
    if len(parent) != 1 or len(faces) != len(rows):
        raise ValueError('Component provenance mismatch')
    np.savez(path, p=xyz, g=faces, cleaned_face=rows)
    return dict(part=index, parent=int(parent[0]), faces=len(faces), vertices=len(xyz),
                area_mm2=round(report.area*1.e6, 6), span_mm=round(report.diagonal*1000, 5),
                closed=report.closed_manifold, boundary_edges=report.boundary_edges)


def extract(engine, folder, row, output):
    key = row['ID']
    path = folder/'stl'/(key+'.stl')
    raw = intake.intake(engine, path, .001, False)
    clean = intake.separate(engine, raw, range(len(raw.counts)))
    dest = output/key
    dest.mkdir(exist_ok=True)
    parts = [export_part(engine, clean, raw, i, dest/f'{i}.npz') for i in range(len(clean.counts))]
    if sum(p['faces'] for p in parts) != len(raw.full.f):
        raise ValueError('Missing faces after separation')
    source = {k: row[k] for k in ('ID', 'Source', 'Group', 'Side')}
    source.update(raw_parts=len(raw.counts), pieces=len(parts), cleaned_faces=len(raw.full.f),
                  removed=raw.removed, sha256=sha256(path.read_bytes()).hexdigest())
    return source, [dict(ID=key, **p) for p in parts]


def inventory(folder, output):
    output.mkdir(parents=True, exist_ok=True)
    engine = GeometryEngine()
    index, parts = [], []
    for row in sources(folder):
        entry, entries = extract(engine, folder, row, output)
        index.append(entry)
        parts.extend(entries)
        if len(index) % 25 == 0:
            print(len(index), len(parts), row['ID'], flush=True)
    write_table(output/'sources.csv', index)
    write_table(output/'parts.csv', parts)
    print('Complete', len(index), len(parts))


if __name__ == '__main__':
    inventory(*map(Path, sys.argv[1:]))

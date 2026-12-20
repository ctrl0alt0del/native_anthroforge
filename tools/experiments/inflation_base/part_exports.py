"""Export separate indexed OBJs in atlas millimetres and verify every face on reload."""
import csv
import sys
from hashlib import sha256
from pathlib import Path

import igl
import numpy as np
from part_inventory import sources
from study import write_table


def records(path):
    with path.open(encoding='utf-8-sig') as stream:
        return list(csv.DictReader(stream))


def check_leaves(atlas, ids):
    for name in ('composite_parts.txt', 'conventional_part_of.txt'):
        with (atlas/name).open(encoding='utf-8-sig') as stream:
            parents = {row[0] for row in csv.reader(stream, delimiter='\t') if row}
        if parents & ids:
            raise ValueError(f'Check finer named subdivisions for {sorted(parents & ids)}')


def verified_obj(path, p, g):
    igl.writeOBJ(path, p, g)
    xyz, faces = igl.read_triangle_mesh(path)
    if not np.array_equal(g, faces) or not np.allclose(p, xyz, atol=1.e-9, rtol=0):
        raise ValueError(f'OBJ did not round-trip for {path.name}')


def export_piece(folder, dest, row, used):
    index = int(row['part'])
    with np.load(folder/f'{index}.npz') as part:
        rows = part['cleaned_face']
        if len(rows) != int(row['faces']) or np.any(used[rows]):
            raise ValueError('Unexpected face membership')
        used[rows] = True
        name = f"{row['ID']}-part-{index:03}.obj"
        verified_obj(dest/name, part['p'], part['g'])
    return name


def export_source(folder, inventory, output, label, master, parts):
    key = label['ID']
    if sha256((folder/'stl'/(key+'.stl')).read_bytes()).hexdigest() != master['sha256']:
        raise ValueError('Atlas file changed since inventory')
    dest = output/label['Region']/(key+' '+label['Source'])
    dest.mkdir(exist_ok=True, parents=True)
    used = np.zeros(int(master['cleaned_faces']), dtype=bool)
    result = []
    for row in parts:
        name = export_piece(inventory/key, dest, row, used)
        metadata = {k: label[k] for k in ('Region', 'Group', 'Side', 'Source')}
        result.append(dict(**metadata, **row, file=(dest/name).relative_to(output).as_posix()))
    if not used.all():
        raise ValueError(f'Incomplete source {key}')
    return result


def export(folder, inventory, output):
    index = {r['ID']: r for r in records(inventory/'sources.csv')}
    check_leaves(folder.resolve().parent/'skeleton-v3', index.keys())
    parts = records(inventory/'parts.csv')
    exported = []
    for label in sources(folder):
        key = label['ID']
        if label['Region'] == 'Structural references':
            continue
        entries = [p for p in parts if p['ID'] == key]
        exported.extend(export_source(folder, inventory, output, label, index[key], entries))
    write_table(output/'catalogue.csv', exported)
    print('Verified OBJ files', len(exported))


if __name__ == '__main__':
    export(*map(Path, sys.argv[1:]))

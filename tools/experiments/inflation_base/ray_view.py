"""Build an offline comparison from scored preset heights without any corrections."""
import json
import sys
from pathlib import Path

import numpy as np
from batch_view import NAMES
from depth import Source
from part_exports import records
from preset_bank import Sheet, settings, trial_points
from quality import shell
from ray_inputs import load, placements
from review import HERE, THREE, encode


def parameters(sheet, row):
    mode, index = row['model'], int(row['index'])
    params = settings(mode, dict(trial_points(mode, 32))[index], sheet.radius)
    details = [f"Power {params.power:.2f}"]
    if mode == 'SCREENED_POISSON':
        details.append(f"Length {params.screen_length*1000:.2f} mm")
    elif mode == 'SUPERELLIPSE':
        details.extend([f"Apex {params.apex:.2f}", f"Exponent {params.section_exponent:.2f}"])
    else:
        details.append(f"Edge {params.edge_width*1000:.2f} mm")
    if mode == 'BETA':
        details.extend([f"Peak {params.peak:.2f}", f"Concentration {params.concentration:.2f}"])
    if mode == 'IMPLICIT_LOBES':
        details.extend([f"Spacing {params.lobe_spacing:.2f}", f"Balance {params.lobe_balance:.2f}"])
    return ' · '.join(details)


def record(row, height, fit, tree, sheet):
    b = fit['b']
    top = b + fit['direction'] * height[:, None]
    error = tree.distance(np.vstack((b, top)))
    name = row['model'].replace('_', ' ').title()
    preset = 'default' if row['index'] == '0' else '#'+row['index']
    return dict(preset=name+' '+preset, observed=row['observed'], top=encode(top),
                error=encode(error), p95=row['p95'], detail=parameters(sheet, row),
                depth=row['depth_mm'], toward=row['to_shell'], away=row['to_mesh'])


def orientation(target, axis):
    normal = axis / np.linalg.norm(axis)
    flat = target - np.outer(target @ normal, normal)
    up = np.linalg.eigh(np.cov(flat.T))[1][:, -1]
    if up[2] < 0:
        up *= -1
    return dict(normal=normal.tolist(), up=up.tolist())


def description(key, guide):
    _, source = key.split('-', 1)
    code, _, piece = source.partition('-part-')
    suffix = ' · piece '+str(int(piece)) if piece else ''
    label = guide.upper()+(' saved' if key.startswith('saved') else '')
    return dict(name=NAMES[code[3:]]+suffix+' · '+label, source=source)


def packet(root, output, key, tree, rows, guide):
    fit, _ = load(root, output, key)
    sheet = Sheet(fit)
    b = fit['b']
    faces = shell(b, b, fit['f'])[1]
    options = {}
    with np.load(output/(key+'-heights.npz')) as h:
        for row in rows:
            rule = row['rule']
            options[rule] = record(row, h[rule], fit, tree, sheet)
    return dict(**description(key, guide), **orientation(tree.p, fit['axis']),
                b=encode(b), faces=encode(faces), count=len(b), options=options,
                group=rows[0]['group'])


def bundle(root, output):
    scores = records(output/'ray-scores.csv')
    guides = {r['case']: r['guide'] for r in records(root/'six-batch/checkpoints.csv')}
    cases, meshes = {}, {}
    for key, _ in placements(root, output):
        _, source = key.split('-', 1)
        _, target = load(root, output, key)
        tree = Source(*target)
        if source not in meshes:
            meshes[source] = dict(v=encode(tree.p), f=encode(tree.g))
        rows = [row for row in scores if row['case'] == key]
        cases[key] = packet(root, output, key, tree, rows, guides.get(key, key.split('-')[0]))
    return json.dumps(dict(cases=cases, meshes=meshes), separators=(',', ':'))


def write_viewer(output, name, data):
    page = (HERE/(name+'.html')).read_text(encoding='utf-8')
    page = page.replace('THREE_CODE', (THREE/'build/three.cjs').read_text(encoding='utf-8'))
    page = page.replace('LICENSE_TEXT', (THREE/'LICENSE').read_text(encoding='utf-8'))
    scripts = (HERE/'mesh_panels.js', HERE/(name+'.js'))
    page = page.replace('LOGIC', '\n'.join(s.read_text(encoding='utf-8') for s in scripts))
    complete = page.replace('PAYLOAD', data)
    (output/'compare.html').write_text(complete, encoding='utf-8')


def viewer(root):
    output = root/'ray-comparison'
    write_viewer(output, 'ray_view', bundle(root, output))


if __name__ == '__main__':
    viewer(Path(sys.argv[1]))

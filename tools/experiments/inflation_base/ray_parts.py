"""Run the six-batch footprint experiment on additional separated components."""
import sys
from pathlib import Path

import numpy as np
from capture import prepared, private
from fitting import fit_base
from part_exports import records
from six_batch import CODES, FIRST, fixed, inspect, preview, stages
from study import write_base, write_table


def try_capture(session, draft, target, stage, path):
    row = dict(case=path.stem, guide=stage['number'], status='footprint')
    try:
        preview(session, draft, target, stage, row, path)
        row['status'] = 'projection'
        with np.load(path) as src:
            a, f = src['a'], src['f']
            model = fit_base(a, f, src['p'], src['g'])
        write_base(path.with_suffix('.fit.npz'), a, f, model)
        row['status'] = 'fit'
    except ValueError as error:
        row['reason'] = str(error)
    return row


def attempts(session, steps, code, path, folder):
    draft = prepared(session, path)
    if not draft.rig:
        raise ValueError('No independent MCS rig')
    pose, target = fixed(session, draft, code)
    if len(target.f) != sum(draft.source.counts):
        raise ValueError('Import split this exported part again')
    return [try_capture(session, pose, target, steps[i], folder/f'g{i}-{path.stem}.npz')
            for i in stages(code)]


def capture_piece(session, steps, entry, source, folder):
    code = int(entry['ID'][3:])
    path = source/entry['file']
    if int(entry['vertices']) < 8:
        return [dict(case=path.stem, status='below MCS vertex minimum')]
    try:
        return attempts(session, steps, code, path, folder)
    except ValueError as error:
        return [dict(case=path.stem, status='preparation', reason=str(error))]
    finally:
        for draft in tuple(session.mesh_fit.drafts):
            session.command('mesh_fit.edit', mesh=draft.id, action='delete')
        if session.mesh_fit.drafts:
            raise RuntimeError('Failed to clear temporary component drafts')


def run(project, source, folder):
    folder.mkdir(exist_ok=True, parents=True)
    ids = {f'FMA{code}' for code in CODES}
    extras = [r for r in records(source/'catalogue.csv') if r['ID'] in ids and int(r['part'])]
    rows = []
    with private(project, FIRST) as session:
        steps = inspect(session)
        for entry in sorted(extras, key=lambda e: -int(e['faces'])):
            print(entry['ID'], entry['part'], entry['faces'], flush=True)
            results = capture_piece(session, steps, entry, source, folder)
            rows.extend(dict(source=entry['ID'], part=entry['part'], **r) for r in results)
            write_table(folder/'separate-parts.csv', rows)


if __name__ == '__main__':
    run(*map(Path, sys.argv[1:]))

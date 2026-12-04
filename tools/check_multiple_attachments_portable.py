"""Qualify two-source guide motion, history and persistence in the packaged application."""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from check_portable import clean_environment

from anthroforge.application import storage
from anthroforge.native.mesh import GeometryEngine


def request(operation, **arguments):
    return dict(operation=operation, arguments=arguments)


def move(entity, xyz):
    return [request('scp.transform', entity=entity, values=[*xyz, 0, 0, 0, 1, 1, 1]),
            request('wait'), request('guide.inspect')]


def history(operation):
    return [request(operation), request('wait'), request(operation), request('wait')]


def commands(initial):
    return [request('open', path=str(initial)), request('wait'), request('guide.inspect'),
            *move('owner', [.1, 0, 0]), *move('second', [0, .2, 0]),
            request('save', path='edited.anthroforge', blocked_policy='wait'),
            *history('undo'), request('save', path='restored.anthroforge', blocked_policy='wait'),
            *history('redo'), request('save', path='redo.anthroforge', blocked_policy='wait'),
            request('open', path='edited.anthroforge'), request('wait'),
            request('save', path='reopened.anthroforge', blocked_policy='wait')]


def execute(executable, initial, folder, backend):
    folder.mkdir(parents=True, exist_ok=True)
    batch = folder / 'commands.json'
    batch.write_text(json.dumps(commands(initial)))
    env = clean_environment(background=True)
    env['ANTHROFORGE_ATTACHMENT_BACKEND'] = backend
    env['ANTHROFORGE_PREFERENCES_PATH'] = str(folder / 'preferences.json')
    result = subprocess.run([str(executable), '--cli', 'run', str(batch)], cwd=folder,
                            env=env, capture_output=True, text=True, timeout=180)
    (folder / 'stdout.jsonl').write_text(result.stdout)
    (folder / 'stderr.log').write_text(result.stderr)
    assert result.returncode == 0, result.stdout + result.stderr
    check_responses(result.stdout)


def check_responses(output):
    responses = [json.loads(line) for line in output.splitlines()]
    assert all(row['ok'] for row in responses), responses
    results = [row['result'] for row in responses if isinstance(row['result'], dict)]
    inspections = [r['layers'][0] for r in results if 'layers' in r]
    assert len(inspections) == 3
    assert all(row['current'] for row in inspections[1:]), inspections


def state(path, engine):
    document, resources = storage.read_package(path, engine)
    stage = document.guiding_surface.layers[0].stage
    vertices = resources.meshes[stage.asset].mesh.array(0).copy()
    definition = resources.skin[stage.attachment]
    owners = [row["owner"] for row in json.loads(definition.metadata)["sources"]]
    translations = np.array([document.entity(owner).matrix for owner in owners])[:, [3, 7, 11]]
    return stage, vertices, translations, definition


def weighted_positions(points, translations, arrays):
    result = points.copy()
    motion = translations[arrays["targets"]] * arrays["weights"][:, None]
    np.add.at(result, arrays["point_ids"], motion)
    return result


def verify(initial, folder, engine):
    before, points, positions, definition = state(initial, engine)
    for name in ('edited', 'restored', 'redo', 'reopened'):
        stage, current, moved, asset = state(folder / (name + '.anthroforge'), engine)
        expected = weighted_positions(points, moved - positions, definition.arrays)
        np.testing.assert_allclose(current, expected, atol=1e-12, rtol=0)
        assert stage.attachment == before.attachment
        for key in ('point_ids', 'targets', 'bindings', 'weights', 'references'):
            np.testing.assert_array_equal(asset.arrays[key], definition.arrays[key])
    np.testing.assert_allclose(state(folder / 'restored.anthroforge', engine)[1], points)


def main(executable, initial, output):
    engine = GeometryEngine()
    for backend in ('cpu', 'cuda'):
        folder = output / backend
        execute(executable, initial, folder, backend)
        verify(initial, folder, engine)
        print(backend + ': packaged edits, undo/redo and save/reopen passed', flush=True)


if __name__ == '__main__':
    main(*(Path(value).resolve() for value in sys.argv[1:4]))

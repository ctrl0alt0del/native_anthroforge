"""Frozen holdout cases: invalid candidates must not become accepted cache evidence."""

import json
import shutil
import struct
from pathlib import Path

import numpy as np
from benchmark import SHIPPED, call, prepare, resident
from environment import OUTPUT, write_json
from scene_io import read_meshes, read_shell, tissue_paths
from verify import compare


def write_meshes(path, meshes):
    with path.open("wb") as stream:
        stream.write(struct.pack("<i", len(meshes)))
        for vertices, faces in meshes:
            stream.write(struct.pack("<ii", len(vertices), len(faces)))
            vertices.astype("<f8").tofile(stream)
            faces.astype("<i4").tofile(stream)


def clone(source, destination):
    destination.mkdir(parents=True, exist_ok=True)
    for path in source.glob("*.bin"):
        shutil.copyfile(path, destination / path.name)
    names = [path.name for path in tissue_paths(source)]
    lines = [str(destination / "anatomy.bin")] * 2
    for index, name in enumerate(names[1:], 1):
        lines.extend((str(index), str(destination / name)))
    (destination / "audit-list.txt").write_text("\n".join(lines) + "\n")
    return destination


def move_source(folder, name, displacement, vertex=None):
    path = folder / name
    meshes = read_meshes(path)
    vertices, _ = meshes[0]
    vertices[slice(None) if vertex is None else vertex] += displacement
    write_meshes(path, meshes)


def shell_change(folder, kind):
    vertices, faces = read_shell(folder)
    if kind == "translate":
        vertices[:, 0] += 30
    elif kind == "fold":
        selected = np.argmin(np.linalg.norm(vertices - [-2, -1.5, 1.2], axis=1))
        vertices[selected, 0] += 5
    elif kind == "topology":
        faces = faces[::-1].copy()
    vertices.tofile(folder / "latest.bin")
    faces.tofile(folder / "faces.bin")


def clearance(folder, value):
    frame = np.fromfile(folder / "frame.bin", dtype="<f8")
    frame[-1] = value
    frame.tofile(folder / "frame.bin")


def degenerate_tissue(folder):
    path = folder / "muscle.bin"
    meshes = read_meshes(path)
    meshes[0][1][0, 1] = meshes[0][1][0, 0]
    write_meshes(path, meshes)


def membership(folder, add):
    path = folder / "audit-list.txt"
    lines = path.read_text().splitlines()
    if add:
        lines.extend((str(len(tissue_paths(folder))), lines[-1]))
    else:
        lines = lines[:-2]
    path.write_text("\n".join(lines) + "\n")


def cases():
    return [
        ("outside-tissue", lambda p: move_source(p, "muscle.bin", [30, 0, 0])),
        ("new-contact", lambda p: move_source(p, "muscle.bin", [-0.04, 0, 0])),
        ("folded-tissue", lambda p: move_source(p, "muscle.bin", [5, 0, 0], 20)),
        ("outside-bone", lambda p: move_source(p, "anatomy.bin", [30, 0, 0])),
        ("shell-jump", lambda p: shell_change(p, "translate")),
        ("shell-fold", lambda p: shell_change(p, "fold")),
        ("topology-permutation", lambda p: shell_change(p, "topology")),
        ("clearance-policy", lambda p: clearance(p, 0.001)),
        ("near-clearance", lambda p: clearance(p, 0.00011000005)),
        ("degenerate-tissue", degenerate_tissue),
        ("tissue-removal", lambda p: membership(p, False)),
        ("tissue-addition", lambda p: membership(p, True)),
    ]


def fixture_cases():
    source = sorted((OUTPUT / "captures").glob("replay-000/audit-*"))[0]
    root = OUTPUT / "holdout"
    base = clone(source, root / "base")
    sequence = [base]
    for name, mutate in cases():
        folder = clone(source, root / name)
        mutate(folder)
        sequence.extend((folder, base))
    for folder in set(sequence):
        prepare(folder)
        call([SHIPPED, "batch-audit", folder])
    return sequence


def check_variants(folders):
    directory = OUTPUT / "holdout"
    errors, results = [], []
    for mode in ("full", "prepared", "incremental"):
        result = resident(folders, directory, mode)
        for source, out in zip(folders, result["outputs"], strict=True):
            errors += compare(source, Path(out))
        results.append(result)
    return errors, results


def main():
    folders = fixture_cases()
    errors, results = check_variants(folders)
    directory = OUTPUT / "holdout"
    write_json(
        directory / "results.json",
        dict(folders=list(map(str, folders)), runs=results, errors=errors),
    )
    print(json.dumps(dict(comparisons=len(folders) * 3, errors=errors[:4])))
    if errors:
        raise AssertionError(f"{len(errors)} holdout mismatches")


if __name__ == "__main__":
    main()

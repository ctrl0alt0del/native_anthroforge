"""Content identities for ordered AVBD prefixes, independent of paths and UI revisions."""

import hashlib
import json
import struct
from functools import lru_cache
from pathlib import Path
from typing import Any

from anthroforge.avbd_runtime.build_tree import PROTOCOL, GuideBuildTree


@lru_cache(maxsize=2048)
def file_digest(path: Path, size: int, modified: int) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def runtime(root: Path) -> str:
    manifest = root / "manifest.json"
    if manifest.is_file():
        stat = manifest.stat()
        return digest((PROTOCOL, file_digest(manifest, stat.st_size, stat.st_mtime_ns)))
    return development_runtime(root)


def development_runtime(root: Path) -> str:
    files = list((root / "tools/runtime/skin").glob("*.py")) + environment_files(root)
    for directory in ("build/avbd-envelope/cuda-native", "build/quality-mesh"):
        files.extend((root / directory).rglob("*.exe"))
        files.extend((root / directory).rglob("*.dll"))
    records = []
    for path in sorted(files):
        stat = path.stat()
        records.append(
            (path.relative_to(root).as_posix(), file_digest(path, stat.st_size, stat.st_mtime_ns))
        )
    return digest(dict(protocol=PROTOCOL, runtime=records))


def environment_files(root: Path) -> list[Path]:
    environment = root / ".venv"
    files = [root / "uv.lock", root / "pyproject.toml", environment / "pyvenv.cfg"]
    libraries = (
        environment / "Lib/site-packages",
        *(environment / "lib").glob("python*/site-packages"),
    )
    for directory in libraries:
        files.extend(directory.glob("*.dist-info/METADATA"))
    return [path for path in files if path.is_file()]


def digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def mesh_digests(path: Path) -> list[str]:
    result = []
    with path.open("rb") as stream:
        count = struct.unpack("<i", stream.read(4))[0]
        for _ in range(count):
            header = stream.read(8)
            vertices, faces = struct.unpack("<ii", header)
            data = stream.read(vertices * 24 + faces * 12)
            if len(data) != vertices * 24 + faces * 12:
                raise ValueError("Truncated captured AVBD geometry.")
            result.append(hashlib.sha256(header + data).hexdigest())
    return result


def prefixes(folder: Path, runtime_id: str) -> tuple[tuple[str, ...], tuple[str, ...]]:
    recipe = json.loads((folder / "recipe.json").read_text())
    meshes = mesh_digests(folder / "bones.bin")
    current = initial_identity(folder, runtime_id, recipe)
    bones = enclosure_prefixes(recipe, meshes, current)
    current, tissues = bones[-1], []
    for row in recipe["muscles"]:
        geometry = [
            mesh_digests(folder / row["assets"] / (name + ".bin")) for name in ("base", "muscle")
        ]
        current = digest((current, row, geometry))
        tissues.append(current)
    return tuple(bones), tuple(tissues)


def enclosure_prefixes(recipe, meshes, current):
    completed = {"": current}
    prefixes = []
    for node in GuideBuildTree.read(recipe).nodes:
        rows = [recipe["bones"][i] for i in node.slots]
        data = [(r, meshes[r["mesh_index"]]) for r in rows]
        partitions = [(p.slots, p.group) for p in node.patches]
        policy = (node.key, partitions, node.allow_alias, node.batch)
        if node.bridges:
            policy += (node.bridges,)
        required = [completed[k] for k in (node.required, *node.dependencies)]
        current = digest((current, required, policy, data))
        completed[node.key] = current
        prefixes.append(current)
    return prefixes


def initial_identity(folder: Path, runtime_id: str, recipe: Any) -> str:
    frame = (folder / "frame.bin").read_bytes().hex()
    nodes = recipe.get("operations", [])
    root = None if nodes and nodes[0].get("batch") else recipe.get("root_vertices", 402)
    return digest((runtime_id, frame, root, recipe.get("bending_multiplier", 1.0),
                   recipe.get("stop_motion", 0.01), recipe.get("remesh_quality_passes", 3)))

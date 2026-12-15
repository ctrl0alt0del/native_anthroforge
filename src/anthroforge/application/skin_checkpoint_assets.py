"""Immutable checkpoint file bundles with portable paths and validated byte checksums."""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

import numpy as np

from anthroforge.core.skin_checkpoints import Checkpoint

from . import packed_project, skin_assets


@dataclass(frozen=True)
class Bundle:
    checkpoint: Checkpoint
    asset: skin_assets.SkinAsset
    reused: bool = False


def relative_name(name: str) -> str:
    path = PurePosixPath(name)
    if (
        path.is_absolute()
        or not path.parts
        or any(p in ("..", ".") or ":" in p or "\\" in p for p in path.parts)
    ):
        raise ValueError("Checkpoint file path must stay inside its bundle.")
    return str(path)


def create(files: dict[str, bytes], state: dict[str, Any]) -> skin_assets.SkinAsset:
    arrays, manifest = {}, {}
    for index, (name, data) in enumerate(sorted(files.items())):
        key = f"file_{index}"
        manifest[relative_name(name)] = dict(array=key, checksum=hashlib.sha256(data).hexdigest())
        arrays[key] = np.frombuffer(data, dtype=np.uint8)
    return skin_assets.create(arrays, dict(kind="builder_checkpoint", files=manifest, state=state))


def validate(asset: skin_assets.SkinAsset) -> dict[str, Any]:
    info = json.loads(asset.metadata)
    if info.get("kind") != "builder_checkpoint" or not info.get("files"):
        raise ValueError("Missing skin construction checkpoint files.")
    if {row["array"] for row in info["files"].values()} != set(asset.arrays):
        raise ValueError("Invalid checkpoint buffer index.")
    for name, row in info["files"].items():
        relative_name(name)
        if buffer_checksum(asset, row["array"]) != row["checksum"]:
            raise ValueError("Skin checkpoint file checksum mismatch.")
    return dict(info["state"])


def buffer_checksum(asset: skin_assets.SkinAsset, name: str) -> str:
    if isinstance(asset.arrays, packed_project.CheckpointArrays):
        return str(asset.arrays.files[name])
    array = asset.arrays[name]
    if array.dtype != np.uint8 or array.ndim != 1:
        raise ValueError("Invalid checkpoint byte buffer.")
    return hashlib.sha256(array).hexdigest()


def restore(asset: skin_assets.SkinAsset, folder: Path) -> dict[str, Any]:
    state = validate(asset)
    folder.mkdir(parents=True, exist_ok=False)
    info = json.loads(asset.metadata)
    digest = hashlib.sha256(asset.metadata)
    for name, row in sorted(info["files"].items(), key=lambda entry: entry[1]["array"]):
        target = folder / relative_name(name)
        target.parent.mkdir(parents=True, exist_ok=True)
        array = asset.arrays[row["array"]]
        digest.update(json.dumps([row["array"], array.dtype.str, array.shape]).encode())
        digest.update(array)
        target.write_bytes(array)
    if digest.hexdigest() != asset.digest:
        raise ValueError("Skin checkpoint resource checksum mismatch.")
    return state


def retained(skin: Any, bundles: tuple[Bundle, ...]) -> Any:
    from dataclasses import replace

    builders = {b.checkpoint.builder for b in bundles}
    records = tuple(r for r in skin.checkpoints if r.builder not in builders)
    return replace(skin, checkpoints=(*records, *(b.checkpoint for b in bundles)))

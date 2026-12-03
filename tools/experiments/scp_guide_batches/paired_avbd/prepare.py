"""Capture the 58-SCP recipe and reconstruct the two root controls in a new directory."""

import hashlib
import json
import shutil
import struct
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from tools.experiments.scp_guide_batches.study import capture_project, follow_inputs


def root_record(capture):
    with (capture / "bones.bin").open("rb") as src:
        src.read(4)
        header = src.read(8)
        vertices, triangles = struct.unpack("<ii", header)
        return struct.pack("<i", 1) + header + src.read(24 * vertices + 12 * triangles)


def inset(points, faces):
    center = points.mean(axis=0)
    center[1] = 0.0
    vertices = center + 0.90 * (points - center)
    return struct.pack("<iii", 1, len(points), len(faces)) + vertices.tobytes() + faces.tobytes()


def fixture(folder, capture, v, f, collider, ratio):
    seed = folder / "seed"
    seed.mkdir(parents=True)
    data = folder / "local-input"
    data.mkdir()
    shutil.copyfile(capture / "frame.bin", data / "frame.bin")
    (data / "input.bin").write_bytes(collider)
    v.tofile(seed / "latest.bin")
    f.tofile(seed / "faces.bin")
    np.full(len(v), -1, "<i4").tofile(seed / "old-vertices.bin")
    np.full(len(f), -1, "<i4").tofile(seed / "old-faces.bin")
    np.ones(len(v), "<i4").tofile(seed / "rest-changed.bin")
    np.array([ratio], "<f8").tofile(seed / "length-ratio.bin")


def reference_root(record):
    with np.load(Path(__file__).with_name("root_seed.npz")) as data:
        if hashlib.sha256(record).hexdigest() != str(data["root_input_sha256"]):
            raise ValueError(
                "The paired root fixture requires the original reference SCP geometry."
            )
        return data["vertices"], data["triangles"]


def prepare(package, dist, work):
    args = SimpleNamespace(project=package, dist=dist, limit=None, serial=False, width=None)
    _, request = capture_project(args)
    capture = work / "capture"
    capture.mkdir(parents=True)
    follow_inputs(args, request, capture)
    settings = json.loads((capture / "recipe.json").read_text())["bones"][0]["settings"]
    ratio = settings["material_length_ratio"]
    record = root_record(capture)
    v, f = reference_root(record)
    fixture(work / "solve-real", capture, v, f, record, ratio)
    fixture(work / "solve-symmetric", capture, v, f, inset(v, f), ratio)


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:]))

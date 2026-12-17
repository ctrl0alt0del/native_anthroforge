"""Qualify the shipped rest-height functions on a strip and optional saved footprints."""

import sys
import tracemalloc
from dataclasses import dataclass, replace
from functools import cached_property
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace

import numpy as np
from probe import CASES

from anthroforge.application.membrane_geometry import normals
from anthroforge.application.membrane_inflation import height
from anthroforge.application.membrane_preparation import Prepared
from anthroforge.core.tissue_settings import TissueInflation, TissueSide
from anthroforge.native import construction, membrane_sections, mesh_quality
from anthroforge.native.mesh import GeometryEngine


@dataclass
class Surface:
    points: np.ndarray
    faces: np.ndarray
    progress: np.ndarray

    @property
    def counts(self):
        return (len(self.points),)

    def array(self, key):
        return {0: self.points, 3: self.faces}[key]


class Fixture(Prepared):
    """Substitute only fixture coordinates for authoring and arrow capture."""

    @property
    def progress(self):
        return self.sheet.progress

    @cached_property
    def sections(self):
        xyz, faces = self.sheet.points, self.sheet.faces
        return membrane_sections.coordinates(xyz, faces, self.rim, np.array([1, 0, 0]))


def strip():
    i, j = np.indices((97, 37))
    x, y = i.ravel() / 96, j.ravel() / 36 - 0.5
    xyz = np.column_stack((0.16 * x, 0.052 * y, np.zeros_like(x)))
    start = np.arange(x.size).reshape(i.shape)[:-1, :-1].ravel()
    quads = start[:, None] + [0, 37, 38, 1]
    faces = np.vstack((quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]))
    return Surface(xyz, faces, x)


def prepared(sheet):
    return Fixture(SimpleNamespace(clearance_mm=0), sheet, None, sheet, None, None, 0)


def strip_results():
    settings = [
        TissueInflation(mode="EDGE_BAND"),
        TissueInflation(mode="BETA", peak=0.34),
        TissueInflation(mode="SUPERELLIPSE", apex=0.25, section_exponent=3.8, power=0.7),
        TissueInflation(mode="SCREENED_POISSON", power=0.5),
    ]
    for law in settings:
        domain = prepared(strip())
        values = height(domain, TissueSide(law))
        assert not values[domain.rim].any()
        mm = values * (24 / values.max())
        volume = mm.sum() * (160 / 96) * (52 / 36) / 1000
        area = mm.reshape(97, 37)[48].sum() * (52 / 36)
        print(law.mode, *np.round([volume, area, 24 * 82 / volume, area * 82 / volume], 3))


def two_sides(mesh, mode):
    domain = prepared(mesh)
    law = TissueInflation(mode=mode)
    second = replace(law, amount=0.010, power=0.7)
    return np.stack([height(domain, TissueSide(s)) for s in (law, second)])


def measure(mesh, mode):
    samples = []
    for _ in range(6):
        start = perf_counter()
        result = two_sides(mesh, mode)
        samples.append(1000 * (perf_counter() - start))
    tracemalloc.start()
    repeat = two_sides(mesh, mode)
    peak = tracemalloc.get_traced_memory()[1] / 2**20
    tracemalloc.stop()
    np.testing.assert_array_equal(repeat, result)
    assert np.isfinite(result).all() and 0 <= result.min() <= result.max() <= 0.020
    print(mode, *np.round([samples[0], np.median(samples[1:]), peak, result[0].max() * 1000], 3))
    return result


def inspect_side(engine, sheet, field):
    offsets = np.arange(len(sheet.faces) + 1) * 3
    base = engine.create_mesh(sheet.points, sheet.faces.ravel(), offsets)
    motion = normals(base) * field[:, None]
    counts = []
    for cap in (1, 2.5, 5, 10, 15, 20):
        result = construction.deformed(base, sheet.points + motion * (cap / 20))
        quality = mesh_quality.deformation(base, result)
        assert quality.baseline_crossings == quality.new_collapses == 0
        counts.append(quality.new_crossings)
    print("Side A crossings", counts)


def footprints(directory, destination):
    engine = GeometryEngine()
    results = {}
    for key, name in CASES.items():
        with np.load(directory / f"shape_FMA{key}.npz") as data:
            mesh = Surface(data["V"] / 1000, data["F"], data["u"])
        print(name, len(mesh.points))
        for mode in ("EDGE_BAND", "BETA", "SCREENED_POISSON"):
            pair = measure(mesh, mode)
            results[f"{key}_{mode}"] = pair
            inspect_side(engine, mesh, pair[0])
    np.savez_compressed(destination, **results)


if __name__ == "__main__":
    strip_results()
    if len(sys.argv) > 1:
        footprints(Path(sys.argv[1]), Path(sys.argv[2]))

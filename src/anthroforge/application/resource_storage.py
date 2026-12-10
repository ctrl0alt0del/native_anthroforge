"""Resource-specific package adapters; no native handles are serialized."""

import hashlib
import io
import zipfile
from dataclasses import asdict
from typing import Any

import numpy as np

from anthroforge.native import (
    material,
    material_basis,
    material_pins,
    paths,
    tissue_domain,
    topology,
    triangle_material,
)
from anthroforge.native.binding_batches import BindingBatch
from anthroforge.native.mesh import GeometryEngine
from anthroforge.native.routing import Report

from . import attachment_storage, image_assets, object_codec, packed_project, skin_storage
from .assets import Asset
from .fiber_trace import Trace
from .path_assets import PathAsset
from .resources import Resources

MESH_BUFFERS = ("vertices", "corners", "offsets", "triangles", "polygons")
GRAPH_SOURCE = "source.afgraph"  # A graph SCP asset's embedded document.


def describe(resources: Resources) -> dict[str, Any]:
    return {
        "assets": {key: mesh_metadata(asset) for key, asset in resources.meshes.items()},
        "paths": {key: path_metadata(asset) for key, asset in resources.paths.items()},
        "images": {key: {"digest": image.digest} for key, image in resources.images.items()},
        "attachments": attachment_storage.describe(resources.attachments),
        "bindings": list(resources.bindings),
        "skin_assets": skin_storage.describe(resources.skin),
        "evidence_assets": list(resources.evidence),
    }


def mesh_metadata(asset: Asset) -> dict[str, Any]:
    names = ("source", "digest", "units", "y_up")
    return {name: getattr(asset, name) for name in names} | ({"graph": True} if asset.graph else {})


def path_metadata(asset: PathAsset) -> dict[str, Any]:
    return dict(
        authored=object_codec.encode(asset.authored),
        guide_asset=asset.guide_asset,
        trace=(asset.capture.generation, asset.capture.domain) if asset.capture else None,
        diagnostics=asdict(asset.diagnostics) if asset.diagnostics else None,
    )


def write_array(archive: zipfile.ZipFile, name: str, array: Any) -> None:
    with archive.open(name, "w", force_zip64=True) as stream:
        np.lib.format.write_array(stream, array, allow_pickle=False)  # type: ignore[no-untyped-call]


def read_array(archive: zipfile.ZipFile, name: str) -> Any:
    with archive.open(name) as stream:
        return np.load(io.BytesIO(stream.read()), allow_pickle=False)


def write_path(archive: zipfile.ZipFile, key: str, curve: Any) -> None:
    write_array(archive, f"paths/{key}/samples.npy", curve.path.array())
    write_array(archive, f"paths/{key}/parameters.npy", curve.path.array(1))
    if curve.guide_asset:
        write_array(archive, f"paths/{key}/guide_faces.npy", curve.guide_faces)
    if curve.capture:
        for name in ("normal", "tangent", "records"):
            write_array(archive, f"paths/{key}/{name}.npy", getattr(curve.capture, name))
        write_array(archive, f"paths/{key}/material.npy", curve.material)


def write(archive: zipfile.ZipFile, resources: Resources) -> None:
    skin_storage.write(archive, resources.skin)
    for key, data in resources.evidence.items():
        archive.writestr(f"evidence/{key}", data)
    for key, asset in resources.meshes.items():
        write_mesh(archive, key, asset)
    for key, curve in resources.paths.items():
        write_path(archive, key, curve)
    for key, image in resources.images.items():
        archive.writestr(f"images/{key}/source", image.encoded)
    attachment_storage.write(archive, resources.attachments)
    for key, batch in resources.bindings.items():
        write_array(archive, f"bindings/{key}.npy", batch.records)


def write_mesh(archive: zipfile.ZipFile, key: str, asset: Asset) -> None:
    for kind, label in enumerate(MESH_BUFFERS):
        write_array(archive, f"assets/{key}/{label}.npy", asset.mesh.array(kind))
    write_array(archive, f"assets/{key}/material.npy", material.array(asset.mesh))
    write_array(archive, f"assets/{key}/material_axes.npy", material.axes(asset.mesh))
    write_array(archive, f"assets/{key}/material_pins.npy", material_pins.array(asset.mesh))
    for label, values in zip(
        ("tissue", "tissue_weights"), tissue_domain.arrays(asset.mesh), strict=True
    ):
        write_array(archive, f"assets/{key}/{label}.npy", values)
    write_basis(archive, key, asset)
    if asset.graph:
        write_graph(archive, key, asset.graph)


def write_graph(archive: zipfile.ZipFile, key: str, data: bytes) -> None:
    write = archive.graph if isinstance(archive, packed_project.Writer) else archive.writestr
    write(f"assets/{key}/{GRAPH_SOURCE}", data)


def write_basis(archive: zipfile.ZipFile, key: str, asset: Asset) -> None:
    write_array(archive, f"assets/{key}/triangle_source.npy", triangle_material.source(asset.mesh))
    for label, values in zip(
        ("basis", "basis_parameters"), material_basis.arrays(asset.mesh), strict=True
    ):
        write_array(archive, f"assets/{key}/{label}.npy", values)
    for label, values in zip(
        ("triangle_material", "triangle_coordinates"),
        triangle_material.arrays(asset.mesh),
        strict=True,
    ):
        write_array(archive, f"assets/{key}/{label}.npy", values)


def read_mesh(archive: zipfile.ZipFile, key: str, source: Any, engine: GeometryEngine) -> Asset:
    arrays = [read_array(archive, f"assets/{key}/{label}.npy") for label in MESH_BUFFERS]
    mesh = topology.restore(engine, arrays)
    domain = read_array(archive, f"assets/{key}/material.npy")
    coordinates = read_array(archive, f"assets/{key}/material_axes.npy")
    mesh = material.restore(mesh, domain, parameters=coordinates)
    mesh = material_pins.restore(mesh, read_array(archive, f"assets/{key}/material_pins.npy"))
    tissue = [
        read_array(archive, f"assets/{key}/{kind}.npy") for kind in ("tissue", "tissue_weights")
    ]
    provenance = {name: value for name, value in source.items() if name != "graph"}
    mesh = read_basis(archive, key, tissue_domain.restore(mesh, *tissue))
    return Asset(mesh, **provenance, graph=read_graph(archive, key, source))


def read_graph(archive: zipfile.ZipFile, key: str, source: dict[str, Any]) -> bytes:
    """A graph SCP asset's embedded document, checked against the asset's digest."""
    if not source.get("graph", False):
        return b""
    read = archive.graph if isinstance(archive, packed_project.Reader) and archive.packed else archive.read
    data = read(f"assets/{key}/{GRAPH_SOURCE}")
    if hashlib.sha256(data).hexdigest() != source["digest"]:
        raise ValueError("Embedded graph SCP does not match its asset digest.")
    return data


def read_basis(archive: zipfile.ZipFile, key: str, mesh: Any) -> Any:
    if f"assets/{key}/basis.npy" not in archive.namelist():
        return mesh
    rows = [
        read_array(archive, f"assets/{key}/{kind}.npy") for kind in ("basis", "basis_parameters")
    ]
    return read_triangle_material(archive, key, material_basis.restore(mesh, *rows))


def read_triangle_material(archive: zipfile.ZipFile, key: str, mesh: Any) -> Any:
    if f"assets/{key}/triangle_material.npy" not in archive.namelist():
        return mesh
    rows = [
        read_array(archive, f"assets/{key}/{kind}.npy")
        for kind in ("triangle_material", "triangle_coordinates")
    ]
    mesh = triangle_material.restore(mesh, *rows)
    name = f"assets/{key}/triangle_source.npy"
    if name in archive.namelist():
        mesh = triangle_material.restore_source(mesh, read_array(archive, name))
    return mesh


def read_path(archive: zipfile.ZipFile, key: str, source: Any, engine: GeometryEngine) -> PathAsset:
    from anthroforge.core.construction import Curve

    authored = object_codec.decode(source["authored"])
    if not isinstance(authored, Curve):
        raise ValueError("Accepted path input must be a curve or fiber.")
    samples = read_array(archive, f"paths/{key}/samples.npy")
    parameters = read_array(archive, f"paths/{key}/parameters.npy")
    diagnostics = read_routing_report(source["diagnostics"])
    guide = source.get("guide_asset", "")
    faces = read_array(archive, f"paths/{key}/guide_faces.npy") if guide else None
    capture, material = read_trace(archive, key, source.get("trace"), parameters)
    return PathAsset(paths.restore(engine, samples, parameters, authored.path_closed), authored,
                     diagnostics, guide, faces, capture, material)


def read_trace(archive, key, metadata, parameters):
    if not metadata:
        return None, None
    records, normal, tangent, material = (read_array(archive, f"paths/{key}/{name}.npy")
                                 for name in ("records", "normal", "tangent", "material"))
    n = len(parameters)
    if records.shape != (n, 28) or any(v.shape != (n, 3) for v in (normal, tangent, material)):
        raise ValueError("Invalid material path capture dimensions.")
    return Trace(*metadata, records, normal, tangent, parameters), material


def read_routing_report(report: Any) -> Report | None:
    if report is None:
        return None
    return Report(
        tuple(report["counters"]), tuple(report["measures"]), report.get("backend", "CUSTOM")
    )


def read_image(
    archive: zipfile.ZipFile, key: str, source: Any, engine: GeometryEngine
) -> image_assets.ImageAsset:
    image = image_assets.decode(archive.read(f"images/{key}/source"), engine)
    if image.digest != source["digest"]:
        raise ValueError("Embedded reference image digest does not match its assignment.")
    return image


def read(archive: zipfile.ZipFile, data: Any, engine: GeometryEngine) -> Resources:
    meshes = {key: read_mesh(archive, key, value, engine) for key, value in data["assets"].items()}
    curves = {key: read_path(archive, key, value, engine) for key, value in data["paths"].items()}
    images = {key: read_image(archive, key, value, engine) for key, value in data["images"].items()}
    attachments = {
        key: attachment_storage.read(archive, key, value, engine)
        for key, value in data.get("attachments", {}).items()
    }
    bindings = read_bindings(archive, data.get("bindings", ()))
    skin = skin_storage.read(archive, data.get("skin_assets", {}))
    evidence = {key: archive.read(f"evidence/{key}") for key in data.get("evidence_assets", ())}
    return Resources(meshes, curves, images, attachments, bindings, skin, evidence)


def read_bindings(archive: zipfile.ZipFile, keys: Any) -> dict[str, BindingBatch]:
    return {key: BindingBatch(read_array(archive, f"bindings/{key}.npy")) for key in keys}

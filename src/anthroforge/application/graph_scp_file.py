"""Graph SCP file codec (specification §8): a zip of one JSON manifest, the embedded source file
and NumPy arrays, one member each.

The bytes depend only on the document: members are written in a fixed order with fixed dates and
attributes, JSON keys are sorted and floats keep their shortest exact form, so saving, opening and
saving again gives an identical file. Saving is atomic. Readers reject a later major version, a
source whose hash does not match and missing members.
"""

import io
import json
import os
import tempfile
import zipfile
from dataclasses import asdict
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

from anthroforge.core.graph_controls import parse
from anthroforge.native import bone_graph
from anthroforge.native.bone_mesh import RepairSettings, Report
from anthroforge.native.bone_mirror import Plane
from anthroforge.native.skeleton import RawGraph

from . import graph_control_keys as control_keys
from . import graph_scp as scp
from .graph_preparation import ImportSettings, Mirror, SourceIdentity
from .graph_shape import RestSurface, SurfaceSettings

MANIFEST = "graph_scp.json"
SOURCE, ARRAYS = "source/", "arrays/"
DATE = (1980, 1, 1, 0, 0, 0)  # The earliest zip date, for every member.
RAW = ("nodes", "edges", "offsets", "correspondence")


def save(path: Path, document: scp.GraphScp) -> None:
    """Write atomically: a temporary file beside path replaces it only once complete."""
    descriptor, name = tempfile.mkstemp(prefix=".graph-scp-", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(encode(document))
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def load(path: Path) -> scp.GraphScp:
    return decode(path.read_bytes())


def read_source_name(path: Path) -> str:
    """The recorded object or piece name of a graph SCP file, from its manifest alone."""
    with zipfile.ZipFile(path) as archive:
        return str(_read_manifest(archive)["inputs"]["source"]["name"])


def encode(document: scp.GraphScp) -> bytes:
    _check_file_name(document.inputs.file_name)
    text = json.dumps(_manifest(document), indent=2, sort_keys=True, allow_nan=False)
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as archive:
        _member(archive, MANIFEST, text.encode("utf-8"))
        _member(archive, SOURCE + document.inputs.file_name, document.inputs.data)
        arrays = _arrays(document)
        for name in sorted(arrays):
            _member(archive, f"{ARRAYS}{name}.npy", _npy(arrays[name]))
    return stream.getvalue()


def decode(data: bytes) -> scp.GraphScp:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            manifest = _read_manifest(archive)
            arrays = _read_arrays(archive)
            source = archive.read(SOURCE + manifest["inputs"]["file_name"])
        return _document(manifest, arrays, source)
    except (KeyError, TypeError, zipfile.BadZipFile) as error:
        raise ValueError(f"Not a complete graph SCP file: {error!r}") from error


def graph_inputs(data: bytes) -> tuple[scp.PreparationState, RawGraph]:
    """Read only the construction inputs of an already verified graph asset."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            manifest = _read_manifest(archive)
            archive.getinfo(SOURCE + manifest["inputs"]["file_name"])
            if manifest["graph"] is None:
                raise ValueError("This graph SCP has no graph yet. Extract one in the editor.")
            arrays = _read_arrays(archive, ("working/", "raw/"))
        preparation = _read_preparation(manifest["preparation"], arrays)
        return preparation, _read_raw(manifest["graph"], arrays)
    except (KeyError, TypeError, zipfile.BadZipFile) as error:
        raise ValueError(f"Not a complete graph SCP file: {error!r}") from error


def _member(archive: zipfile.ZipFile, name: str, data: bytes) -> None:
    info = zipfile.ZipInfo(name, DATE)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.create_system = 3  # The same on every platform.
    info.external_attr = 0o644 << 16
    archive.writestr(info, data)


def _npy(array: NDArray[Any]) -> bytes:
    stream = io.BytesIO()
    np.save(stream, np.ascontiguousarray(array), allow_pickle=False)
    return stream.getvalue()


def _check_file_name(name: str) -> None:
    if not name or name != Path(name).name or name in (".", ".."):
        raise ValueError(f"The embedded source needs a plain file name, not {name!r}.")


# Manifest: one section per part of the document.


def _manifest(document: scp.GraphScp) -> dict[str, Any]:
    return {
        "format": scp.FORMAT,
        "version": list(scp.VERSION),
        "identity": asdict(document.identity),
        "inputs": _inputs(document.inputs),
        "preparation": _preparation(document.preparation),
        "graph": None if document.graph is None else _graph(document.graph),
        "shape": None if document.shape is None else _shape(document),
        "joint": {},  # Reserved: joint point and optional lock.
        "mirror_of": {},  # Reserved: UUID and plane.
    }


def _inputs(inputs: scp.Inputs) -> dict[str, Any]:
    source, settings = asdict(inputs.source), asdict(inputs.settings)
    return {"file_name": inputs.file_name, "sha256": inputs.sha256, "source": source, **settings}


def _preparation(state: scp.PreparationState) -> dict[str, Any]:
    mirror = state.mirror
    return {
        "repair": asdict(state.repair),
        "report": asdict(state.report),
        "target": state.target,
        **_retention_fields(state.keep_percent),
        "reduction": None if state.reduction is None else asdict(state.reduction),
        "working": state.working is not None,
        "mirror": None if mirror is None else {**asdict(mirror.plane), "side": mirror.side},
        "mirror_half": state.mirror_half,
    }


def _retention_fields(percent: float | None) -> dict[str, float]:
    return {} if percent is None else {"keep_percent": percent}


def _graph(state: scp.GraphState) -> dict[str, Any]:
    raw = state.raw
    return {
        "mcs": {"version": raw.version, "iterations": raw.iterations, "area_ratio": raw.area_ratio},
        "threshold": state.threshold,
        "rules": asdict(state.rules),
        "mirrored": state.mirrored,
        "fk_root": None if state.fk_root is None else _key_text(state, state.fk_root),
        "twins": state.twins is not None,
    }


def _key_text(state: scp.GraphState, control: int) -> str:
    return control_keys.keys(state.built)[control].text()


def _shape(document: scp.GraphScp) -> dict[str, Any]:
    """Control values are sparse and keyed by control identity (version 3)."""
    state, graph = document.shape, document.graph
    if state is None or graph is None:
        raise ValueError("A graph SCP shape needs its graph.")
    values = control_keys.sparse(control_keys.keys(graph.built), state.controls)
    controls = {key.text(): list(row) for key, row in values}
    settings = state.surface
    surface = {
        "faces": settings.faces,
        "smooth": settings.smooth,
        **_retention_fields(settings.keep_percent),
    }
    return {"rotation": state.rotation, "surface": surface, "controls": controls}


def _arrays(document: scp.GraphScp) -> dict[str, NDArray[Any]]:
    arrays: dict[str, NDArray[Any]] = {}
    if document.preparation.working is not None:
        working = document.preparation.working
        arrays.update(_prefixed("working", vars(working)))
    if document.graph is not None:
        arrays.update(_graph_arrays(document.graph))
    if document.shape is not None:
        arrays.update(_prefixed("rest", vars(document.shape.rest)))
    return arrays


def _graph_arrays(state: scp.GraphState) -> dict[str, NDArray[Any]]:
    arrays = _prefixed("raw", {name: getattr(state.raw, name) for name in RAW})
    arrays.update(_prefixed("built", state.built))
    if state.twins is not None:
        arrays["graph/control_twins"] = state.twins
    return arrays


def _prefixed(prefix: str, values: dict[str, Any]) -> dict[str, NDArray[Any]]:
    return {f"{prefix}/{name}": np.asarray(value) for name, value in values.items()}


# Reading.


def _read_manifest(archive: zipfile.ZipFile) -> dict[str, Any]:
    manifest: dict[str, Any] = json.loads(archive.read(MANIFEST).decode("utf-8"))
    if manifest.get("format") != scp.FORMAT:
        raise ValueError("Not a graph SCP file.")
    _check_version(int(manifest["version"][0]))
    _check_file_name(manifest["inputs"]["file_name"])
    return manifest


def _check_version(major: int) -> None:
    if major > scp.VERSION[0]:
        raise ValueError(f"Graph SCP version {major} is newer than this application reads.")
    if major < scp.VERSION[0]:
        raise ValueError(
            f"This graph SCP is version {major}, from before persistent control identities; "
            "0.5.1 is the last build that opens it."
        )


def _read_arrays(
    archive: zipfile.ZipFile, sections: tuple[str, ...] = ("",)
) -> dict[str, NDArray[Any]]:
    arrays = {}
    prefixes = tuple(ARRAYS + part for part in sections)
    for name in archive.namelist():
        if name.startswith(prefixes) and name.endswith(".npy"):
            data = io.BytesIO(archive.read(name))
            arrays[name[len(ARRAYS) : -len(".npy")]] = np.load(data, allow_pickle=False)
    return arrays


def _document(
    manifest: dict[str, Any], arrays: dict[str, NDArray[Any]], source: bytes
) -> scp.GraphScp:
    preparation = _read_preparation(manifest["preparation"], arrays)
    graph = None if manifest["graph"] is None else _read_graph(manifest["graph"], arrays)
    shape = None if manifest["shape"] is None else _read_shape(manifest["shape"], arrays, graph)
    identity = _read_identity(manifest["identity"])
    return scp.GraphScp(
        identity, _read_inputs(manifest["inputs"], source), preparation, graph, shape
    )


def _read_identity(data: dict[str, Any]) -> scp.Identity:
    placement = dict(data["placement"])
    placement["point"] = _vector(placement["point"])
    return scp.Identity(data["uuid"], scp.Placement(**placement), data["parent"])


def _read_inputs(data: dict[str, Any], source: bytes) -> scp.Inputs:
    if scp.content_hash(source) != data["sha256"]:
        raise ValueError("The embedded source does not match its content hash.")
    settings = ImportSettings(float(data["units"]), bool(data["y_up"]))
    identity = SourceIdentity(**data["source"])
    return scp.Inputs(data["file_name"], source, data["sha256"], identity, settings)


def _read_preparation(
    data: dict[str, Any], arrays: dict[str, NDArray[Any]]
) -> scp.PreparationState:
    reduction = None if data["reduction"] is None else Report(**data["reduction"])
    working = _read_working(arrays) if data["working"] else None
    return scp.PreparationState(
        RepairSettings(**data["repair"]),
        Report(**data["report"]),
        int(data["target"]),
        reduction,
        working,
        _read_mirror(data["mirror"]),
        bool(data["mirror_half"]),
        data.get("keep_percent"),
    )


def _read_working(arrays: dict[str, NDArray[Any]]) -> scp.Working:
    return scp.Working(arrays["working/vertices"], arrays["working/triangles"])


def _read_mirror(data: dict[str, Any] | None) -> Mirror | None:
    if data is None:
        return None
    return Mirror(Plane(_vector(data["point"]), _vector(data["normal"])), int(data["side"]))


def _read_raw(data: dict[str, Any], arrays: dict[str, NDArray[Any]]) -> RawGraph:
    mcs = data["mcs"]
    statistics = (int(mcs["iterations"]), float(mcs["area_ratio"]), int(mcs["version"]))
    nodes, edges, offsets, correspondence = (arrays[f"raw/{name}"] for name in RAW)
    return RawGraph(nodes, edges, offsets, correspondence, *statistics)


def _read_graph(data: dict[str, Any], arrays: dict[str, NDArray[Any]]) -> scp.GraphState:
    raw = _read_raw(data, arrays)
    built = {name: arrays[f"built/{name}"] for name in bone_graph.ARRAYS}
    twins = arrays["graph/control_twins"] if data["twins"] else None
    fk_root = None if data["fk_root"] is None else _key_index(built, data["fk_root"])
    rules = _read_rules(data["rules"])
    return scp.GraphState(
        raw, float(data["threshold"]), rules, bool(data["mirrored"]), fk_root, built, twins
    )


def _key_index(built: dict[str, NDArray[Any]], text: str) -> int:
    identities = control_keys.keys(built)
    key = parse(text)
    if key not in identities:
        raise ValueError(f"The FK root {text} is not in the built graph.")
    return identities.index(key)


def _read_rules(data: dict[str, Any]) -> bone_graph.Rules:
    names = ("protect", "suppress", "collapse")
    lists = {name: tuple(int(node) for node in data[name]) for name in names}
    rank, smooth = int(data["rank"]), int(data["smooth"])
    sizes = (float(data[name]) for name in ("tidy", "step", "control_spacing"))
    tidy, step, spacing = sizes
    return bone_graph.Rules(rank, tidy, step, smooth, spacing, **lists, slides=_read_slides(data))


def _read_slides(data: dict[str, Any]) -> tuple[bone_graph.Slide, ...]:
    return tuple((_edge(at), _edge(home)) for at, home in data["slides"])


def _edge(data: Any) -> bone_graph.Edge:
    return int(data[0]), int(data[1]), float(data[2])


def _read_shape(
    data: dict[str, Any], arrays: dict[str, NDArray[Any]], graph: scp.GraphState | None
) -> scp.ShapeState:
    if data["rotation"] not in (scp.LOCAL, scp.FK):
        raise ValueError(f"Unknown rotation mode {data['rotation']!r}.")
    if graph is None:
        raise ValueError("A graph SCP shape needs its graph.")
    rest = RestSurface(*(arrays[f"rest/{name}"] for name in ("vertices", "triangles", "sources")))
    surface = SurfaceSettings(**data["surface"])
    return scp.ShapeState(_read_controls(data, graph), data["rotation"], surface, rest)


def _read_controls(data: dict[str, Any], graph: scp.GraphState) -> NDArray[Any]:
    values = tuple(
        (parse(text), tuple(float(v) for v in row)) for text, row in data["controls"].items()
    )
    return control_keys.dense(control_keys.keys(graph.built), values)


def _vector(values: Any) -> tuple[float, float, float]:
    x, y, z = (float(value) for value in values)
    return (x, y, z)

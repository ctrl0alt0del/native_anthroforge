"""Portable revision packages and cooperative single-writer file ownership."""

import json
import os
import sys
import tempfile
import zipfile
from dataclasses import asdict, fields, replace
from pathlib import Path
from typing import Any
from uuid import UUID

from anthroforge import __version__
from anthroforge.core.document import Document
from anthroforge.core.entities import SCP, Attachment, AttachmentReceipt, Workspace, attachment_from
from anthroforge.core.guiding_surface import ROOT, DetachedSupport, GuideCheckpoint, GuidingSurface
from anthroforge.core.junctions import decode as decode_junction
from anthroforge.core.skin_checkpoints import Checkpoint
from anthroforge.native.mesh import GeometryEngine

from . import (
    assembly_codec,
    attachment_storage,
    object_codec,
    packed_project,
    project_files,
    reconstruction_codec,
    resource_storage,
    shortcut_codec,
    skin_builder_codec,
    skin_checkpoint_storage,
    skin_codec,
    vcp_format,
)
from .construction_codec import control, entity_construction
from .mirror_codec import fields as mirror_fields
from .mirror_codec import snapshot as mirror_snapshot
from .resources import Resources

FORMAT = "anthroforge-project"
VERSION = 16  # 0.5.2: graph SCPs only; curves, goals and regions attach to guide layers.
FULL_HISTORY_VERSION = 17
PASS_VERSION = 18
PASS_HISTORY_VERSION = 19
BATCH_VERSION = 20
BATCH_HISTORY_VERSION = 21
CHAIN_VERSION = 22
CHAIN_HISTORY_VERSION = 23
QUEUE_VERSION = 24
QUEUE_HISTORY_VERSION = 25
GUIDE_VERSION = 26
GUIDE_HISTORY_VERSION = 27
HISTORY_VERSIONS = (
    GUIDE_HISTORY_VERSION,
    QUEUE_HISTORY_VERSION,
    FULL_HISTORY_VERSION, PASS_HISTORY_VERSION, BATCH_HISTORY_VERSION, CHAIN_HISTORY_VERSION
)
READ_VERSIONS = (GUIDE_VERSION, QUEUE_VERSION, VERSION, PASS_VERSION, BATCH_VERSION, CHAIN_VERSION,
    *HISTORY_VERSIONS)
LAST_READER = "0.5.1"  # The last build that opens projects saved before version 16.
STATE_RECORDS = (
    "entities",
    "controls",
    "workspaces",
    "junctions",
    "shortcuts",
    "driving_shortcuts",
    "formula_results",
    "shortcut_edits",
    "mirror_rules",
    "shared_mirror_targets",
    "imports",
    "external_references",
)


class FileLock:
    def __init__(self, path: Path) -> None:
        self.path = path.resolve()
        self.stream = Path(str(self.path) + ".lock").open("a+b")
        self.stream.seek(0)
        self.stream.write(b"0")
        self.stream.flush()
        self.stream.seek(0)
        try:
            self._acquire()
        except OSError as error:
            self.stream.close()
            raise ValueError(
                "This project is already open for writing in another session."
            ) from error

    def _acquire(self) -> None:
        if sys.platform == "win32":
            import msvcrt

            msvcrt.locking(self.stream.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(self.stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)

    def close(self) -> None:
        self.stream.close()


def manifest(document: Document, resources: Resources) -> dict[str, Any]:
    state = document_state(document)
    vcp_format.require(state)
    return {
        "format": FORMAT,
        "version": project_version(document),
        "document": state,
        **resource_storage.describe(resources.selected(document)),
    }


def project_version(document: Document) -> int:
    return GUIDE_VERSION


def require_version(data: dict[str, Any]) -> None:
    """Spec 2 (Q12): one format version; an older project names the last build that opens it."""
    if data.get("format") != FORMAT:
        raise ValueError("Unsupported AnthroForge project format/version.")
    version = data.get("version")
    if isinstance(version, int) and version < VERSION:
        raise ValueError(
            f"This project was saved by an older AnthroForge (format {version}). Open it in "
            f"AnthroForge {LAST_READER} or earlier. AnthroForge {__version__} reads projects "
            "from 0.5.2 onward."
        )
    if version not in READ_VERSIONS:
        raise ValueError("Unsupported AnthroForge project format/version.")


def document_state(document: Document) -> dict[str, Any]:
    state = {
        f.name: getattr(document, f.name) for f in fields(document) if not f.name.startswith("_")
    }
    state["id"] = str(document.id)
    for name in STATE_RECORDS:
        state[name] = [asdict(value) for value in state[name]]
    state["objects"] = [object_codec.encode(value) for value in document.objects]
    state["skin"] = asdict(document.skin)
    state["guiding_surface"] = skin_builder_codec.encode(document.guiding_surface)
    state["reconstruction"] = reconstruction_codec.encode(document.reconstruction)
    state["editing_scope"] = reconstruction_codec.encode_scope(document.editing_scope)
    state["mirror_accepted"] = mirror_snapshot(document)
    return state


def write_package(
    path: Path,
    document: Document,
    resources: Resources,
    cancel: Any = None,
    recovery: Any = None,
    extended: bool | None = None,
) -> None:
    format_extended = skin_checkpoint_storage.extended(path) if extended is None else extended
    document = skin_checkpoint_storage.project(document, format_extended)
    resources = resources.selected(document)
    write_archive(path, document, resources, cancel, recovery, format_extended)


def write_archive(
    path: Path, document: Document, resources: Resources, cancel: Any, recovery: Any, extended: bool
) -> None:
    from .cancellable_stream import CancellableStream

    writer = packed_project.Writer if extended else zipfile.ZipFile
    compression = zipfile.ZIP_DEFLATED if extended else zipfile.ZIP_STORED
    with path.open("w+b") as stream:
        with writer(CancellableStream(stream, cancel), "w", compression) as archive:
            write_contents(archive, document, resources, recovery)


def write_contents(archive: Any, document: Document, resources: Resources, recovery: Any) -> None:
    data = manifest(document, resources)
    if isinstance(archive, packed_project.Writer):
        data["version"] += 1  # Each manifest version is followed by its packed-history variant.
    archive.writestr("manifest.json", json.dumps(data, indent=2, allow_nan=False))
    if recovery is not None:
        archive.writestr("recovery.json", json.dumps(recovery, allow_nan=False))
    resource_storage.write(archive, resources)


def atomic_save(
    path: Path, document: Document, resources: Resources, cancel: Any = None, recovery: Any = None
) -> None:
    descriptor, temporary = tempfile.mkstemp(prefix=".anthroforge-", suffix=".tmp", dir=path.parent)
    os.close(descriptor)
    try:
        commit_package(path, Path(temporary), document, resources, cancel, recovery)
    finally:
        Path(temporary).unlink(missing_ok=True)


def commit_package(
    path: Path,
    temporary: Path,
    document: Document,
    resources: Resources,
    cancel: Any,
    recovery: Any,
) -> None:
    write_package(
        temporary, document, resources, cancel, recovery, skin_checkpoint_storage.extended(path)
    )
    commit_archive(path, temporary, cancel)


def commit_archive(path: Path, temporary: Path, cancel: Any) -> None:
    if cancel is not None and cancel.is_set():
        raise ValueError("Project save cancelled.")
    with temporary.open("r+b") as stream:
        os.fsync(stream.fileno())
    project_files.replace(temporary, path)


def decode_entity(data: dict[str, Any]) -> SCP:
    data = entity_construction(data)
    attachment = entity_attachment(dict(data.pop("attachment")), data)
    data["matrix"] = tuple(data["matrix"])
    data["geometry_offset"] = tuple(data["geometry_offset"])
    data["capture_parent_matrix"] = tuple(data.get("capture_parent_matrix", ()))
    data["capture_parent_offset"] = tuple(data.get("capture_parent_offset", (0.0, 0.0, 0.0)))
    data["pose_receipt"] = decode_pose_receipt(data.get("pose_receipt"))
    return SCP(**data, attachment=attachment)


def entity_attachment(value: dict[str, Any], data: dict[str, Any]) -> Attachment:
    """A child saved anchored to its parent's surface (before 0.5.2) loses that binding and is
    captured again at its parent's origin; a joint's binding is its joint record."""
    surface = value.get("parent_mode") == "SURFACE_NEAREST" and data.get("joint") is None
    attachment = attachment_from(value)
    return replace(attachment, binding=()) if surface and data.get("parent") else attachment


def decode_pose_receipt(value: Any) -> AttachmentReceipt | None:
    if value is None:
        return None
    data = dict(value)
    data["parent_reflection"] = tuple(data.get("parent_reflection", ()))
    for key in ("parent_matrix", "parent_offset", "child_matrix", "child_offset"):
        data[key] = tuple(data[key])
    if data.get("effective") is not None:
        data["effective"] = attachment_from(data["effective"])
    return AttachmentReceipt(**{**data, "settings": attachment_from(data["settings"])})


def decode_workspace(data: dict[str, Any]) -> Workspace:
    from .workspace_policy import settings

    return Workspace(**settings(data))


def decode_document(data: dict[str, Any]) -> Document:
    data = dict(data)
    if any(key.startswith("_") for key in data):
        raise ValueError("Project cannot supply derived runtime indexes.")
    if data.pop("metres_per_unit") != 1.0:
        raise ValueError("Project geometry must use canonical metres.")
    data["id"] = UUID(data["id"])
    data["entities"] = tuple(decode_entity(item) for item in data["entities"])
    data["workspaces"] = tuple(decode_workspace(item) for item in data["workspaces"])
    data["controls"] = tuple(control(item) for item in data.get("controls", ()))
    data["objects"] = tuple(object_codec.decode(item) for item in data.get("objects", ()))
    data["junctions"] = tuple(decode_junction(item) for item in data.get("junctions", ()))
    return restored_document(data)


def restored_document(data: dict[str, Any]) -> Document:
    if not data["workspaces"]:
        raise ValueError("Project has no workspace.")
    mirrors = mirror_fields(data)
    data.pop("mirror_accepted", None)
    data["guiding_surface"] = decode_guiding_surface(data)
    data["skin"] = skin_codec.decode(data.get("skin"))
    data["reconstruction"] = reconstruction_codec.decode(data.get("reconstruction"))
    data["editing_scope"] = reconstruction_codec.decode_scope(data.get("editing_scope"))
    assembly = assembly_codec.decode(data)
    document = Document(**(data | shortcut_codec.document_fields(data) | mirrors | assembly))
    require_layer_sources(document)
    return document


def require_layer_sources(document: Document) -> None:
    from anthroforge.core import guide_support
    from anthroforge.core.tissues import TissueVCP

    layers = document.guiding_surface
    for item in document.objects:
        for witness in guide_support.witnesses(item):
            layers.layer(witness.layer)
        if isinstance(item, TissueVCP) and guide_support.support(document, item) == layers.layers[-1].id:
            raise ValueError(f"Missing successor guide layer for {item.name}.")


def decode_guiding_surface(data: dict[str, Any]) -> GuidingSurface:
    state = data.get("guiding_surface", {})
    previous = data.get("skin", {})
    config = state if "draft_settings" in state else previous
    return GuidingSurface(
        layers=decode_checkpoints(state), active=state.get("active", ROOT),
        orphans=tuple(decode_orphan(r) for r in state.get("orphans", ())),
        incomplete=state.get("incomplete", False),
        reconciliation=state.get("reconciliation", "FAST"),
        previously_built=state.get("previously_built", bool(config.get("applied_draft"))),
        combined_passes=decode_passes(state),
        prior_passes=None if state.get("prior_passes") is None else decode_passes(state, "prior_passes"),
        checkpoints=tuple(Checkpoint(**row) for row in config.get("checkpoints", ())),
        **skin_builder_codec.upgrade(config),
    )


def decode_passes(state, key="combined_passes"):
    from anthroforge.core.guide_passes import CombinedPass

    items = []
    for row in state.get(key, ()):
        if not isinstance(row.get("member_ids"), (tuple, list)):
            raise ValueError("Expected a list of combined Qhull pass members.")
        items.append(CombinedPass(**(row | {"member_ids": tuple(row["member_ids"])})))
    return tuple(items)


def decode_orphan(row):
    points = tuple((k, tuple(tuple(p) for p in values)) for k, values in row["positions"])
    return DetachedSupport(row["id"], tuple(row["objects"]), points)


def decode_checkpoints(state):
    if "steps" in state:
        return tuple(GuideCheckpoint(**dict(row, stage=skin_codec.result(row["stage"]),
                                             sources=tuple(row["sources"])))
                                                 for row in state["steps"])
    if "layers" in state:
        if len(state["layers"]) > 1:
            raise ValueError("This project uses guide layers. Rebuild from the 0.6.0 project.")
        return tuple(GuideCheckpoint(row["id"], skin_codec.result(row["stage"]))
            for row in state["layers"])
    return (GuideCheckpoint(ROOT, skin_codec.result(state.get("scp", {}))),)


def read_package(path: Path, engine: GeometryEngine) -> tuple[Document, Resources]:
    archive = packed_project.Reader(path)
    data = json.loads(archive.read("manifest.json"))
    require_version(data)
    archive.packed = data["version"] in HISTORY_VERSIONS
    vcp_format.require(data["document"])
    document = decode_document(data["document"])
    resources = resource_storage.read(archive, data, engine)
    validate_resources(document, resources, engine)
    return document, resources


def validate_resources(document: Document, resources: Resources, engine: GeometryEngine) -> None:
    from .reconstruction_evidence import verify

    resources.require(document)
    skin_checkpoint_storage.require(document, resources)
    verify(document, resources)
    attachment_storage.restore_frame_hints(document, resources, engine)

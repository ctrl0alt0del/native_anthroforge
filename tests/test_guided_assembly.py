
import pytest

from anthroforge.application import assembly_manifest, storage
from anthroforge.core.document import Document
from anthroforge.core.entities import SCP


def mixed():
    root = SCP(name="Root")
    scene = storage.document_state(Document(entities=(root,)))
    scene["objects"] = [dict(kind="tissue", state=dict(id="old", name="Oblique"))]
    return scene, root


def test_mixed_archive_rejects_even_partial_skeleton_import():
    scene, root = mixed()
    assert assembly_manifest.mixed(scene)
    with pytest.raises(ValueError, match="Unsupported VCP format.*Oblique"):
        assembly_manifest.document(scene, [root.id], {})
    with pytest.raises(ValueError, match="Unsupported VCP format.*Oblique"):
        assembly_manifest.document(scene, ["old"], {})


def test_retained_incompatible_vcp_blocks_bone_extraction():
    scene, root = mixed()
    snapshot = dict(scene, reconstruction={})
    scene["reconstruction"] = dict(snapshots=[dict(id="scope", scene=snapshot)])
    scene["objects"] = []
    assert assembly_manifest.mixed(scene)
    with pytest.raises(ValueError, match="Unsupported VCP format.*scope.*Oblique"):
        assembly_manifest.document(scene, [root.id], {})

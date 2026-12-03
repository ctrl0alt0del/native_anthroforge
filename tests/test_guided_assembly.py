
import pytest

from anthroforge.application import assembly_manifest, storage
from anthroforge.core.document import Document
from anthroforge.core.entities import SCP


def mixed():
    root = SCP(name="Root")
    scene = storage.document_state(Document(entities=(root,)))
    scene["objects"] = [dict(kind="tissue", state=dict(id="old", name="Oblique"))]
    return scene, root


def test_mixed_archive_decodes_only_requested_skeleton():
    scene, root = mixed()
    assert assembly_manifest.mixed(scene)
    selected = assembly_manifest.document(scene, [root.id], {})
    assert selected.entities == (root,)
    assert not selected.objects
    with pytest.raises(ValueError, match="Unsupported VCP format.*Oblique"):
        assembly_manifest.document(scene, ["old"], {})


def test_legacy_vcp_in_another_retained_scene_is_allowed_for_bone_extraction():
    scene, root = mixed()
    snapshot = dict(scene, reconstruction={})
    scene["reconstruction"] = dict(snapshots=[dict(id="scope", scene=snapshot)])
    scene["objects"] = []
    assert assembly_manifest.mixed(scene)
    assert assembly_manifest.document(scene, [root.id], {}).entities == (root,)

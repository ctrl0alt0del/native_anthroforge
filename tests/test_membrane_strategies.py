"""Archive admission must fail before a project can replace the current session."""

from copy import deepcopy
from types import SimpleNamespace

import pytest

from anthroforge.application import vcp_format
from anthroforge.core.inflation_modes import DIRECT


def scene(mode="EDGE_BAND", source_kind="direct_membrane_1"):
    source = dict(kind=source_kind, state=dict(id="support", kind="PATCH"))
    side = dict(inflation=dict(mode=mode))
    part = dict(id="main", a=side, b=deepcopy(side))
    state = dict(name="Biceps", id="v42", source="support", parts=[part])
    return dict(objects=[dict(kind=vcp_format.GUIDED, state=state), source])


@pytest.mark.parametrize("mode", ["NORMAL", "LONGITUDINAL", "RADIAL", "FUTURE", "", None, []])
@pytest.mark.parametrize(
    "slot", ["authored", "rest_material", "intrinsic_material", "final_material"]
)
def test_unknown_inactive_side_rejected_with_context(mode, slot):
    data = scene()
    state = data["objects"][0]["state"]
    target = (
        state
        if slot == "authored"
        else state.setdefault(slot, dict(parts=deepcopy(state["parts"])))
    )
    target["parts"][0]["b"]["inflation"] = {} if mode is None else dict(mode=mode)
    nested = dict(reconstruction=dict(snapshots=[dict(id="left", scene=data)]))
    with pytest.raises(ValueError, match="left.*Biceps.*v42.*" + slot + ".*main.*B") as error:
        vcp_format.require(nested)
    assert (str(mode) if mode is not None else "missing") in str(error.value)


@pytest.mark.parametrize("mode", DIRECT)
def test_supported_direct(mode):
    vcp_format.require(scene(mode))


@pytest.mark.parametrize(
    "kind,mode",
    [("guide_membrane", "NORMAL"), ("guide_anchor", "RADIAL"), ("guide_fiber", "PROFILE")],
)
def test_preserved_sources(kind, mode):
    vcp_format.require(scene(mode, kind))
    with pytest.raises(ValueError, match="BETA"):
        vcp_format.require(scene("BETA", kind))


@pytest.mark.parametrize("extension", ["anthroforge", "anthroforgex"])
def test_read_before_adoption(tmp_path, monkeypatch, extension):
    from anthroforge.application import projects, storage

    target = tmp_path / f"refused.{extension}"
    write_archive(target)
    previous = object()
    session = SimpleNamespace(engine=None, file_lock=None, document=previous, path=None)
    monkeypatch.setattr(storage.resource_storage, "read", lambda *_: pytest.fail("read assets"))
    with pytest.raises(ValueError, match="Biceps.*NORMAL"):
        projects.open_project(session, str(target))
    assert session.document is previous and session.path is None
    storage.FileLock(target).close()


def write_archive(path):
    import json
    from zipfile import ZipFile

    from anthroforge.application import storage

    packed = path.suffix == ".anthroforgex"
    version = storage.QUEUE_HISTORY_VERSION if packed else storage.QUEUE_VERSION
    data = dict(format=storage.FORMAT, version=version, document=scene("NORMAL"))
    with ZipFile(path, "w") as archive:
        archive.writestr("manifest.json", json.dumps(data))


def test_project_selects_source_within_snapshot():
    main = scene("NORMAL", "guide_membrane")
    inside = scene("NORMAL")
    main["reconstruction"] = dict(snapshots=[dict(id="nested", scene=inside)])
    with pytest.raises(ValueError, match="nested.*Direct Membrane.*NORMAL"):
        vcp_format.require(main)


def test_retained_grid_restrictions():
    data = scene("SECTION_PROFILE", "guide_membrane")
    membrane = data["objects"][1]["state"]
    membrane.update(kind="LOFT", curves=[dict(curve="path")])
    fiber = dict(id="path", closed=False)
    data["objects"].append(dict(kind="guide_fiber", state=fiber))
    vcp_format.require(data)
    fiber["closed"] = True
    with pytest.raises(ValueError, match="Biceps.*SECTION_PROFILE"):
        vcp_format.require(data)


def test_unsupported_accepted_side_combination():
    data = scene("NORMAL", "guide_membrane")
    state = data["objects"][0]["state"]
    state["rest_material"] = dict(parts=deepcopy(state["parts"]), both_sides=True)
    with pytest.raises(ValueError, match="Biceps.*rest_material.*NORMAL"):
        vcp_format.require(data)

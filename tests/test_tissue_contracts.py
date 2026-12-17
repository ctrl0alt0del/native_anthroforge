"""Tissue model substitution, ownership, stage identity and strict storage contracts."""

import json
from dataclasses import replace

import pytest

from anthroforge.application import object_codec, storage
from anthroforge.application.resources import referenced
from anthroforge.application.transform_policy import require_object_transform
from anthroforge.core import anatomical_surfaces, tissue_policy
from anthroforge.core.construction import Curve, CurvePoint
from anthroforge.core.curve_engines import GeodesicSettings
from anthroforge.core.curve_uses import CurveUse
from anthroforge.core.document import Document
from anthroforge.core.entities import SCP
from anthroforge.core.fibers import Fiber
from anthroforge.core.guide_landmarks import GuideLandmark
from anthroforge.core.membranes import Membrane
from anthroforge.core.points import Anchor, Point
from anthroforge.core.results import EvaluationResult
from anthroforge.core.surfaces import Surface
from anthroforge.core.tissues import TissueVCP


def membrane_document():
    bone = SCP("Bone")
    rows = tuple(guide_curve(bone, y) for y in (0, 1))
    boundary = guide_curve(bone, 0, closed=True)
    uses = tuple(CurveUse(row.id) for row in rows)
    surface = Membrane(
        curves=uses,
        guide_interior=rows[0].points[0].guide,
        guide_boundaries=(CurveUse(boundary.id),),
    )
    tissue = TissueVCP(source=surface.id)
    return Document(entities=(bone,), objects=(*rows, boundary, surface, tissue)), tissue


def guide_curve(bone, y, closed=False):
    points = []
    for x, v in ((0, y), (1, y), (0.5, y + 0.25)):
        witness = GuideLandmark("guide", (0, 1, 2), (1, 0, 0), (x, v, 0), (bone.id,))
        points.append(CurvePoint(position=witness.position, guide=witness))
    return Fiber(tuple(points), engine_settings=GeodesicSettings(), closed=closed)


def test_anchor_and_membrane_preserve_generic_source_contracts():
    bone = SCP("Bone")
    point = Point(guide=guide_curve(bone, 0).points[0].guide)
    anchor = Anchor(source=point.id, guide=point.guide)
    document, tissue = membrane_document()
    assert isinstance(anchor, Point)
    assert isinstance(document.object(tissue.source), Surface)
    assert tissue.id in document.registry.anatomy
    assert tissue.id not in document.registry.construction
    assert document.registry.consumers[tissue.source] == {tissue.id}


def test_closed_rails_disallow_station_profiles_even_on_inactive_sides():
    document, tissue = membrane_document()
    surface = document.object(tissue.source)
    records = dict(document.registry.records)
    assert "SECTION_PROFILE" in tissue_policy.inflation_modes(surface, records)
    for use in surface.curves:
        records[use.curve] = replace(records[use.curve], closed=True)
    assert "SECTION_PROFILE" not in tissue_policy.inflation_modes(surface, records)
    part = tissue.parts[0]
    b = replace(part.b, inflation=replace(part.b.inflation, mode="SECTION_PROFILE"))
    with pytest.raises(ValueError, match="SECTION_PROFILE"):
        tissue_policy.validate(replace(tissue, parts=(replace(part, b=b),)), records)


def test_point_only_document_needs_no_dummy_scp():
    point = Point(position=(1, 2, 3))
    document = Document(objects=(point,))
    assert document.object(point.id) is point
    assert not document.registry.anatomy


def test_guided_surface_rejects_an_ordinary_rail():

    document, tissue = membrane_document()
    first = document.objects[0]
    unbound = Curve(first.points, id=first.id)
    with pytest.raises(ValueError, match="GEODESIC"):
        replace(document, objects=(unbound, *document.objects[1:]))


def test_tissue_rejects_generic_surface_until_attached_conversion():
    document, tissue = membrane_document()
    original = document.object(tissue.source)
    generic = Surface(id=original.id, curves=original.curves)
    with pytest.raises(ValueError, match="Anchor, Fiber or Membrane"):
        replace(document, objects=(*document.objects[:-2], generic, tissue))


def test_classification_preserves_settings_and_guide_support():
    from anthroforge.core.guide_support import support

    document, tissue = membrane_document()
    fat = replace(tissue, classification="FAT")
    changed = replace(document, objects=(*document.objects[:-1], fat))
    assert changed.object(fat.id).parts == tissue.parts
    assert support(changed, fat) == support(document, tissue)
    with pytest.raises(ValueError, match="derived"):
        require_object_transform(fat)


def test_guided_tissues_reject_the_retired_stacking_parameter():
    document, tissue = membrane_document()
    for source in (document.objects[0].id, tissue.source):
        with pytest.raises(TypeError, match="stacking"):
            replace(tissue, source=source, stacking=True)


def test_final_provider_never_uses_the_display_fallback():
    document, tissue = membrane_document()
    previous = EvaluationResult(asset="accepted-final", status="failed")
    failed = replace(tissue, result=EvaluationResult(asset="own-only"), final_result=previous)
    assert anatomical_surfaces.result(failed, "TISSUE_FINAL") is previous
    assert anatomical_surfaces.result(failed, "TISSUE_FINAL").asset != failed.result.asset
    with pytest.raises(ValueError, match="requested"):
        anatomical_surfaces.reference(tissue.id, document.registry.records, "SCP_GEOMETRY")


def test_tissue_results_are_all_owned_by_document_resources():
    from anthroforge.core.tissue_base import TissueBaseState

    document, tissue = membrane_document()
    states = {
        name: EvaluationResult(asset=name)
        for name in ("base_result", "rest_result", "intrinsic_result", "final_result")
    }
    tissue = replace(tissue, base_state=TissueBaseState("SURFACE"), **states)
    changed = replace(document, objects=(*document.objects[:-1], tissue))
    assert referenced(changed)["meshes"] == set(states) | {"guide"}


def test_typed_tissue_records_round_trip_without_runtime_handles():
    document, tissue = membrane_document()
    for item in document.objects:
        encoded = json.loads(json.dumps(object_codec.encode(item)))
        assert object_codec.decode(encoded) == item
    assert object_codec.encode(tissue)["kind"] == "layered_vcp_3"


def test_project_reader_accepts_the_supported_container_versions():
    assert sorted(storage.READ_VERSIONS) == list(range(16, 26))
    for version in storage.READ_VERSIONS:
        storage.require_version({"format": storage.FORMAT, "version": version})
    for version in (15, 26):
        with pytest.raises(ValueError):
            storage.require_version({"format": storage.FORMAT, "version": version})


def test_tissue_codec_rejects_retired_record_kind_even_with_current_fields():
    _, tissue = membrane_document()
    retired = dict(object_codec.encode(tissue), kind="layered_vcp_1")
    with pytest.raises(ValueError, match="Unsupported VCP format"):
        object_codec.decode(retired)

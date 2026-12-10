from dataclasses import replace

import pytest

from anthroforge.application.storage import decode_document, document_state
from anthroforge.core.assembly import ExternalReference, ImportProvenance, ReferenceUse
from anthroforge.core.construction import Curve, CurvePoint
from anthroforge.core.graph_records import owned, references, rewritten
from anthroforge.core.numeric_properties import PropertyRef
from anthroforge.core.surface_references import SurfaceReference
from anthroforge.core.tissue_constraints import TissueConstraint
from tests.test_tissue_contracts import membrane_document


def declared_document():
    """A tissue whose goal reads the Final surface of a tissue another project owns."""
    document, tissue = membrane_document()
    capture = dict(binding_asset="binding", material_asset="material", topology="topology")
    final = SurfaceReference("external", "TISSUE_FINAL")
    goal = TissueConstraint(id="goal", mask="ALL", reference=final, **capture)
    tissue = replace(tissue, id="anchor", constraints=(goal,))
    use = ReferenceUse(tissue.id, "constraint", "final", "TISSUE_FINAL", ("constraints", "@goal"))
    ref = ExternalReference("external", "project", "muscle", 3, "Muscle", "TISSUE", (use,))
    guides = document.guiding_surface.with_successor(document.guiding_surface.layers[-1].id)
    objects = (*document.objects[:-1], tissue)
    return replace(document, objects=objects, external_references=(ref,), guiding_surface=guides)


def test_declared_external_is_not_a_placeholder_scene_object():
    document = declared_document()
    assert "anchor" in document.registry.records and "external" not in document.registry.records
    with pytest.raises(ValueError, match="Resolve imported reference"):
        document.object("external")
    with pytest.raises(ValueError):
        replace(document, external_references=())


def test_external_kind_does_not_fabricate_surface_capability():
    document = declared_document()
    invalid = replace(document.external_references[0], kind="CURVE")
    with pytest.raises(ValueError, match="surface"):
        replace(document, external_references=(invalid,))


def test_provenance_and_unresolved_relationships_round_trip():
    document = declared_document()
    provenance = ImportProvenance("batch", "project", 3, "digest", "Source", (("old", "anchor"),))
    document = replace(document, imports=(provenance,))
    restored = decode_document(document_state(document))
    assert restored.external_references == document.external_references
    assert restored.imports == document.imports
    assert restored.objects == document.objects


def test_typed_remap_preserves_text_and_rewrites_owned_points_and_references():
    curve = Curve((CurvePoint(id="p"), CurvePoint(id="q")), id="curve", name="p", parent="bone")
    mapping = {key: "copy-" + key for key in owned(curve)} | {"bone": "target"}
    copied = rewritten(curve, mapping)
    assert owned(copied) == {"copy-curve", "copy-p", "copy-q"}
    assert copied.name == "p" and copied.parent == "target"
    assert [(r.relationship, r.target) for r in references(copied)] == [("parent", "target")]


def test_property_components_remap_without_rewriting_formula_text():
    reference = PropertyRef("curve", ("points", "@p", "position"), 2)
    assert rewritten(reference, {"curve": "c", "p": "p2"}) == PropertyRef(
        "c", ("points", "@p2", "position"), 2
    )

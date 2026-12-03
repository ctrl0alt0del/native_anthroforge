from threading import Event

from anthroforge.application import assembly_candidate, assembly_source, storage
from tests.test_assembly_mapping import prepared
from tests.test_assembly_repair import missing_import, resolve
from tests.test_tissue_workflow import assembly
from tests.test_variants import variant


def test_imported_guided_tissue_has_no_external_bone_binding(session, tmp_path):
    bone, _, tissue = assembly(session)
    path = tmp_path / "tissue.anthroforge"
    storage.atomic_save(path, session.document, session.resources)
    source = assembly_source.inspect(str(path), Event())
    candidate = prepared(session, source, [tissue], {"guide_strategy": "map", "destination_layer": "root"})
    session.begin()
    assembly_candidate.install(session, candidate)
    session.commit()
    session.wait()
    copied = session.document.object(candidate.identities[tissue])
    assert copied.source in candidate.identities.values()
    assert all(r.source_entity != bone for r in candidate.references)


def test_variant_repairs_its_copied_references_without_changing_original(session, tmp_path):
    bone, construction = missing_import(session, tmp_path)
    previous = session.document.external_references
    subject = session.command("primitive.from_curves", curves=[construction], kind="BODY", parent=bone)
    session.wait()
    variant(session, subject)
    references = [r for r in session.document.external_references if r not in previous]
    assert references and all(
        u.owner in session.document.editing_scope.editable for r in references for u in r.uses
    )
    resolve(session, {r.id: dict(action="map", target=bone) for r in references})
    session.wait()
    assert all(r in session.document.external_references for r in previous)
    session.command("variant.leave")
    assert session.document.external_references == previous

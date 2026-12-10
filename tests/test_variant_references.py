from threading import Event

from anthroforge.application import assembly_candidate, assembly_source, storage
from tests.test_assembly_mapping import prepared
from tests.test_tissue_workflow import assembly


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

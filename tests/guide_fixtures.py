"""Retained attachment records from before per-checkpoint RigidRBF migration."""

import json
from dataclasses import replace

from anthroforge.application import skin_assets


def legacy_reference(session, row):
    asset = session.resources.skin[row.stage.attachment]
    info = json.loads(asset.metadata)
    info.pop("rigidrbf")
    info.pop("contributor_keys")
    arrays = dict(asset.arrays)
    arrays.pop("rigidrbf_contributors")
    legacy = skin_assets.create(arrays, info)
    session.resources.skin[legacy.digest] = legacy
    return replace(row, rigidrbf=False, stage=replace(row.stage, attachment=legacy.digest))


def legacy_guides(session):
    guide = session.document.guiding_surface
    rows = tuple(legacy_reference(session, row) for row in guide.layers)
    session.replace_document(guiding_surface=replace(guide, layers=rows))

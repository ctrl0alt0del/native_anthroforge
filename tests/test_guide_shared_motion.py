"""Rigid motion must appear once in a weighted guide, including saved 0.4.6 definitions."""

import json
from dataclasses import replace
from threading import Event

import numpy as np
import pytest

from anthroforge.application import guide_attachment_transport, guiding_surface, skin_assets
from tests.test_guide_multiple_attachments import retain, two_bones


def definition(session, legacy):
    request, shell, payload = two_bones(session)
    asset = retain(session, request, shell, payload)
    if legacy:
        info = json.loads(asset.metadata)
        info["schema"] = 2
        info.pop("offset_transport")
        for source in info["sources"]:
            source.pop("frame")
            source.pop("bounds")
        asset = skin_assets.create(dict(asset.arrays), info)
    return request, shell, asset


def transformed(request, session, matrix):
    rows = []
    for item in session.document.entities:
        changed = (matrix @ np.asarray(item.matrix).reshape(4, 4)).ravel()
        rows.append(replace(item, matrix=tuple(changed)))
    doc = replace(session.document, entities=tuple(rows))
    capture = guiding_surface.capture(session.engine, doc, session.resources, 0)
    return replace(request, document=doc, capture=capture)


@pytest.mark.parametrize("backend", ["cpu", "cuda"])
@pytest.mark.parametrize("legacy", [False, True])
def test_rigid_transform_of_all_sources_moves_each_point_once(
    session, monkeypatch, backend, legacy
):
    monkeypatch.setenv("ANTHROFORGE_ATTACHMENT_BACKEND", backend)
    request, shell, asset = definition(session, legacy)
    matrix = np.asarray(session.engine.transform([0.1, -0.3, 0.4, 15, -25, 42, 1, 1, 1])).reshape(
        4, 4
    )
    edited = transformed(request, session, matrix)
    candidate = guide_attachment_transport.transported(edited, asset, Event())
    expected = shell.array(0) @ matrix[:3, :3].T + matrix[:3, 3]
    np.testing.assert_allclose(candidate.array(0), expected, rtol=0, atol=1e-12)
    np.testing.assert_array_equal(candidate.array(3), shell.array(3))

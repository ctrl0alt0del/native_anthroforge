"""Graph control channels (specification_052 Q51): every control's displacement and section scale
are numeric properties; a write stores a sparse authored value and rebuilds the bone, and a
driver writes them through the same path."""

from dataclasses import asdict

import numpy as np
import pytest

from anthroforge.core.numeric_properties import PropertyRef
from tests.conftest import wait_for_geometry
from tests.graph_fixtures import add_graph
from tests.test_driving_formulas import driver


def channel(entity, key, field):
    return asdict(PropertyRef(entity, ("construction", "controls", key.text(), field)))


def vertices(session, entity):
    item = session.document.entity(entity)
    return np.array(session.assets[item.result.asset].mesh.array(0))


def settle(session, entity):
    wait_for_geometry(session, entity)
    session.wait()


def test_every_control_has_displacement_and_scale_channels(session):
    entity = add_graph(session, "branched")
    keys = session.document.entity(entity).construction.keys
    found = session.command("property.discover", target=entity)
    paths = {tuple(row["reference"]["path"]) for row in found}
    for key in keys:
        for field in ("dx", "dy", "dz", "scale"):
            assert ("construction", "controls", key.text(), field) in paths
    first = channel(entity, keys[0], "scale")
    assert session.command("property.get", reference=first)["value"] == 1.0


def test_a_channel_write_is_sparse_rebuilds_and_undoes(session):
    entity = add_graph(session, "branched")
    key = session.document.entity(entity).construction.keys[0]
    before = vertices(session, entity)
    session.command("property.set", reference=channel(entity, key, "dz"), value=0.1)
    settle(session, entity)
    rows = session.document.entity(entity).construction.controls
    assert rows == ((key, (0.0, 0.0, 0.1, 0.0, 0.0, 0.0, 1.0, 1.0, 1.0)),)
    assert not np.allclose(vertices(session, entity), before)
    session.command("property.set", reference=channel(entity, key, "dz"), value=0.0)
    assert session.document.entity(entity).construction.controls == ()
    session.command("undo")
    session.command("undo")
    settle(session, entity)
    assert np.allclose(vertices(session, entity), before)


def test_a_channel_of_a_missing_control_is_refused(session):
    entity = add_graph(session, "branched")
    path = ("construction", "controls", "k999999", "dx")
    with pytest.raises(ValueError, match="k999999 is not in the built graph"):
        session.command("property.get", reference=asdict(PropertyRef(entity, path)))


def test_a_driver_writes_the_authored_channel(session):
    entity = add_graph(session, "branched")
    key = session.document.entity(entity).construction.keys[1]
    target = channel(entity, key, "scale")
    driver(session, entity, "1.25", path=target)
    session.wait()
    settle(session, entity)
    assert session.command("property.get", reference=target)["value"] == pytest.approx(1.25)
    assert dict(session.document.entity(entity).construction.controls)[key][6] == 1.25

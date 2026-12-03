"""Retired FIELD authoring is unavailable; legacy persistence has separate coverage."""

import pytest

from anthroforge.application import painting_consumers
from tests.test_skin_fit_jobs import fit, setup


@pytest.mark.parametrize(
    "operation",
    [
        "skin.envelope.reset",
        "skin.collagen.set",
        "skin.collagen.fill",
        "skin.collagen.clear",
        "skin.collagen.paint.commit",
        "skin.inspect.paint",
        "skin.inspect.status",
        "skin.inspect.cancel",
    ],
)
def test_removed_field_operations_cannot_mutate_or_submit_work(session, operation):
    before = session.document, session.history.cursor
    with pytest.raises(ValueError, match="Unknown operation"):
        session.command(operation)
    assert (session.document, session.history.cursor) == before
    assert not session.scheduler.blocked


def test_collagen_is_not_an_available_painting_consumer():
    with pytest.raises(ValueError, match="Unknown painting consumer"):
        painting_consumers.consumer("collagen")


@pytest.mark.parametrize("values", [dict(gap_strength=0.2), dict(collagen_mode="UNIFORM")])
def test_field_contributor_parameters_are_rejected(session, assembly, values):
    before = session.document
    with pytest.raises(ValueError, match="Unknown skin contributor settings"):
        session.command("skin.contributor.configure", owner=assembly[0], values=values)
    assert session.document == before


def test_fit_inspection_exposes_active_bones_and_moving_accuracy(session):
    from anthroforge.application import skin_fit_results

    result = fit(session, setup(session))
    report = skin_fit_results.inspect(session, result.id)["report"]
    assert report["active_bones"] == 1
    expected = max(r["moving_p95_percent_height"] for r in report["rows"] if not r["training"])
    assert report["moving_validation_p95"] == expected

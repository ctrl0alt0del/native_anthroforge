"""Generated-point references retain their parameter meaning across all writers."""

import numpy as np
import pytest

from tests.test_driving_formulas import driver, reference
from tests.test_parametric_curves import create


def resize(session, curve, count, operation="curve.parametric.configure"):
    if operation == "curve.parametric.configure":
        session.command(operation, curve=curve, changes=dict(resolution=count))
    else:
        session.command(operation, reference=reference(curve), value=count)


def point_formula(session, curve, input_reference):
    point = session.document.object(curve).points[-1].id
    ref = reference(curve, ("points", "@" + point, "radius"))
    other = session.command("curve.create")
    session.wait(5)
    if input_reference:
        return driver(session, other, "floor(r)", inputs=[dict(name="r", property=ref)])
    return driver(session, curve, "value", value=1.0, path=ref)


@pytest.mark.parametrize("input_reference", [True, False])
@pytest.mark.parametrize("enabled", [True, False])
def test_formula_point_targets_and_inputs_lock_until_reference_removed(
    session, input_reference, enabled
):
    curve = create(session, resolution=5)
    key, formula = point_formula(session, curve, input_reference)
    session.command(
        "driver.formula.update", driver=key, formula=formula, changes=dict(enabled=enabled)
    )
    with pytest.raises(ValueError, match="generated-point formula references"):
        resize(session, curve, 9)
    session.command("driver.formula.remove", driver=key, formula=formula)
    resize(session, curve, 9)
    session.wait(5)
    assert len(session.document.object(curve).points) == 9


def assert_retained(before, after):
    assert before[0].points == after[0].points
    assert before[0].engine_settings == after[0].engine_settings
    np.testing.assert_array_equal(before[1], after[1])


def path_snapshot(session, curve):
    item = session.document.object(curve)
    return item, session.resources.paths[item.result.asset].path.array().copy()

"""Helpers shared by the desktop acceptance tools: settling, timing and a graph SCP subject."""

from pathlib import Path
from time import perf_counter

import numpy as np
from PySide6.QtTest import QTest

GRAPHS = Path(__file__).resolve().parents[1] / "examples" / "graphs"


def settle(controller):
    """Wait until calculation and publication finish, or fail after about four seconds."""
    for _ in range(400):
        QTest.qWait(10)
        if not controller.session.scheduler.blocked and not controller.render_model.pending:
            QTest.qWait(100)
            return
    raise AssertionError("Editor did not finish calculation/publication.")


def measure(call, repeats=9):
    values = []
    for _ in range(repeats):
        start = perf_counter()
        call()
        values.append((perf_counter() - start) * 1000)
    return dict(
        mean_ms=float(np.mean(values)), median_ms=float(np.median(values)), samples_ms=values
    )


def graph_subject(session, parent="", name="", fixture="capsule"):
    """A graph SCP from the shipped fixtures, the subject for tools that need any SCP."""
    path = str(GRAPHS / f"{fixture}.afgraph")
    target = session.command("import", path=path, parent=parent, name=name)
    session.wait(10)
    return target["entity_id"]


def source_curve(controller, key):
    """The standalone curve a tool edits; SCPs have no guide curves since 0.5.2."""
    return controller.session.document.object(key)

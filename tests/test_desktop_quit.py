"""The desktop application quits once its windows are closed, whichever order the main window and
the graph SCP editor close in. A shown-then-hidden editor window used to keep Qt running with no
window at all, which also held the portable build folder open."""

import json
import os
import subprocess
import sys

import pytest

ORDERS = ("main-first", "editor-first", "reopen", "unsaved")


@pytest.mark.parametrize("order", ORDERS)
def test_closing_every_window_quits(order):
    environment = dict(os.environ, QT_QPA_PLATFORM="offscreen")
    probe = [sys.executable, "-m", "tests.desktop_quit_probe", order]
    run = subprocess.run(probe, capture_output=True, text=True, env=environment, timeout=180)
    lines = [line for line in run.stdout.splitlines() if line.startswith("{")]
    assert run.returncode == 0 and lines, run.stdout[-2000:] + run.stderr[-2000:]
    assert json.loads(lines[-1])["warnings"] == []

"""Desktop open failures must surface the strategy and retain the current session."""

from anthroforge.desktop import project_actions
from tests.test_membrane_strategies import write_archive
from tests.test_point_placement import controller as controller


def test_desktop_refuses_retired_direct_strategy(controller, tmp_path):
    target = tmp_path / "retired.anthroforgex"
    write_archive(target)
    session = controller.session
    previous = session.document, session.path, session.history, session.resources
    project_actions.start_open(controller, str(target))
    session.wait()
    assert (session.document, session.path, session.history, session.resources) == previous
    assert not session.waiting_save and not controller.project_view.temporary_locks
    assert "Cannot open project" in controller.message
    assert "Biceps" in controller.message and "NORMAL" in controller.message

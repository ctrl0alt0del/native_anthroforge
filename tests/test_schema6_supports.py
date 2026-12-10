"""New authored support intent round trips without recomputing accepted resources."""

import json
from zipfile import ZipFile

import pytest

from tests.test_fiber_creation import bind, scene


def write_legacy(source, target, version):
    with ZipFile(source) as original, ZipFile(target, "w") as converted:
        for name in original.namelist():
            data = original.read(name)
            if name == "manifest.json":
                state = json.loads(data)
                state["version"] = version
                for row in state["document"]["objects"]:
                    row["state"].pop("support_policy", None)
                data = json.dumps(state).encode()
            converted.writestr(name, data)


def test_older_projects_are_refused_with_the_last_build_that_opens_them(session, tmp_path):
    target, source = scene(session)
    bind(session, target, source)
    saved, legacy = tmp_path / "current.anthroforge", tmp_path / "legacy.anthroforge"
    session.command("save", path=str(saved), blocked_policy="wait")
    before = session.document
    for version in (4, 15):
        write_legacy(saved, legacy, version)
        with pytest.raises(ValueError, match="AnthroForge 0.5.1 or earlier"):
            session.command("open", path=str(legacy))
        assert session.document is before

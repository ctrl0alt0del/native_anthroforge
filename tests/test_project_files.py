"""Windows project replacement must use the exact path while snapshots remain open."""

import os

import pytest

from anthroforge.application import project_files


@pytest.mark.parametrize("padding", range(4))
def test_rename_has_its_own_utf16_terminator(tmp_path, padding):
    target = tmp_path / ("Tissué-" + "x" * padding + ".anthroforgex")
    record = project_files.rename_record(target)
    name = str(target.resolve()).encode("utf-16-le")
    assert record.length == len(name)
    assert bytes(record.name) == name + b"\0\0"


@pytest.mark.skipif(os.name != "nt", reason="Windows FileRenameInfoEx")
def test_shared_replacement_updates_only_the_requested_file(tmp_path):
    import _winapi

    for padding in range(4):
        source = tmp_path / "new.tmp"
        source.write_bytes(b"new")
        target = tmp_path / ("Tissué-" + "x" * padding + ".anthroforgex")
        target.write_bytes(b"old")
        handle = _winapi.CreateFile(str(target), 0x80000000, 7, 0, 3, 0, 0)
        try:
            project_files.replace_shared(source, target)
            assert target.read_bytes() == b"new"
            assert len(list(tmp_path.iterdir())) == padding + 1
        finally:
            _winapi.CloseHandle(handle)

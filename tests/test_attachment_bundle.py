"""Check the CUDA notice shipped with cached and fresh attachment builds."""

from pathlib import Path

import pytest


@pytest.fixture
def bundle(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "tools"))
    import attachment_bundle

    monkeypatch.setenv("AF_ATTACHMENT_BUILD", str(tmp_path))
    monkeypatch.setenv("AF_CUDA_ROOT", str(tmp_path / "requested"))
    monkeypatch.delenv("AF_CUDA_LICENSE", raising=False)
    return attachment_bundle


def write_notice(toolkit, content):
    toolkit.mkdir()
    notice = toolkit / "LICENSE"
    notice.write_bytes(content)
    return notice


@pytest.mark.parametrize("cache_type", ["FILEPATH", "STRING"])
def test_package_uses_configured_compiler_notice(bundle, tmp_path, cache_type):
    sdk = tmp_path / "cached toolkit=12.8"
    notice = write_notice(sdk, b"matching notice\r\n")
    write_notice(tmp_path / "requested", b"different toolkit")
    compiler = sdk / "bin/nvcc.exe"
    cache = f"CMAKE_CUDA_COMPILER:{cache_type}={compiler}\n"
    (tmp_path / "CMakeCache.txt").write_text(cache, encoding="utf-8")
    bundle.copy_notices(tmp_path)
    assert (tmp_path / "NVIDIA-CUDA-LICENSE.txt").read_bytes() == notice.read_bytes()
    notice.unlink()
    with pytest.raises(FileNotFoundError) as failure:
        bundle.copy_notices(tmp_path)
    assert str(notice) in str(failure.value)


def test_prebuilt_runtime_and_explicit_notice(bundle, tmp_path, monkeypatch):
    notice = write_notice(tmp_path / "requested", b"toolkit")
    assert bundle.cuda_license() == notice
    override = tmp_path / "supplied.txt"
    override.write_bytes(b"provided notice")
    monkeypatch.setenv("AF_CUDA_LICENSE", str(override))
    assert bundle.cuda_license() == override

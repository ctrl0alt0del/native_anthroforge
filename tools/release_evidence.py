"""Bind regression results and native build outputs to the candidate payload."""

import hashlib
import json
import re
import sys
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

CANARIES = {
    "test_guided_paths.test_nearby_guide_path_stops_before_traversing_distant_surface",
    "test_assembly_edit_persistence.test_same_support_import_reopens_with_editable_retained_path",
    "test_fiber_mirror_assignment.test_reflected_support_assignment_keeps_instance_edits_read_only",
    "test_assembly_support_aliases."
    "test_assembly_maps_two_explicit_supports_to_one_without_duplicates",
}


def version_number(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", value):
        raise ValueError(f"Invalid application release version {value!r}")
    return value


def archive_name(version):
    return f"AnthroForge-{version_number(version)}-source.zip"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inventory(app):
    if not (app / "AnthroForge.exe").is_file():
        raise ValueError(f"Missing executable in {app}")
    return {p.relative_to(app).as_posix(): digest(p) for p in app.rglob("*") if p.is_file()}


def fingerprint(folder, version, archive_folder=None):
    archive = (archive_folder or folder) / archive_name(version)
    return dict(application=inventory(folder / "AnthroForge.dist"), source_sha256=digest(archive))


def record_test_inputs(rc, version):
    files = fingerprint(rc / "payload", version)
    if inventory(rc / "Relocated App") != files["application"]:
        raise ValueError("Relocated acceptance inputs differ from the staged application.")
    (rc / "test-inputs.json").write_text(json.dumps(files), encoding="utf-8")


def suite(path, required=()):
    cases = ElementTree.parse(path).findall(".//testcase")
    failed = any(c.find("failure") is not None or c.find("error") is not None for c in cases)
    if not cases or failed:
        raise ValueError(f"Empty or failing suite in {path}")
    passed = [c for c in cases if c.find("skipped") is None and c.get("status") != "notrun"]
    names = {c.get("classname", "").split(".")[-1] + "." + c.attrib["name"] for c in passed}
    missing = set(required) - names
    if not passed or missing:
        raise ValueError(f"Missing passing regression checks in {path}: {sorted(missing)}")
    return dict(passed=len(passed), skipped=len(cases) - len(passed), report_sha256=digest(path))


def built_binaries(rc):
    builds = rc / "src/build"
    native = ("af_native.dll", "af_viewport.dll", "af_profiler.dll", "libomp.dll")
    paths = [builds / "dev/bin" / name for name in native]
    if (rc / "src/native/attachment_math").is_dir():
        from attachment_bundle import FILES

        paths.extend(builds / "attachment-cuda" / name for name in FILES)
    return paths


def native_evidence(rc, runtime, commit):
    identity = json.loads((runtime / "build.json").read_bytes())
    if identity != dict(revision=commit, tracked_changes=False, packaged=True):
        raise ValueError(f"Packaged identity disagrees with qualified commit {commit}: {identity}")
    paths = built_binaries(rc)
    if {p.name for p in (runtime / "bin").iterdir()} != {p.name for p in paths}:
        raise ValueError("Runtime binary inventory differs from the expected build outputs.")
    for built in paths:
        if digest(built) != digest(runtime / "bin" / built.name):
            raise ValueError(f"Packaged file differs from fresh build: {built.name}")
    return identity


def portable_evidence(rc, version):
    path = rc / "portable/portable-check.json"
    report = json.loads(path.read_bytes())
    app = rc / "Relocated App"
    if report["passed"] is not True or report["native_window_verified"] is not True:
        raise ValueError("Packaged desktop acceptance did not pass.")
    if Path(report["executable"]) != app / "AnthroForge.exe":
        raise ValueError("Portable report is for a different executable.")
    if Path(report["doctor"]["native"]["path"]) != app / "anthroforge/_runtime/bin/af_native.dll":
        raise ValueError("Portable doctor loaded an unexpected native library.")
    if report["doctor"]["application"] != version:
        raise ValueError("Packaged application version differs from project metadata.")
    return digest(path)


def evidence(rc, revision):
    payload, version = rc / "payload", revision["version"]
    runtime = payload / "AnthroForge.dist/anthroforge/_runtime"
    with ZipFile(payload / archive_name(version)) as archive:
        if bad := archive.testzip():
            raise ValueError(f"Damaged source archive member: {bad}")
    return dict(
        native_build=native_evidence(rc, runtime, revision["commit"]),
        ctest=suite(rc / "native.xml"),
        pytest=suite(rc / "pytest.xml", CANARIES),
        packaged_desktop=portable_evidence(rc, version),
    )


if __name__ == "__main__":
    record_test_inputs(Path(sys.argv[1]), sys.argv[2])

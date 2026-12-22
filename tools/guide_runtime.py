"""Build the batch runtime from the checksum-verified 0.5.3 private bundle."""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import zipfile
from importlib.metadata import distribution
from pathlib import Path

from avbd_bundle import NATIVE, TOOLS, copy_file, file_records
from avbd_reuse import verify
from avbd_sources import notices

BASE = "5a4e031df8b6f1e144971324931c0d9e227155dd6bacada3c6c8efeb709a96ec"
CUDA = Path("tools/experiments/avbd_envelope")
PATCH = TOOLS / "avbd-contact-cache.patch"
SOLVER = "af_instant_solver_resident.exe"
REMESH = "guide_isotropic.exe"
IGL = Path("python/Lib/site-packages/igl")


def extract(base, work):
    archive = base / "avbd-sources.zip"
    with archive.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != BASE:
            raise ValueError("Expected the 0.5.3 solver source archive.")
    with zipfile.ZipFile(archive) as stream:
        stream.extractall(work)
    source = work / "avbd"
    for line in PATCH.read_text().splitlines():
        if line.startswith("--- a/"):
            path = source / line[6:]
            path.write_text(path.read_text(), newline="\n")
    subprocess.run(["git", "apply", "--ignore-space-change", str(PATCH)], cwd=source, check=True)
    copy_file(TOOLS / "guide_isotropic.cpp", source / "tools/guide_isotropic.cpp")
    return source


def solver_environment(source):
    # The archived CMake files include three uncollapsed parent directories.
    # Prefer the same pinned headers at their short paths within MSVC's limit.
    deps = source / "build/dev/_deps"
    roots = [deps / "af_query_cgal-src/include", deps / "af_query_boost-src"]
    flags = " ".join(f'/I"{path}"' for path in roots)
    return dict(os.environ, CL=f'{flags} {os.getenv("CL", "")}')


def compile_solver(work, source):
    nvcc = Path(os.environ.get("AF_CUDA_ROOT") or os.environ["CUDA_PATH"]) / "bin/nvcc.exe"
    out = work / "cuda"
    setup = ["cmake", "-G", "Ninja", "-S", source / CUDA, "-B", out, "-DAF_TRIAL_CUDA=ON",
             "-DBUILD_TESTING=OFF", "-DCMAKE_CUDA_ARCHITECTURES=89", "-DCMAKE_BUILD_TYPE=Release",
             "-DCMAKE_CXX_COMPILER=cl.exe", f"-DCMAKE_CUDA_COMPILER={nvcc}"]
    subprocess.run(setup, check=True)
    build = ["cmake", "--build", out, "--target", Path(SOLVER).stem, "-j", "4"]
    subprocess.run(build, check=True, env=solver_environment(source))
    return out


def compile_native(work, source, includes):
    out = compile_solver(work, source)
    args = ["cl", "/nologo", "/EHsc", "/bigobj", "/O2", "/std:c++20", "/DNDEBUG",
            "/DCGAL_DISABLE_GMP=1", "/DCGAL_NO_GMP=1", "/permissive-", "/Zc:__cplusplus",
            f"/I{includes}/CGAL-6.1.1/include", f"/I{includes}/boost_1_89_0",
            source / "tools/guide_isotropic.cpp", f"/Fe:{REMESH}"]
    subprocess.run(args, check=True, cwd=out)
    return out


def install_igl(target):
    wheel = distribution("libigl")
    if wheel.version != "2.6.3":
        raise ValueError("Use libigl 2.6.3 with the embedded CPython 3.12 runtime.")
    for name in ("__init__.py", "pyigl_core.pyd"):
        copy_file(wheel.locate_file("igl/" + name), target / IGL / name)
    licenses = wheel.locate_file("libigl-2.6.3.dist-info/licenses")
    shutil.copytree(licenses, target / IGL / "licenses")
    metadata = target / "python.json"
    data = json.loads(metadata.read_text())
    data["distributions"]["libigl"] = wheel.version
    metadata.write_text(json.dumps(data, indent=2))
    notices(target)
    return data


def archive_sources(base, source, target):
    with zipfile.ZipFile(base / "avbd-sources.zip") as original:
        with zipfile.ZipFile(target / "avbd-sources.zip", "w", zipfile.ZIP_DEFLATED) as archive:
            for name in original.namelist():
                archive.write(source.parent / name, name)
            archive.write(source / "tools/guide_isotropic.cpp", "avbd/tools/guide_isotropic.cpp")


def assemble(base, source, binaries, target):
    manifest = json.loads((base / "manifest.json").read_text())
    verify(base, manifest)
    shutil.copytree(base, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    for name in (SOLVER, REMESH):
        copy_file(binaries / name, target / NATIVE / name)
    archive_sources(base, source, target)
    manifest.update(install_igl(target))
    manifest["required"] += [(NATIVE / REMESH).as_posix(), (IGL / "pyigl_core.pyd").as_posix()]
    manifest.update(guide_runtime=1, cache_patch=hashlib.sha256(PATCH.read_bytes()).hexdigest(),
                    files=file_records(target))
    (target / "manifest.json").write_text(json.dumps(manifest, indent=2))
    verify(target, manifest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("work", type=Path)
    parser.add_argument("includes", type=Path)
    args = parser.parse_args()
    work = args.work.resolve()
    work.mkdir(parents=True)
    source = extract(args.base.resolve(), work / "sources")
    binaries = compile_native(work, source, args.includes.resolve())
    assemble(args.base.resolve(), source, binaries, work / "bundle")


if __name__ == "__main__":
    main()

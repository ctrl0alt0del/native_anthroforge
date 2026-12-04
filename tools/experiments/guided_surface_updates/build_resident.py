"""Build only the experimental auditor against the pinned shipped source archive."""

import subprocess
import zipfile
from pathlib import Path

from environment import OUTPUT, ROOT, RUNTIME, digest, write_json

PINNED = OUTPUT / "pinned/avbd"
SOURCE = ROOT / "tools/experiments/guided_surface_updates/resident_audit.cpp"
VCVARS = Path(
    "C:/Program Files (x86)/Microsoft Visual Studio/2019/BuildTools/VC/Auxiliary/Build/vcvars64.bat"
)


INCLUDES = [
    "native/vendor",
    "tools/experiments/avbd_envelope",
    "build/dev/_deps/af_query_boost-src",
    "build/dev/_deps/af_query_cgal-src/include",
]
FLAGS = [
    "/nologo",
    "/utf-8",
    "/EHsc",
    "/O2",
    "/Ob2",
    "/DNDEBUG",
    "/std:c++17",
    "/MD",
    "/bigobj",
    "/fp:precise",
]
DEFINITIONS = [
    "/D" + name
    for name in (
        "CGAL_CORE_USE_BOOST_BACKEND",
        "CGAL_DISABLE_GMP",
        "CGAL_USE_CORE",
        "EIGEN_DONT_PARALLELIZE",
        "EIGEN_MPL2_ONLY",
        "NOMINMAX",
    )
]


def arguments():
    flags = FLAGS + DEFINITIONS + [f'/I"{PINNED / path}"' for path in INCLUDES]
    return flags + [
        f'"{SOURCE}"',
        f'/Fe"{OUTPUT / "resident-audit.exe"}"',
        f'/Fo"{OUTPUT / "resident-audit.obj"}"',
    ]


def extract_pinned():
    if (PINNED / "tools/experiments/avbd_envelope/vcp_batch_validation.hpp").exists():
        return
    with zipfile.ZipFile(RUNTIME / "avbd/avbd-sources.zip") as archive:
        archive.extractall(OUTPUT / "pinned")


def main():
    extract_pinned()
    response = OUTPUT / "compile.rsp"
    response.write_text("\n".join(arguments()), encoding="utf-8")
    script = OUTPUT / "compile.cmd"
    script.write_text(f'@call "{VCVARS}" >nul\n@cl.exe @"{response}"\n', encoding="utf-8")
    subprocess.run(["cmd.exe", "/d", "/c", str(script)], cwd=OUTPUT, check=True)
    write_json(
        OUTPUT / "resident-build.json",
        dict(
            source_sha256=digest(SOURCE),
            binary_sha256=digest(OUTPUT / "resident-audit.exe"),
            arguments=arguments(),
        ),
    )


if __name__ == "__main__":
    main()

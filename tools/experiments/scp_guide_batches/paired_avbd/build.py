"""Build an isolated experiment against the exact configured release target on Windows."""

import os
import shutil
import subprocess
import sys
from pathlib import Path


def replace_one(source, before, after):
    if source.count(before) != 1:
        raise ValueError(f"Missing or ambiguous native hook: {before}")
    return source.replace(before, after)


FIELDS = (
    "Buffer<MirrorRow> mirror_rows{memory}; std::vector<int> mirror_ends{0}; int mirror_mode=0;"
)
HOOKS = [
    (
        "std::make_unique<RadiusRuntime>(memory,host)",
        "std::make_unique<RadiusRuntime>(memory,host,color_count())",
    ),
    ("struct Pipeline {", '#include "pair_kernels.cuh"\nstruct Pipeline {'),
    (
        "void initialize_groups();",
        FIELDS
        + "\n    void initialize_mirrors(); void mirror_color(int); void initialize_groups();",
    ),
    ("    initialize_groups();", "    initialize_groups(); initialize_mirrors();"),
    (
        '#include "containment_group_runtime.cuh"',
        '#include "containment_group_runtime.cuh"\n#include "pair_runtime.cuh"',
    ),
    (
        "if(grouped_color(group))",
        "if(mirror_mode) { mirror_color(group); return; }\n    if(grouped_color(group))",
    ),
    (
        "    radius->apply(f,stream);",
        "    if(mirror_mode) mirror_limits<<<blocks(mirror_ends.back()),128,0,stream>>>"
        "(f.d,mirror_rows.data,mirror_ends.back());\n    radius->apply(f,stream);",
    ),
]


def overlay(native, work):
    body = (native / "envelope_batched_runtime.cu").read_text()
    for old, new in HOOKS:
        body = replace_one(body, old, new)
    (work / "envelope_batched_runtime.cu").write_text(body)


def stage_radius(native, work):
    header = (native / "cuda_radius_runtime.cuh").read_text()
    header = replace_one(header, "const Host& h):host(h)", "const Host& h,int colors):host(h)")
    header = replace_one(header, "{ initialize(); }", "{ initialize(colors); }")
    header = replace_one(header, "void initialize()", "void initialize(int colors)")
    header = replace_one(header, "int colors=int(host.color_offsets.size())-1; limit=", "limit=")
    (work / "cuda_radius_runtime.cuh").write_text(header)


def stage(native, work):
    overlay(native, work)
    stage_radius(native, work)
    group = (native / "containment_group_runtime.cuh").read_text()
    old = "return int(host.color_offsets.size())-1;"
    (work / "containment_group_runtime.cuh").write_text(
        replace_one(group, old, "if(mirror_mode) return int(mirror_ends.size())-1;\n    " + old)
    )
    for name in ("pair_kernels.cuh", "pair_runtime.cuh", "pair_trace.cuh"):
        shutil.copyfile(Path(__file__).with_name(name), work / name)


def commands(build):
    cache = (build / "CMakeCache.txt").read_text()
    ninja = next(
        i.split("=", 1)[1]
        for i in cache.splitlines()
        if i.startswith("CMAKE_MAKE_PROGRAM:FILEPATH=")
    )
    result = subprocess.check_output(
        [ninja, "-C", build, "-t", "commands", "af_instant_solver_resident"], text=True
    )
    return result.splitlines()


def native_commands(native, build):
    cmds = commands(build)
    cuda = next(c for c in cmds if "nvcc.exe" in c and " -c " in c)
    cuda = (
        cuda.split(" -MD -MT ")[0]
        + f' -I"{native}" -x cu -c envelope_batched_runtime.cu -o paired.obj'
    )
    link = cmds[-1].split(" -- ")[-1].split(" &&")[0]
    objects = Path("CMakeFiles/af_instant_solver_resident.dir")
    link = link.replace(str(objects / "envelope_batched_runtime.cu.obj"), "paired.obj")
    link = link.replace(str(objects), str(build / objects))
    return cuda, link


def prepare_output(native, build, work):
    if (
        work.resolve() in (native.resolve(), build.resolve())
        or (work / "af_instant_solver_resident.exe").exists()
    ):
        raise ValueError("Use a separate output directory for the experimental worker.")
    work.mkdir(exist_ok=True)


def build_worker(native, build, work):
    prepare_output(native, build, work)
    stage(native, work)
    cuda, link = native_commands(native, build)
    compiler = (
        Path(os.environ["ProgramFiles(x86)"])
        / "Microsoft Visual Studio/2019/BuildTools/VC/Auxiliary/Build/vcvars64.bat"
    )
    script = work / "compile.cmd"
    script.write_text(
        f'@echo off\ncall "{compiler}" >nul || exit /b 1\n{cuda} || exit /b 1\n{link}\n'
    )
    subprocess.run(["cmd", "/d", "/c", str(script)], cwd=work, check=True)


if __name__ == "__main__":
    build_worker(*map(Path, sys.argv[1:]))

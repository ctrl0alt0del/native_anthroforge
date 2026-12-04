"""Inspect a private copy of the user-provided skeletal project."""
# ruff: noqa: E402 -- configure the isolated runtime before importing application modules.

import platform
import shutil
import subprocess
import time

from environment import INVENTORY, OUTPUT, ROOT, RUNTIME, configure, digest, write_json

configure()
from anthroforge.application.session import Session
from anthroforge.core import skin_sources


def manifest():
    files = [INVENTORY, RUNTIME / "bin/af_native.dll", RUNTIME / "avbd/avbd-sources.zip"]
    files.append(RUNTIME / "avbd/build/avbd-envelope/cuda-native/af_vcp_clearance_geometry.exe")
    return dict(
        source_revision=subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        python=platform.python_version(),
        platform=platform.platform(),
        files={str(path): dict(bytes=path.stat().st_size, sha256=digest(path)) for path in files},
    )


def capture(session):
    guide = session.document.guiding_surface.layers[0].stage
    mesh = session.resources.meshes[guide.asset].mesh
    sources = skin_sources.contributors(session.document)
    return dict(
        name=session.document.name,
        authored_scp=len(session.document.entities),
        physical_scp=sum(row.kind == "SCP" for row in sources),
        tissues=sum(row.kind == "TISSUE" for row in sources),
        vertices=mesh.counts[0],
        triangles=mesh.counts[3],
        bounds=mesh.bounds,
        guides=session.command("guide.inspect"),
        jobs=[dict(kind=j.kind, state=j.state, error=j.error) for j in session.scheduler.jobs],
    )


def main():
    record = manifest()
    copy = OUTPUT / "inventory-copy.anthroforge"
    shutil.copyfile(INVENTORY, copy)
    session, start = Session("Guided update study"), time.perf_counter()
    try:
        session.command("open", path=str(copy))
        session.wait(300)
        record.update(capture(session), open_seconds=time.perf_counter() - start)
    finally:
        session.close()
    write_json(OUTPUT / "manifest.json", record)
    print(record, flush=True)


if __name__ == "__main__":
    main()

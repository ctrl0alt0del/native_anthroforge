"""Create varied synthetic guided muscle patches through public commands."""
# ruff: noqa: E402 -- configure the isolated runtime before importing application modules.

import json
import shutil
import time

import numpy as np
from environment import INVENTORY, OUTPUT, configure, wait_ready, write_json

configure()
import audit_capture
from projection import project
from specifications import specifications

from anthroforge.application.session import Session
from anthroforge.core.surfaces import Surface


def grid(session, spec):
    u, v = np.meshgrid(np.linspace(-1, 1, 7), np.linspace(-1, 1, 5))
    longitudinal = spec["length"] * u / 2
    transverse = spec["width"] * v * (0.75 + 0.25 * np.cos(np.pi * u / 2)) / 2
    transverse += spec.get("curve", 0.15) * spec["width"] * np.sin(np.pi * u)
    angle = spec.get("angle", 0)
    y = spec["y"] + longitudinal * np.sin(angle) + transverse * np.cos(angle)
    z = spec["z"] + longitudinal * np.cos(angle) - transverse * np.sin(angle)
    points = np.stack((np.full_like(y, spec.get("x", -8)), y, z), axis=-1)
    return project(session, spec["layer"], points.reshape(-1, 3)).reshape(5, 7, 3)


def curve(session, name, points, layer, closed=False):
    return session.command(
        "curve.create",
        name=name,
        engine="GEODESIC",
        layer=layer,
        points=[dict(position=p.tolist()) for p in points],
        closed=closed,
    )


def footprint_curves(session, spec):
    points = grid(session, spec)
    outline = [*points[0], *points[1:, -1], *points[-1, -2::-1], *points[-2:0:-1, 0]]
    name, layer = spec["name"], spec["layer"]
    edge = curve(session, name + " boundary", outline, layer, True)
    rails = [curve(session, name + f" rail {i}", points[i], layer) for i in (0, 2, 4)]
    session.wait(300)
    return points, edge, rails


def surface_result(session, name):
    errors = [(j.kind, j.error) for j in session.scheduler.jobs if j.error]
    if errors:
        print(json.dumps(errors), flush=True)
    return next(o.id for o in session.document.objects if isinstance(o, Surface) and o.name == name)


def footprint(session, spec):
    points, edge, rails = footprint_curves(session, spec)
    session.command(
        "surface.create",
        name=spec["name"] + " footprint",
        kind="LOFT",
        curves=rails,
        boundaries=[edge],
        interior=points[2, 3].tolist(),
        strips=4,
    )
    session.wait(300)
    return surface_result(session, spec["name"] + " footprint")


def muscle(session, spec):
    source = footprint(session, spec)
    key = session.command("tissue.create", source=source, name=spec["name"], layer=spec["layer"])
    session.command("mirror.configure", target=key, inherit=False)
    session.command(
        "tissue.configure",
        target=key,
        changes=dict(reverse=spec.get("reverse", True), resolution=32),
    )
    session.command(
        "tissue.inflation", target=key, changes=dict(mode="SECTION_PROFILE", profile=profile(spec))
    )
    wait_ready(session)
    return key


def profile(spec):
    depth = spec.get("depth", 0.06)
    return dict(
        depths=[depth * v for v in (0.3, 1, 0.7, 0.2)],
        peaks=[0.3, 0.45, 0.65, 0.5],
        roundness=1.3,
        direction="SMOOTH",
        initialized=True,
    )


def build_all(session, path):
    records = []
    for spec in specifications():
        spec["layer"] = session.command("guide.inspect")["layers"][spec.get("level", 0)]["id"]
        start = time.perf_counter()
        key = muscle(session, spec)
        records.append(dict(spec=spec, id=key, seconds=time.perf_counter() - start))
        session.command("save", path=str(path), blocked_policy="wait")
        wait_ready(session)
        write_json(OUTPUT / "fixture.json", records)
        print(json.dumps(records[-1]), flush=True)


def main():
    audit_capture.install("fixture-" + str(time.time_ns()))
    path = OUTPUT / "synthetic-muscles.anthroforge"
    shutil.copyfile(INVENTORY, path)
    session = Session("Synthetic guided muscles")
    try:
        session.command("open", path=str(path))
        wait_ready(session)
        build_all(session, path)
    finally:
        session.close()


if __name__ == "__main__":
    main()

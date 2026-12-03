"""Qualify packaged point enclosure, persisted identity and suffix replay with a clean PATH."""

import json
import sys
from pathlib import Path

from assembly_portable import request
from skin_pipeline_portable import invoke


def creation(executable):
    cube = str(executable.parent / "examples/primitives/cube.obj")
    return [
        request("import", "bone", path=cube, units=1),
        request("wait"),
        request("construction.point.create", "point", position=[0, 0, 1.2]),
        request("anchor.create", "anchor", source="$point", parent="$bone.entity_id"),
        request("wait"),
        request("tissue.create", "tissue", source="$anchor.object_id", preset="CLOSED_BULK"),
        request("tissue.inflation", target="$tissue", changes=dict(amount=0.3)),
        request("tissue.relaxation", target="$tissue", changes=dict(mode="NONE")),
        request("wait"),
    ]


def build_and_save():
    return [
        request("skin.envelope.build"), request("wait"),
        request("skin.inspect", "skin"), request("skin.report", "report"),
        request("save", path="point.anthroforgex", blocked_policy="wait"),
    ]


def verify(values):
    skin = values["skin"]
    assert skin["envelope"]["status"] == "ready", values["report"]
    assert skin["applied_draft"]["builder_version"] == 4
    checkpoints = skin["checkpoints"]
    assert len(checkpoints) == 2 and all(c["kind"] == "ENCLOSURE" for c in checkpoints)
    assert checkpoints[1]["source"] == values["tissue"]


def changed(executable, folder, previous):
    tissue = previous["tissue"]
    commands = [request("tissue.inflation", target=tissue, changes=dict(amount=0.4)),
                request("wait"), *build_and_save()]
    values = invoke(executable, folder, "edited", commands, project=folder / "point.anthroforgex")
    verify(values | dict(tissue=tissue))
    before, after = previous["skin"]["checkpoints"], values["skin"]["checkpoints"]
    assert before[0] == after[0], "Unchanged skeletal checkpoint was recomputed."
    assert before[1]["prefix"] != after[1]["prefix"]
    return values


def main():
    executable, folder = map(Path, sys.argv[1:])
    folder.mkdir(parents=True)
    values = invoke(executable, folder, "created", [*creation(executable), *build_and_save()])
    verify(values)
    edited = changed(executable, folder, values)
    result = dict(accepted=True, phases=[c["kind"] for c in edited["skin"]["checkpoints"]],
                  unchanged_skeleton_reused=True, project=str(folder / "point.anthroforgex"))
    (folder / "qualification.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

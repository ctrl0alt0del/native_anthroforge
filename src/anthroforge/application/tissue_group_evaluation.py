"""One owned native side graph, per-receiver policies, complete shell acceptance."""

from contextlib import ExitStack
from dataclasses import replace
from typing import Any

from anthroforge.native.stacking import resolve_group, surface

from . import tissue_evaluation, tissue_materials
from . import tissue_stack_evaluation as stacks
from . import tissue_stack_scene as inputs


def prepared(
    engine: Any, document: Any, resources: Any, targets: Any, cancel: int, leases: Any
) -> dict[str, Any]:
    result = {}
    for key in targets:
        item = document.object(key)
        tissue_evaluation.accepted(resources, item.intrinsic_result, "Intrinsic tissue")
        if item.stack_plan.error:
            raise ValueError(item.stack_plan.error)
        capture = stacks.prepared(engine, document, resources, item, cancel)
        scene, native, _, _ = leases.enter_context(capture)
        stacks.require_order(scene, native, item)
        result[key] = scene, native
    return result


def advancing_covers(scenes: Any, targets: set[str]) -> set[str]:
    return set().union(*(stacks.advancing_covers(scene, native, targets) for scene, native in scenes.values()))


def evaluate(engine: Any, document: Any, resources: Any, targets: Any, cancel: int) -> Any:
    with ExitStack() as leases:
        scenes = prepared(engine, document, resources, targets, cancel, leases)
        return resolve(engine, document, resources, targets, cancel, scenes)


def resolve(
    engine: Any, document: Any, resources: Any, targets: Any, cancel: int, scenes: Any
) -> Any:
    scene, native = next(iter(scenes.values()))
    advancing = advancing_covers(scenes, set(targets))
    accepted, _leases = stacks.frozen(scene, set(targets) | advancing)
    output = resolve_group(engine, target_workers(scenes), accepted, cancel)
    values = assembled(engine, document, resources, scenes, output, cancel)
    native.validate_surfaces(surfaces(scene, values, advancing), cancel)
    return values


def target_workers(scenes: Any) -> dict[int, Any]:
    return {
        key: worker
        for target, (snapshot, worker) in scenes.items()
        for key, row in snapshot.identities.items()
        if row[0] == target
    }


def assembled(
    engine: Any, document: Any, resources: Any, scenes: Any, output: Any, cancel: int
) -> Any:
    values = {}
    for key, (scene, _) in scenes.items():
        item = document.object(key)
        targets = [identity for identity, owner in scene.identities.items() if owner[0] == key]
        value = stacks.assembled(scene, item, output, targets)
        value = replace(value, material=tissue_materials.capture(engine, document, item, "final"))
        values[key] = tissue_evaluation.reuse(resources, item, "final", value, cancel)
    return values


def surfaces(scene: Any, values: Any, advancing: set[str]) -> list[Any]:
    meshes, rows = scene.resources.meshes, []
    for item in inputs.participants(scene.document):
        value = values.get(item.id)
        if value is None and (item.id in advancing or not stacks.usable_final(item)):
            continue
        state = item.intrinsic_material if value else item.final_material
        assert state is not None
        mesh = (value.mesh or meshes[value.asset].mesh) if value else meshes[state.final].mesh
        rows.append(surface(meshes[state.own].mesh, mesh, state.frame, value is not None))
    return rows

"""Skin stage-specific computation and dependency policies for one shared job lifecycle."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from . import (
    guiding_surface,
    outer_guide,
    skin_evaluation,
    skin_inputs,
    skin_reference_evaluation,
    skin_topology_evaluation,
)
from .skin_results import ComputedStage, IncompleteBuild


@dataclass(frozen=True)
class Policy:
    title: str
    outputs: tuple[str, ...]
    inputs: Callable[[Any], Any]
    compute: Callable[..., Any]


def skeletal(engine: Any, document: Any, resources: Any, cancel: Any,
             options: Any = None, target: str = "") -> Any:
    from anthroforge.core.preferences import Preferences

    options = options or Preferences()
    result = skin_evaluation.evaluate(engine, document, resources, cancel.handle, skeletal=True,
                                      minimum_thickness=options.scp_minimum_thickness,
                                      guide_update=options.guide_update, contact_cache_slots=options.contact_cache_slots,
                                      target=target)
    return {"scp_guide": result}


def envelope(
    engine: Any, document: Any, resources: Any, cancel: Any, options: Any = None
) -> dict[str, Any]:
    row = document.guiding_surface.layers[-1]
    from . import guide_layers
    from .guide_retirement import incomplete_final
    if incomplete_final(document):
        raise ValueError("Resolve incomplete checkpoints and detached tissue before Final Skin.")
    if not guide_layers.current(document, resources, row.id):
        raise ValueError("Wait for the terminal guide before building Final Skin.")
    return {"envelope": ComputedStage(resources.meshes[row.stage.asset].mesh, resources.skin[row.stage.data])}


def raised(target: str, engine: Any, doc: Any, resources: Any, cancel: Any, options: Any = None) -> Any:
    return {"layer_" + target: outer_guide.evaluate(engine, doc, resources, cancel.handle, target)}


def policy(name: str) -> Policy:
    if not name.startswith("layer_"):
        return POLICIES[name]
    from functools import partial

    from . import guide_layers

    target = name.removeprefix("layer_")
    return Policy("Build guiding surface layer", (name,), partial(guide_layers.inputs, target=target), partial(raised, target))


def topology(
    engine: Any, document: Any, resources: Any, cancel: Any, options: Any = None
) -> dict[str, Any]:
    key = document.guiding_surface.layers[-1].stage.asset
    if not key:
        raise ValueError("Build a skin envelope before rebuilding topology.")
    mesh = resources.meshes[key].mesh
    return dict(
        topology=skin_topology_evaluation.evaluate(engine, document, resources, mesh, cancel)
    )


def construction(
    engine: Any, document: Any, resources: Any, cancel: Any, options: Any = None
) -> dict[str, Any]:
    output = envelope(engine, document, resources, cancel)
    try:
        finish_construction((engine, document, resources), output, cancel, options)
    except Exception as error:
        if cancel.is_set():
            raise
        raise IncompleteBuild(output, error) from error
    return output


def finish_construction(
    context: tuple[Any, Any, Any], output: Any, cancel: Any, options: Any
) -> None:
    output["topology"] = skin_topology_evaluation.evaluate(
        *context, output["envelope"].mesh, cancel
    )
    output["final"] = skin_reference_evaluation.initialize(
        *context,
        output["topology"].mesh,
        cancel,
        options.skin_tissue_surface,
        envelope=output["envelope"].mesh,
    )


def reference(
    engine: Any, document: Any, resources: Any, cancel: Any, options: Any
) -> dict[str, Any]:
    from .skin_status import pending_reason

    if reason := pending_reason(document):
        raise ValueError(reason)
    key = document.skin.pending_topology.asset or document.skin.topology.asset
    if not key or key not in resources.meshes:
        raise ValueError("Build skin topology before initializing its deformation reference.")
    output = skin_reference_evaluation.initialize(
        engine, document, resources, resources.meshes[key].mesh, cancel, options.skin_tissue_surface
    )
    return {"final": output}


def downstream(
    engine: Any, document: Any, resources: Any, cancel: Any, options: Any
) -> dict[str, Any]:
    output = topology(engine, document, resources, cancel, options)
    try:
        context = engine, document, resources
        output["final"] = initialize_topology(context, output["topology"], cancel, options)
    except Exception as error:
        if cancel.is_set():
            raise
        raise IncompleteBuild(output, error) from error
    return output


def initialize_topology(
    context: tuple[Any, Any, Any], topology: Any, cancel: Any, options: Any
) -> Any:
    return skin_reference_evaluation.initialize(
        *context, topology.mesh, cancel, options.skin_tissue_surface
    )


POLICIES = {
    "scp_guide": Policy("Build skeletal guide layer", ("scp_guide",), guiding_surface.inputs, skeletal),
    "downstream": Policy(
        "Build final skin", ("topology", "final"), skin_inputs.reference_build, downstream
    ),
    "reference": Policy(
        "Prepare skin reference", ("final",), skin_inputs.reference_build, reference
    ),
    "envelope": Policy("Build skin envelope", ("envelope",), skin_inputs.envelope, envelope),
    "topology": Policy("Build skin topology", ("topology",), skin_inputs.topology, topology),
    "construction": Policy(
        "Build skin", ("envelope", "topology", "final"), skin_inputs.complete_build, construction
    ),
}

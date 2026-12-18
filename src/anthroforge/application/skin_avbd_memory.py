"""Recover an automatic skeletal guide solve from an exhausted contact workspace."""

import json
from dataclasses import replace

from anthroforge.core.mirroring import parse, source
from anthroforge.native.mesh import NativeCancellation

from .skin_draft_build import CheckpointFailure

# A supported streaming cache. The native solver pages contacts beyond this capacity.
RETRY_SLOTS = 2_097_152
ALLOCATION_ERRORS = ("out of memory", "CUDA owned-storage budget exceeded")


class Exhausted(CheckpointFailure):
    """An enclosure worker reported a failed allocation for a specific guide node."""


def evidence(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def exhausted_node(output):
    key = evidence(output / "failed-node.json")
    result = evidence(output / "result.json")
    if not isinstance(result, dict) or not isinstance(key, str) or not key:
        return None
    try:
        parse(key)
    except ValueError:
        return None
    expected = tuple(f"Guide extension {key}: {reason}" for reason in ALLOCATION_ERRORS)
    if result.get("accepted") is False and result.get("error") in expected:
        return key
    return None


def failure(request, key, checkpoints, error):
    owner = source(key)
    name = next((e.name for e in request.document.entities if e.id == owner), "the guide")
    label = f"the mirror of {name}" if parse(key) else name
    reason = f"Out of memory while extending {label}. {error}"
    if request.contact_cache_slots:
        reason += " Reduce the contact cache or free memory and retry."
    return Exhausted(ValueError(reason), checkpoints)


def resume(request, bundles):
    guide = request.document.guiding_surface
    records = tuple(bundle.checkpoint for bundle in bundles)
    document = replace(request.document, guiding_surface=replace(guide, checkpoints=records))
    resources = request.resources.snapshot()
    resources.skin.update((bundle.checkpoint.resource, bundle.asset) for bundle in bundles)
    return replace(request, document=document, resources=resources, contact_cache_slots=RETRY_SLOTS)


def retain_origin(first, resumed):
    """A new prefix from this job still needs fresh attachments after a worker restart."""
    original = {bundle.checkpoint: bundle for bundle in first}
    return tuple(original.get(row.checkpoint, row) if row.reused else row for row in resumed)


def retry(request, error, attempt):
    if request.contact_cache_slots or NativeCancellation.event(request.cancel).is_set():
        raise error
    try:
        result = attempt(resume(request, error.checkpoints))
    except (OSError, RuntimeError, ValueError) as second:
        reason = ValueError(f"Guide retry with a smaller cache failed. {second}")
        saved = second.checkpoints if isinstance(second, CheckpointFailure) else error.checkpoints
        raise CheckpointFailure(reason, retain_origin(error.checkpoints, saved)) from second
    result.details["construction"]["cache_retry"] = dict(reason=str(error), slots=RETRY_SLOTS)
    return replace(result, checkpoints=retain_origin(error.checkpoints, result.checkpoints))

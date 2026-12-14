"""Compose lifecycle policies for document-owned relationships before shared validation."""

from dataclasses import replace
from typing import Any

from anthroforge.core.guide_batch_copy import reconcile_mirrors

from . import assembly_retention, mirror_policy


def replace_relationships(before, revision, changes):
    updated = replace(before, revision=revision, **retain_settings(before, changes))
    return reconcile_mirrors(before, updated)


def retain_settings(document: Any, changes: dict[str, Any]) -> dict[str, Any]:
    from anthroforge.core.guide_passes import reconcile

    if "entities" in changes and changes["entities"] != document.entities:
        selected = changes.get("guiding_surface", document.guiding_surface)
        guide = reconcile(selected, changes["entities"])
        if guide != selected:
            changes = dict(changes, guiding_surface=guide)
    return assembly_retention.retained(document, mirror_policy.retain_settings(document, changes))

"""Compose lifecycle policies for document-owned relationships before shared validation."""

from typing import Any

from . import assembly_retention, mirror_policy


def retain_settings(document: Any, changes: dict[str, Any]) -> dict[str, Any]:
    from anthroforge.core.guide_passes import reconcile

    if "entities" in changes and "guiding_surface" not in changes:
        guide = reconcile(document.guiding_surface, changes["entities"])
        if guide != document.guiding_surface:
            changes = dict(changes, guiding_surface=guide)
    return assembly_retention.retained(document, mirror_policy.retain_settings(document, changes))

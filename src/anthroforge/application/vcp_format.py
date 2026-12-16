"""Verify active and retained VCP schemas before allocating resources or adopting a project."""

from typing import Any

GUIDED = "layered_vcp_3"
LEGACY = frozenset(("tissue", "mesh_vcp", "guided_vcp_1", "layered_vcp_1", "fiber", "anchor", "membrane"))


def require(scene: dict[str, Any], scope: str = "main") -> None:
    for record in scene.get("objects", ()):
        kind = str(record.get("kind"))
        if kind in LEGACY or ("vcp" in kind.lower() and kind != GUIDED):
            state = record.get("state", {})
            name = state.get("name", "VCP")
            raise ValueError(f"Unsupported VCP format in {scope}: {name} ({state.get('id', '')}).")
    reconstruction = scene.get("reconstruction") or {}
    for row in reconstruction.get("snapshots", ()):
        require(row["scene"], f"{scope}/snapshot/{row['id']}")

"""Project format selection precedes atomic temporary-file creation."""

from dataclasses import replace
from pathlib import Path
from typing import Any

from anthroforge.core import attachment_references, guide_support
from anthroforge.core.guiding_surface import ROOT, GuideCheckpoint
from anthroforge.core.tissues import TissueVCP

from .skin_checkpoint_assets import validate


def live(document):
    orphan_ids = {r.id for r in document.guiding_surface.orphans}
    for item in document.objects:
        if isinstance(item, TissueVCP) and guide_support.support(document, item) not in orphan_ids:
            return True
        if any(h.layer not in orphan_ids for h in guide_support.witnesses(item)):
            return True
        if getattr(item, "support_layer", "") and item.support_layer not in orphan_ids:
            return True
        refs = attachment_references.references(item)
        if any(r.role == "GUIDE_LAYER" and r.target not in orphan_ids for r in refs):
            return True
    return False


def needs_extended(document):
    return live(document) or any(needs_extended(s.scene) for s in document.reconstruction.snapshots)



def project(document: Any, extended: bool) -> Any:
    if not extended and live(document):
        raise ValueError("Live checkpoint assignments require Save As with .anthroforgex.")
    retained = tuple(row for row in document.guiding_surface.checkpoints if extended and row.durable)
    guide = replace(document.guiding_surface, checkpoints=retained)
    if not extended:
        guide = replace(guide, layers=(GuideCheckpoint(),), active=ROOT, incomplete=False)
    snapshots = tuple(
        replace(row, scene=project(row.scene, extended))
        for row in document.reconstruction.snapshots
    )
    reconstruction = replace(document.reconstruction, snapshots=snapshots)
    return replace(document, guiding_surface=guide, reconstruction=reconstruction)


def extended(path: Path) -> bool:
    return path.suffix.lower() == ".anthroforgex"


def require(document: Any, resources: Any) -> None:
    for row in document.guiding_surface.checkpoints:
        validate(resources.skin[row.resource])
    for snapshot in document.reconstruction.snapshots:
        require(snapshot.scene, resources)

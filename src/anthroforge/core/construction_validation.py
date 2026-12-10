"""Construction reference integrity; general dependency cycles remain authorable."""

from typing import TYPE_CHECKING

from .construction import Control
from .entities import SCP

if TYPE_CHECKING:
    from .document import Document


def identities(item: SCP | Control) -> list[str]:
    """The authored identities an object owns; SCPs lost their deformer bindings in 0.5.2."""
    return [item.id]


def control_references(control: Control, parents: set[str], anatomy: set[str]) -> None:
    if control.follow and control.follow not in parents:
        raise ValueError("Control transform source does not exist.")
    if set(control.owners) - anatomy:
        raise ValueError("Control workspace associations require anatomical objects.")


def transform_parents(document: "Document") -> set[str]:
    from .reference_images import ReferenceImage

    return {
        o.id
        for o in (*document.entities, *document.controls, *document.objects)
        if not isinstance(o, ReferenceImage)
    }


def document(document: "Document") -> None:
    items: tuple[SCP | Control, ...] = (*document.entities, *document.controls)
    keys = [key for item in items for key in identities(item)]
    if any(not key for key in keys) or len(keys) != len(set(keys)):
        raise ValueError("Authored identities must be nonempty and unique across the document.")
    parents, anatomy = transform_parents(document), {e.id for e in document.entities}
    anatomy |= {
        r.id for r in document.external_references if not r.target and r.kind in ("SCP", "TISSUE")
    }
    for control in document.controls:
        control_references(control, parents, anatomy)

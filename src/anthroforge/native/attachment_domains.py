"""Fixed indexed domains include connectivity, construction identity and material layout.

The construction identity names the parent, never its source asset (AF-45): a replaced source
with the same topology keeps every retained domain valid without renaming it."""

from hashlib import sha256
from typing import Any

from . import material_basis, triangle_material


def identity(mesh: Any, producer: str = "") -> str:
    digest = sha256(producer.encode())
    digest.update(str(mesh.counts).encode())
    for index in (1, 2, 3):
        digest.update(mesh.array(index).tobytes())
    records, _ = material_basis.arrays(mesh)
    digest.update(records.tobytes())
    records, _ = triangle_material.arrays(mesh)
    digest.update(records.tobytes())
    return digest.hexdigest()


def producer(entity: Any) -> str:
    primitive = entity.primitive
    return repr((entity.id, type(primitive).__name__, getattr(primitive, "kind", "")))


def require(current: Any, reference: Any, entity: Any, retained: str = "") -> str:
    domain = identity(current, producer(entity))
    expected = retained or identity(reference, producer(entity))
    if domain != expected:
        raise ValueError("Attachment topology or indexing changed; recapture/rebuild required.")
    return domain

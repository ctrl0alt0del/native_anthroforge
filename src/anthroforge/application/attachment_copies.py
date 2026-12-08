"""Retain material coordinates when both endpoints are copied into a new branch: the copied
parent is a new construction identity with the same topology. A replaced source keeps the
parent identity, so it needs no rebase (`attachment_domains.producer`)."""

from dataclasses import replace
from typing import Any

from anthroforge.native import attachment_domains


def rebase(settings: Any, original: Any, parent: Any, assets: Any) -> Any:
    if not settings or not settings.material_domain or not settings.material_asset:
        return settings
    asset = assets.get(settings.material_asset)
    if asset is None:
        return settings
    mesh = asset.mesh
    if settings.material_domain != attachment_domains.identity(
        mesh, attachment_domains.producer(original)
    ):
        return settings
    domain = attachment_domains.identity(mesh, attachment_domains.producer(parent))
    return replace(settings, material_domain=domain)


def branch(session: Any, copies: Any, mapping: Any) -> tuple[Any, ...]:
    lookup = {e.id: e for e in copies}
    originals = {mapping[e.id]: e for e in session.document.entities if e.id in mapping}
    return tuple(copied(row, originals, lookup, session) for row in copies)


def copied(row: Any, originals: Any, lookup: Any, session: Any) -> Any:
    if row.parent not in lookup:
        return replace(row, pose_receipt=None)
    original = session.document.entity(originals[row.id].parent)
    return rebased(row, original, lookup[row.parent], session.assets)


def rebased(row: Any, original: Any, parent: Any, assets: Any) -> Any:
    """The child row with its retained material domains moved from original to parent."""
    settings = rebase(row.attachment, original, parent, assets)
    receipt = row.pose_receipt
    if receipt and receipt.parent == original.id:
        receipt = replace(
            receipt,
            parent=parent.id,
            settings=rebase(receipt.settings, original, parent, assets),
            effective=rebase(receipt.effective, original, parent, assets),
        )
    return replace(row, attachment=settings, pose_receipt=receipt)

"""Consumer placement uses accepted curve construction and current declared transforms."""

from anthroforge.core.document import Document

from . import curve_sources
from .path_assets import PathAsset


def accepted(document: Document, resources: dict[str, PathAsset], curve: str) -> PathAsset:
    key = curve_sources.source(document, curve).result.asset
    if not key or key not in resources:
        raise ValueError("Required curve has no accepted path: " + curve)
    return resources[key]

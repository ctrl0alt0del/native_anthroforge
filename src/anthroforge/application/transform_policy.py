"""Object-level transform capabilities, independent of component editing and parenting."""

from anthroforge.core.fibers import AttachedCurve, Fiber
from anthroforge.core.object_registry import SceneObject
from anthroforge.core.points import Anchor, AttachedPoint
from anthroforge.core.tissues import TissueVCP


def object_reason(item: SceneObject) -> str:
    if isinstance(item, TissueVCP):
        return "Tissue geometry is derived; edit its construction sources and parameters."
    if isinstance(item, Anchor):
        return "An Anchor follows its defining guided Point. Edit that Point to move it."
    if isinstance(item, AttachedPoint):
        return "Use explicit rebind to move an anatomically attached Point."
    if isinstance(item, AttachedCurve):
        return "Attached Curves follow anatomical bindings. Edit their control points."
    if isinstance(item, Fiber):
        return "Fibers follow their guide layer. Edit their control points."
    return ""


def require_object_transform(item: SceneObject) -> None:
    reason = object_reason(item)
    if reason:
        raise ValueError(reason)

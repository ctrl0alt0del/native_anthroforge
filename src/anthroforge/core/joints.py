"""The joint of a graph SCP on a graph SCP parent (specification_052 §5, architecture_052 A10).

A joint names one control on each side. The rigid relation between their frames, captured where
the child stands, is the attachment's 28-double binding, so receipts, recapture and the kernel
keep one record. `manual` marks controls picked by eyedropper; an automatic joint is chosen
again, as the closest control pair, whenever it is captured.
"""

from dataclasses import dataclass
from hashlib import sha1
from typing import TYPE_CHECKING

from .graph_controls import ControlKey

if TYPE_CHECKING:
    from .entities import SCP


@dataclass(frozen=True, slots=True)
class Joint:
    parent: ControlKey
    child: ControlKey
    manual: bool = False


def graph_pair(child: "SCP", parent: "SCP") -> bool:
    """A child joins its parent at graph controls when both are graph SCPs (Q22: a grouping
    parent, which has no construction, means no joint)."""
    return child.construction is not None and parent.construction is not None


def provenance(child: "SCP", parent: "SCP") -> str:
    """Names everything a joint's placement reads besides the poses: both graphs and the joint."""
    sources = [getattr(item.primitive, "source", "") for item in (parent, child)]
    text = repr((sources, parent.construction, child.construction, child.joint))
    return "graph:" + sha1(text.encode("utf-8")).hexdigest()

"""Graph-to-graph joints in the attachment worker (specification_052 §5): capture with the
automatic or picked control pair, and the per-child kernel inputs for propagation.

Both read the graph frames of the document snapshot the job captured, through the shared
`GraphSkinCache`, so a control edit reuses every cached layer and pays for the frames alone.
"""

from dataclasses import replace
from typing import Any

import numpy as np
from numpy.typing import NDArray

from anthroforge.core.entities import SCP
from anthroforge.core.graph_controls import parse
from anthroforge.core.joints import Joint, graph_pair
from anthroforge.native import attachments
from anthroforge.native.attachments import reflected_parent
from anthroforge.native.mesh import GeometryEngine

from . import graph_control_keys as control_keys
from . import graph_joints, graph_skin_cache
from .assets import Asset
from .graph_joints import JointFrames

# Joint frames per construction and control values, apart from the skin cache so a drag's new
# values do not evict the bindings and surfaces of the bones it carries.
FRAMES = graph_skin_cache.GraphSkinCache(64)


def frames(engine: GeometryEngine, entity: SCP, assets: dict[str, Asset]) -> JointFrames:
    source = getattr(entity.primitive, "source", "")
    if entity.construction is None or source not in assets:
        raise ValueError(f"{entity.name} needs its graph asset for its joint.")
    asset, value = assets[source], entity.construction
    key = ("joints", id(engine), asset.digest, value.threshold, value.rules, value.mirrored)
    return FRAMES.get((*key, value.controls), lambda: made(engine, asset, value))


def made(engine: GeometryEngine, asset: Asset, value: Any) -> JointFrames:
    """Joint frames for one construction; shared through the cache, so read-only."""
    built, rows = (
        graph_skin_cache.built(engine, asset, value),
        control_keys.dense(value.keys, value.controls),
    )
    result = graph_joints.joint_frames(built, graph_skin_cache.frames(engine, asset, value), rows)
    result.origins.flags.writeable = result.axes.flags.writeable = False
    return result


def capture_child(
    engine: GeometryEngine,
    child: SCP,
    parent: SCP,
    assets: dict[str, Asset],
    cancel: int = 0,
    reflection: Any = None,
) -> SCP:
    """The one SCP child capture: a joint for a graph pair, else its origin binding."""
    if graph_pair(child, parent):
        return capture(engine, child, parent, assets, reflection)
    return attachments.capture(engine, child, parent, None, cancel, reflection)


def capture(
    engine: GeometryEngine, child: SCP, parent: SCP, assets: dict[str, Asset], reflection: Any
) -> SCP:
    parent = reflected_parent(engine, child, parent, reflection)
    worlds = world(parent), world(child)
    sides = frames(engine, parent, assets), frames(engine, child, assets)
    joint, pair = chosen(child.joint, *worlds, *sides)
    record = graph_joints.binding(*worlds, *sides, pair)
    settings = replace(child.attachment, binding=tuple(record.tolist()))
    return replace(child, joint=joint, attachment=settings, pose_receipt=None)


def chosen(
    joint: Joint | None,
    parent_world: Any,
    child_world: Any,
    parent: JointFrames,
    child: JointFrames,
) -> tuple[Joint, tuple[int, int]]:
    """A picked pair while both controls exist; otherwise the automatic pair (Q20)."""
    if joint and joint.manual and joint.parent in parent.keys and joint.child in child.keys:
        return joint, (parent.index(joint.parent), child.index(joint.child))
    pair = graph_joints.automatic(parent_world, child_world, parent, child)
    return Joint(parent.keys[pair[0]], child.keys[pair[1]]), pair


def world(entity: SCP) -> NDArray[Any]:
    """Geometry to world: the pose, then the geometry offset."""
    offset = np.eye(4)
    offset[:3, 3] = entity.geometry_offset
    return np.asarray(np.reshape(entity.matrix, (4, 4)) @ offset)


def inputs(
    engine: GeometryEngine, entities: Any, assets: dict[str, Asset], active: set[str],
    cancel: Any = None,
) -> tuple[dict[str, Any], dict[str, str]]:
    """Per jointed child: its parent's published frame points and its kernel record."""
    lookup, cache = {item.id: item for item in entities}, dict[str, JointFrames]()
    rows, errors = {}, {}
    for child in jointed(entities, lookup, active):
        if cancel is not None and cancel.is_set():
            break
        try:
            rows[child.id] = dispatched(engine, child, lookup[child.parent], assets, cache)
        except ValueError as error:
            errors[child.id] = str(error)
    return rows, errors


def jointed(entities: Any, lookup: dict[str, SCP], active: set[str]) -> Any:
    return (
        item
        for item in entities
        if item.id in active
        and item.parent
        and item.joint
        and item.attachment.binding
        and graph_pair(item, lookup[item.parent])
    )


def dispatched(engine: Any, child: SCP, parent: SCP, assets: Any, cache: dict[str, Any]) -> Any:
    for item in (parent, child):
        if item.id not in cache:
            cache[item.id] = frames(engine, item, assets)
    sides, joint = (cache[parent.id], cache[child.id]), child.joint
    if joint is None:
        raise ValueError(f"{child.name} has no captured joint.")
    pair = sides[0].index(joint.parent), sides[1].index(joint.child)
    record = graph_joints.record(child.attachment.binding, pair, sides[1], child.geometry_offset)
    return sides[0].points(), record


def located(engine: GeometryEngine, child: SCP, parent: SCP, assets: dict[str, Asset]) -> SCP:
    """The child with its binding as the kernel reads it, the joint's anchor in child-local
    coordinates at 18–20, for operations on that layout such as the origin move."""
    record = dispatched(engine, child, parent, assets, {})[1]
    return replace(child, attachment=replace(child.attachment, binding=tuple(record.tolist())))


def pick(session: Any, entity: str, parent: str = "", child: str = "") -> str:
    """Joint override (Q20): pick the parent control, the child control or both, and recapture.
    The side not named keeps the joint's current control."""
    item, owner = joined(session, entity)
    current = item.joint or Joint(keys(owner)[0], keys(item)[0])
    joint = Joint(
        picked(parent, owner, current.parent), picked(child, item, current.child), manual=True
    )
    return recaptured(session, replace(item, joint=joint))


def keys(item: SCP) -> tuple[Any, ...]:
    return item.construction.keys if item.construction else ()


def reset(session: Any, entity: str) -> str:
    """Back to the automatic closest pair, recaptured at the current pose."""
    item, _ = joined(session, entity)
    joint = replace(item.joint, manual=False) if item.joint else None
    return recaptured(session, replace(item, joint=joint))


def joined(session: Any, entity: str) -> tuple[SCP, SCP]:
    item = session.editable(entity)
    if not item.parent or not graph_pair(item, session.document.entity(item.parent)):
        raise ValueError(f"{item.name} has no graph joint; its parent must be a graph SCP.")
    return item, session.document.entity(item.parent)


def picked(text: str, owner: SCP, current: Any) -> Any:
    if not text:
        return current
    key = parse(text)
    if key not in keys(owner):
        raise ValueError(f"Graph control {text} is not in {owner.name}'s graph.")
    return key


def reprojected(session: Any, entity: str, rebuilt: bool) -> list[str]:
    """The joints touching a bone after a structure edit (Q4, Q16). A joint whose control
    survives re-projects through its key at dispatch. One whose control vanished, or every one
    after a Prepare rebuild, drops its picks and recaptures with the automatic rule at the
    current pose. Returns the report, one line per rejoined SCP."""
    owner = session.document.entity(entity)
    touched = ((item, lost(item, item.joint, owner, rebuilt)) for item in touching(session, owner))
    rows = [(item, why) for item, why in touched if why]
    if rows:
        session.replace_entities({item.id: rejoined(session, item) for item, _ in rows})
    return [why for _, why in rows]


def touching(session: Any, owner: SCP) -> list[SCP]:
    """The bone's own joint to its parent, then its jointed children."""
    own = [owner] if owner.joint is not None and owner.parent else []
    entities = session.document.entities
    return own + [e for e in entities if e.parent == owner.id and e.joint is not None]


def lost(item: SCP, joint: Any, owner: SCP, rebuilt: bool) -> str:
    """Why the joint must be captured again, or "" when it re-projects through its key."""
    own = item.id == owner.id
    key, whose = (joint.child, "its") if own else (joint.parent, f"{owner.name}'s")
    picked = " Its picked nodes are cleared." if joint.manual else ""
    if rebuilt:
        return f"{item.name} rejoins at the closest nodes after {whose} rebuild.{picked}"
    if key in keys(owner):
        return ""
    gone = f"node {key.text()} is no longer in {whose} graph"
    return f"{item.name} rejoins at the closest nodes: {gone}.{picked}"


def rejoined(session: Any, item: SCP) -> SCP:
    from .operations import remember_parent

    joint = replace(item.joint, manual=False) if item.joint else None
    return remember_parent(session, replace(item, joint=joint, status="edited"))


def recaptured(session: Any, item: SCP) -> str:
    from anthroforge.core.entities import descendants

    from . import evaluation
    from .operations import remember_parent

    session.replace_entities({item.id: remember_parent(session, replace(item, status="edited"))})
    return evaluation.request(session, descendants(session.document.entities, item.id), {item.id})

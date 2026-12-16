"""Pin imported work to a specific checkpoint and recover its material witnesses."""

from dataclasses import replace

from .. import guide_correspondence, guide_landmarks, guide_layers
from .model import Surface, Target
from .placement import Guide, move


def target(session, checkpoint=""):
    checkpoint = checkpoint or session.document.guiding_surface.active
    guide_layers.require_hit(session, checkpoint)
    row = session.document.guiding_surface.layer(checkpoint)
    return Target(checkpoint, row.stage.asset, row.stage.revision, construction(row))


def construction(row):
    return row.kind, row.action, tuple(row.sources)


def successor(session, previous):
    rows = session.document.guiding_surface.layers
    if any(r.id == previous.checkpoint for r in rows):
        return target(session, previous.checkpoint)
    matches = [r.id for r in rows if construction(r) == previous.construction]
    if len(matches) != 1 or not any(previous.construction[1:]):
        raise ValueError("No unique replacement. Select a checkpoint and reset placement.")
    return target(session, matches[0])


def current(session, draft):
    try:
        return draft.target == target(session, draft.target.checkpoint)
    except (KeyError, IndexError, ValueError):
        return False


def require(session, draft):
    if not current(session, draft):
        raise ValueError("The checkpoint changed. Recover the placement before continuing.")


def surface(resources, key):
    return Guide(Surface.read(resources.meshes[key.asset].mesh))


def remember(doc, resources, draft):
    pose = draft.pose
    points = [pose.origin]
    if pose.docked is not None:
        points.extend(pose.docked)
    points.extend(m.point for m in draft.marks)
    contacts = guide_landmarks.snap(doc, resources, points, layer=draft.target.checkpoint)
    return replace(draft, contacts=contacts)


def recover(doc, resources, draft, key):
    guide = surface(resources, key)
    stage = doc.guiding_surface.layer(key.checkpoint).stage
    if not draft.contacts or key.construction != draft.target.construction:
        raise ValueError("Choose a new placement for this checkpoint.")
    matches = resolve(stage, resources, key, draft.contacts)
    positions = [p.position for p in matches]
    pose = move(guide, draft.pose, positions[0])
    if draft.pose.docked is not None:
        nodes = guide.solve(positions[1:1 + len(draft.rig.nodes)], draft.rig.gaps)
        pose = replace(pose, docked=nodes)
    numbered = enumerate(draft.marks, -len(draft.marks))
    marks = tuple(replace(m, point=positions[i]) for i, m in numbered)
    return replace(draft, pose=pose, target=key, contacts=tuple(matches), marks=marks,
                   result=(), selected=(), review="Checkpoint changed. Review the recovered fit.")


def resolve(stage, resources, key, contacts):
    if any(p.asset not in resources.meshes for p in contacts):
        raise ValueError("Previous contact data is unavailable. Reset placement.")
    values = (guide_correspondence.resolve(stage, resources, p) for p in contacts)
    return tuple(replace(p, layer=key.checkpoint) for p in values)

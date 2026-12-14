"""Draft a group on demand. Apply once, keeping the accepted layer until rebuild."""
from dataclasses import asdict, replace
from uuid import uuid4

from anthroforge.core import guide_batches, guide_chains, guide_passes, skin_tree
from anthroforge.core.entities import descendants

from . import guide_batch_operations as edits
from . import guide_chain_capture
from . import guide_chain_detection as detection
from . import guide_chain_geometry as geometry
from . import skin_avbd_configuration as avbd


def chain_rows(paths):
    return tuple(guide_chains.Chain(tuple(path), None if len(path) > 1 else .5, i + 1 < len(paths))
                 for i, path in enumerate(paths))


def existing(doc, member, batches):
    batch = guide_batches.membership(batches).get(member)
    if batch:
        return batch
    matches = [b for b in batches if b.chains and contains(doc, b, member)]
    return matches[0] if len(matches) == 1 else None


def contains(doc, batch, member):
    keys = guide_chains.owners(batch.chains)
    root = detection.common(doc, keys)
    return (root and member in descendants(doc.entities, root)
            and any(member in detection.ancestors(doc, k) for k in keys))


def scope(doc, member, batch, root, region):
    if root:
        if root not in detection.ancestors(doc, member):
            raise ValueError("Choose a region containing the selected bone.")
        return root
    if batch and batch.chains:
        keys = (*guide_chains.owners(batch.chains), member)
        return detection.common(doc, keys) or member
    return region.scope(member)


def options(session, member, root=""):
    doc = session.document
    batches = edits.config(doc.guiding_surface).batches
    batch = existing(doc, member, batches)
    region = detection.Region(session)
    root = scope(doc, member, batch, root, region)
    bones = region.collect(root)
    segments = region.segments(bones)
    paths = detection.ordered(region.candidates(bones), segments)
    saved = batch.chains if batch else ()
    used = {b.label for b in batches}
    label = batch.label if batch else guide_passes.available_name(doc.entity(root).name, used)
    return details(doc, member, root, batch, label) | preview(doc, segments, paths, saved, bones)


def details(doc, member, root, batch, label):
    choices = [dict(key=k, name=doc.entity(k).name) for k in detection.ancestors(doc, member)]
    policy = dict(skin_tree.preorder(doc))[member]
    fill = doc.entity(policy.mode_owner).name if policy.mode == "FILL" else ""
    return dict(roots=choices, root=root, label=label, revision=doc.revision, fill=fill,
                batch_id=batch.id if batch else "")


def preview(doc, segments, paths, saved, bones):
    saved_paths = [c.members for c in saved if set(c.members) <= segments.keys()]
    basis = geometry.projection(segments, saved_paths or paths).tolist()
    rows = [dict(key=k, name=doc.entity(k).name, parent=doc.entity(k).parent,
                 start=a.tolist(), end=b.tolist(), outline=geometry.outline(bones[k], basis))
            for k, (a, b) in segments.items()]
    return dict(bones=rows, basis=basis, detected=[asdict(c) for c in chain_rows(paths)],
                saved=[asdict(c) for c in saved] if len(saved_paths) == len(saved) else [])


def target(doc, config, member, batch_id, label):
    batch = existing(doc, member, config.batches)
    if (batch.id if batch else "") != batch_id:
        raise ValueError("The group changed. Reopen Connect chains.")
    if batch:
        return replace(batch, label=label.strip())
    surface = guide_batches.Surface(pitch=1.6, level=.13, density=7.5, edge=4.6, iterations=3)
    return guide_batches.Batch(str(uuid4()), label.strip(), surface=surface)


def check_release(session, batch, retained=()):
    for key in set(guide_chains.owners(batch.chains)) - set(retained):
        session.editable(key)


def clear(session, batch_id, revision):
    doc = session.document
    if doc.revision != revision:
        raise ValueError("The project changed. Reopen Connect chains.")
    batch = edits.find(edits.config(doc.guiding_surface).batches, batch_id)
    check_release(session, batch)
    edits.save(session, replace(batch, chains=()))
    return batch.id


def check_members(session, config, batch, root, chains):
    doc = session.document
    keys = guide_chains.owners(chains)
    guide_chains.validate(chains, descendants(doc.entities, root))
    guide_chains.verify_tree(doc, chains)
    guide_chain_capture.verify_mirrors(doc, chains)
    check_release(session, batch, keys)
    occupied = guide_batches.membership(b for b in config.batches if b.id != batch.id)
    passes = guide_passes.membership(doc.guiding_surface.combined_passes)
    for k in keys:
        item = session.editable(k)
        if k in occupied or k in passes or k in batch.memberships:
            raise ValueError(f"Release {item.name} from its other batch or combined pass first.")
        if not item.result.asset:
            raise ValueError(f"{item.name} needs evaluated geometry.")


def configure(session, member, root, label, chains, revision, batch_id=""):
    doc = session.document
    if revision != doc.revision or root not in detection.ancestors(doc, member):
        raise ValueError("The project changed. Reopen Connect chains.")
    config = edits.config(doc.guiding_surface)
    batch = target(doc, config, member, batch_id, label)
    rows = tuple(guide_chains.decode(row) for row in chains)
    if len(rows) < 2:
        raise ValueError("Choose two or more chains.")
    check_members(session, config, batch, root, rows)
    install(session, member, config, amended(batch, rows))
    return batch.id


def amended(batch, rows):
    keys = guide_chains.owners(rows)
    removed = set(guide_chains.owners(batch.chains)) - set(keys)
    kept = guide_batches.without(batch, removed)
    return replace(kept, members=tuple(dict.fromkeys((*kept.members, *keys))), chains=rows)


def install(session, member, config, updated):
    policy = dict(skin_tree.preorder(session.document))[member]
    if policy.mode == "FILL":
        session.editable(policy.mode_owner)
        config = avbd.configure_contributor(config, policy.mode_owner, {"build_mode": "FOLLOW"})
    batches = tuple(updated if b.id == updated.id else b for b in config.batches)
    if updated.id not in {b.id for b in batches}:
        batches += (updated,)
    edits.install(session, replace(config, batches=batches))

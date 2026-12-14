"""Authored relationships for skeletal guide extensions."""

from dataclasses import dataclass, replace
from itertools import count

from . import skin_sources


@dataclass(frozen=True, slots=True)
class CombinedPass:
    id: str
    parent_id: str
    label: str
    member_ids: tuple[str, ...] = ()

    def __post_init__(self):
        if not isinstance(self.member_ids, tuple):
            raise ValueError("Pass members must be an immutable sequence of SCP IDs.")
        fields = (self.id, self.parent_id, self.label, *self.member_ids)
        if not all(isinstance(value, str) and value.strip() for value in fields):
            raise ValueError("A guide pass requires valid IDs and a label.")
        if self.parent_id in self.member_ids:
            raise ValueError("A pass cannot contain its own parent.")


def available_name(label, used):
    if label not in used:
        return label
    prefix, _, number = label.rpartition(" ")
    default = prefix == "Pass" and number.isdecimal()
    for index in count(2):
        name = f"Pass {index}" if default else f"{label} ({index})"
        if name not in used:
            return name


def membership(passes):
    index = {}
    if len({p.id for p in passes}) != len(passes):
        raise ValueError("Duplicate guide pass ID.")
    for item in passes:
        for key in item.member_ids:
            if key in index:
                raise ValueError("An SCP can belong to only one combined pass.")
            index[key] = item
    return index


def validate(entities, passes):
    membership(passes)
    for item in passes:
        if item.parent_id not in entities:
            raise ValueError(f"{item.label}: unknown parent SCP.")
        for key in item.member_ids:
            member = entities.get(key)
            if not member or member.parent != item.parent_id or skin_sources.kind(member) != "SCP":
                raise ValueError(f"{item.label}: expected a direct child SCP with geometry.")


def reconcile(guide, entities):
    from .guide_batch_copy import prune

    parents = {e.id: e.parent for e in entities}
    pending = retained(guide.combined_passes, parents)
    prior = None if guide.prior_passes is None else retained(guide.prior_passes, parents)
    selected = replace(guide, combined_passes=pending, prior_passes=prior)
    return prune(selected, parents.keys())


def retained(passes, parents):
    return tuple(
        replace(p, member_ids=tuple(k for k in p.member_ids if parents.get(k) == p.parent_id))
        for p in passes if p.parent_id in parents
    )


def signature(guide, applied=False):
    prior = getattr(guide, "prior_passes", None)
    passes = prior if applied and prior is not None else guide.combined_passes
    return tuple(sorted(
        (p.id, p.parent_id, tuple(sorted(p.member_ids)))
        for p in passes if p.member_ids
    ))


def remap(passes, ids, new_id):
    return tuple(
        CombinedPass(new_id(p), ids[p.parent_id], p.label, tuple(ids[k] for k in p.member_ids))
        for p in passes if p.parent_id in ids and all(k in ids for k in p.member_ids)
    )

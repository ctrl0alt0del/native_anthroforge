"""Ordered paths through the SCP tree. Gaps are authored on the edge to the next path."""
from dataclasses import dataclass, replace


@dataclass(frozen=True, slots=True)
class Chain:
    members: tuple[str, ...]
    depth: float | None = None
    connect: bool = False

    def __post_init__(self):
        if not self.members or not all(isinstance(k, str) and k for k in self.members):
            raise ValueError("A chain requires one or more SCPs.")
        if type(self.connect) is not bool:
            raise ValueError("Choose whether to fill this gap.")
        if self.depth is None:
            if len(self.members) == 1:
                raise ValueError("A single bone needs a fill percentage.")
        elif type(self.depth) not in (int, float) or not 0 < self.depth <= 1:
            raise ValueError("Fill extent must be above zero and at most 100%.")


def decode(row):
    if not isinstance(row, dict) or not isinstance(row.get("members"), (tuple, list)):
        raise ValueError("Expected a chain of SCPs.")
    return Chain(**(row | {"members": tuple(row["members"])}))


def owners(chains):
    return tuple(k for chain in chains for k in chain.members)


def validate(chains, singles):
    if not chains:
        return
    if chains[-1].connect or not any(c.connect for c in chains):
        raise ValueError("Choose at least one gap between neighboring chains.")
    keys = owners(chains)
    if len(set(keys)) != len(keys):
        raise ValueError("Chains cannot share bones. Choose a different base or tip.")
    if set(keys) - singles:
        raise ValueError("Each connected bone needs its own hull in the same batch.")


def verify_tree(document, chains):
    for chain in chains:
        for parent, child in zip(chain.members, chain.members[1:], strict=False):
            if document.entity(child).parent != parent:
                raise ValueError("The hierarchy changed. Review the paths in Connect chains.")


def remap(chains, ids):
    return tuple(replace(c, members=tuple(ids[k] for k in c.members)) for c in chains)


def remaining(chains, removed):
    kept = [not removed.intersection(c.members) for c in chains]
    rows = tuple(replace(c, connect=c.connect and kept[i + 1])
                 for i, c in enumerate(chains) if kept[i])
    return rows if any(c.connect for c in rows) else ()

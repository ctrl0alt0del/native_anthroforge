"""Collapse authored groups while keeping the current hierarchy's external edges."""

from dataclasses import asdict, dataclass

from anthroforge.avbd_runtime import mirror_pairs
from anthroforge.avbd_runtime.build_tree import BuildNode, Patch
from anthroforge.core import guide_batches, guide_passes


@dataclass
class Operation:
    key: str
    rows: list
    batch: guide_batches.Batch | None = None
    standalone: guide_passes.CombinedPass | None = None

    @property
    def name(self):
        item = self.batch or self.standalone
        return item.label if item else self.key


def make_operations(rows, batches, passes):
    scheduled = {}
    owners = guide_batches.membership(batches)
    standalone = guide_passes.membership(passes)
    if owners.keys() & standalone.keys():
        raise ValueError("A standalone combined pass must enter the batch as a unit.")
    for pair in mirror_pairs.groups(rows):
        group = [rows[i] for i in pair]
        owner = group[0]["source"]["owner"]
        op = operation(group, owners.get(owner), standalone.get(owner))
        scheduled.setdefault(op.key, op).rows.extend(group)
    return scheduled


def operation(group, batch, standalone):
    if batch or standalone:
        if any(r["route"] != "follow" for r in group):
            raise ValueError("Only Follow Geometry inputs can participate in a batch or pass.")
    if batch:
        return Operation("batch/" + batch.id, [], batch)
    if standalone:
        return Operation("pass/" + standalone.id, [], standalone=standalone)
    return Operation(group[-1]["id"], [])


def ancestors(owner, parents, last):
    parent = parents.get(owner)
    while parent and parent not in last:
        parent = parents.get(parent)
    return last.get(parent, "")


def dependencies(operations, parents):
    last, prior = {}, {}
    for op in operations.values():
        for row in op.rows:
            key = row["source"]["owner"]
            if key in last and last[key] != op.key:
                prior[op.key] = last[key]
            last[key] = op.key
    for op in operations.values():
        keys = [ancestors(r["source"]["owner"], parents, last) for r in op.rows]
        if op.key in prior:
            keys.append(prior[op.key])
        yield op.key, tuple(dict.fromkeys(k for k in keys if k and k != op.key))


def schedule(rows, batches, passes, parents):
    operations = make_operations(rows, batches, passes)
    edges = dict(dependencies(operations, parents))
    finished = set()
    while operations:
        key = next((k for k in operations if finished.issuperset(edges[k])), None)
        if key is None:
            conflict = ", ".join(op.name for op in operations.values())
            raise ValueError(f"Cyclic guide dependencies involving {conflict}.")
        op = operations.pop(key)
        yield op, edges[key], not operations
        finished.add(key)


def verify_mirrors(batch, rows):
    present = {k: set() for k in batch.members}
    for row in rows:
        source = row["source"]
        present[source["owner"]].add(source["instance"])
    for item in batch.passes:
        if not item.separate or not item.members:
            continue
        expected = set.union(*(present[k] for k in item.members))
        for owner in item.members:
            if missing := expected - present[owner]:
                raise ValueError(f"{batch.label} / {item.label}: {owner} lacks mirrors {sorted(missing)}.")


def partition(batch, rows, start):
    memberships, hulls = batch.memberships, {}
    for slot, row in enumerate(rows, start):
        source = row["source"]
        owner = source["owner"]
        item = memberships.get(owner)
        instance = source["instance"] if not item or item.separate else ""
        key = (item.id if item else owner, instance)
        hulls.setdefault(key, []).append(slot)
    if any((r.hull, r.instance) not in hulls for r in batch.groups):
        raise ValueError(f"{batch.label}: a remeshing assignment refers to a missing hull.")
    return hulls


def patches(batch, rows, start):
    verify_mirrors(batch, rows)
    hulls = partition(batch, rows, start)
    groups = {"": 0}
    result = []
    for key, slots in hulls.items():
        group = groups.setdefault(batch.group(*key), len(groups))
        result.append(Patch(tuple(slots), group))
    return tuple(sorted(result, key=lambda p: len(p.slots) > 1))


def node(op, edges, terminal, start):
    batch = op.batch
    if any(r["settings"] != op.rows[0]["settings"] for r in op.rows):
        raise ValueError(f"{batch.label}: conflicting solver settings.")
    inputs = patches(batch, op.rows, start)
    params = asdict(batch.surface) | {"frames": 18 if terminal else 0}
    return BuildNode(op.key, next(iter(edges), ""), inputs, False, edges[1:], params)

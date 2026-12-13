"""Compile source policies into strategies, outside worker orchestration."""

from collections import defaultdict
from dataclasses import asdict
from typing import Any

from anthroforge.core import skin_source_policy
from anthroforge.core.skin_tree import preorder


def ordered_sources(document: Any, table: Any) -> tuple[list[Any], list[str]]:
    groups: dict[tuple[str, str], list[str]] = defaultdict(list)
    for key, (source, *_) in table.items():
        groups[source.kind, source.owner].append(key)
    solids = skeletal_sources(document, table, groups)
    bulk, displacement = tissue_sources(document, table, groups)
    return [*solids, *bulk], displacement


def skeletal_sources(document: Any, table: Any, groups: Any) -> list[Any]:
    return [
        (key, policy)
        for owner, policy in preorder(document)
        for key in sorted(groups["SCP", owner], key=lambda k: table[k][0].instance)
    ]


def tissue_sources(document: Any, table: Any, groups: Any) -> tuple[list[Any], list[str]]:
    bulk: list[Any] = []
    displacement: list[str] = []
    for obj in document.objects:
        keys = sorted(groups["TISSUE", obj.id], key=lambda k: table[k][0].instance)
        if not keys:
            continue
        selected = skin_source_policy.profile(document, obj)
        if selected.reason:
            raise ValueError(f"{obj.name}: {selected.reason}")
        if selected.phase == "ENCLOSURE":
            bulk.extend((key, skin_source_policy.resolve(document, obj.id)) for key in keys)
        else:
            displacement.extend(keys)
    return bulk, displacement


def compile_steps(request: Any, rows: Any, table: Any) -> list[dict[str, Any]]:
    return [compile_step(row, table[row["id"]][0]) for row in rows]


def compile_step(row: Any, src: Any) -> dict[str, Any]:
    from anthroforge.core.skin_tree import Policy

    if "mode" not in row:
        return row
    policy = Policy(row["mode"], row["mode_owner"])
    if skin_source_policy.route(policy) == "fill":
        raise ValueError(
            f"Fill Region {policy.mode_owner} at {src.owner}: "
            "the qualified regional worker still requires explicit compartment inputs."
        )
    return dict(id=row["id"], route="follow")


def source_record(source: Any) -> dict[str, str]:
    return asdict(source)


def validate_developer_routes(document: Any, rows: Any, table: Any) -> None:
    for row in rows:
        if row.get("route") == "limb":
            raise ValueError("The Limb route has been retired.")
        source = table[row["id"]][0]
        selected = skin_source_policy.profile(document, document.object(source.owner))
        if not selected.inherited and row.get("route", "follow") != "follow":
            raise ValueError(f"{source.owner}: attachment routes require an SCP.")

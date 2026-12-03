"""Compile source policies into strategies, outside worker orchestration."""

from collections import defaultdict
from dataclasses import asdict
from typing import Any

from anthroforge.core import skin_source_policy
from anthroforge.core.skin_avbd_settings import decode
from anthroforge.core.skin_tree import preorder

from . import skin_limb_geometry


def ordered_sources(document: Any, table: Any) -> tuple[list[Any], list[str]]:
    groups: dict[tuple[str, str], list[str]] = defaultdict(list)
    for key, (source, *_) in table.items():
        groups[source.kind, source.owner].append(key)
    solids = skeletal_sources(document, table, groups)
    bulk, displacement = tissue_sources(document, table, groups)
    # Bulk enclosure precedes attachment-specific limbs; preserve skeletal sibling order.
    split = next((i for i, (_, p) in enumerate(solids) if p.limb_owner), len(solids))
    return [*solids[:split], *bulk, *solids[split:]], displacement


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
    config = decode(request.document.guiding_surface.draft_settings.configuration("AVBD"))
    declarations = {r.owner: r for r in config.contributors}
    bases: dict[tuple[str, str], Any] = {}
    return [compile_step(request, row, table[row["id"]][0], declarations, bases) for row in rows]


def compile_step(request: Any, row: Any, src: Any, declarations: Any, bases: Any) -> dict[str, Any]:
    from anthroforge.core.skin_tree import Policy

    if "mode" not in row:
        return row
    policy = Policy(row["mode"], row["mode_owner"], row["limb_owner"])
    strategy = STRATEGIES[skin_source_policy.route(policy)]
    return dict(id=row["id"]) | strategy(request, src, policy, declarations, bases)


def follow(request: Any, src: Any, policy: Any, declarations: Any, bases: Any) -> dict[str, Any]:
    return dict(route="follow")


def limb(request: Any, src: Any, policy: Any, declarations: Any, bases: Any) -> dict[str, Any]:
    return limb_step(request, src, declarations[policy.limb_owner], bases)


def fill(request: Any, src: Any, policy: Any, declarations: Any, bases: Any) -> dict[str, Any]:
    raise ValueError(
        f"Fill Region {policy.mode_owner} at {src.owner}: "
        "the qualified regional worker still requires explicit compartment inputs."
    )


def limb_step(request: Any, src: Any, decl: Any, bases: Any) -> dict[str, Any]:
    key = (decl.owner, src.instance)
    if key not in bases and decl.owner != src.owner:
        raise ValueError(
            f"{src.owner}: limb base {decl.owner} has no preceding physical attachment."
        )
    base = bases.get(key)
    values = skin_limb_geometry.settings(request, src, decl, base)
    if base is None:
        bases[key] = values | {"material": len(bases) + 1}
    else:
        values["continue_id"] = base["material"]
    return dict(route="limb", settings=values)


STRATEGIES = {"follow": follow, "limb": limb, "fill": fill}


def source_record(source: Any) -> dict[str, str]:
    return asdict(source)


def validate_developer_routes(document: Any, rows: Any, table: Any) -> None:
    for row in rows:
        source = table[row["id"]][0]
        selected = skin_source_policy.profile(document, document.object(source.owner))
        if not selected.inherited and row.get("route", "follow") != "follow":
            raise ValueError(f"{source.owner}: attachment routes require an SCP.")

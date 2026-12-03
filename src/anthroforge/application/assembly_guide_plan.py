"""Remap the ordered physical stages of an imported enclosure to destination identities."""

import json
from typing import Any

from anthroforge.core.mirroring import MirrorInstance, parse
from anthroforge.core.skin_sources import contributors

from . import skin_avbd_capture, skin_stage_policy


def ordered(document: Any, plan: Any, kind: str, subset: bool = False) -> list[Any]:
    table = {skin_avbd_capture.identity(row): (row,) for row in contributors(document)}
    bones, tissues = skin_stage_policy.ordered_sources(document, table)
    keys = [key for key, _ in bones] if kind == "bones" else tissues
    if subset and kind in plan:
        available = set(keys)
        plan = {kind: [row for row in plan[kind] if row["id"] in available]}
    return skin_avbd_capture.ordered_rows(plan, kind, keys)


def translated(key: str, ids: dict[str, str]) -> str:
    instance = parse(key)
    if instance is None:
        return ids.get(key, "")
    if instance.source not in ids or instance.rule not in ids:
        return ""
    return MirrorInstance(ids[instance.source], ids[instance.rule]).id


def combined(prep: Any, existing: Any, source: Any, strategy: str) -> str:
    local, external = json.loads(existing.plan), json.loads(source.plan)
    chosen = dict(external if strategy == "apply_source" else local)
    for kind in ("bones", "muscles"):
        if kind not in local and kind not in external:
            continue
        before = ordered(prep.destination, local, kind)
        selected = ordered(prep.source.document, external, kind, subset=True)
        imported = [dict(row, id=key) for row in selected if (key := translated(row["id"], prep.ids))]
        chosen[kind] = [*before, *imported]
    return json.dumps(chosen, sort_keys=True, allow_nan=False)

"""Inspect mixed archives and decode only prerequisites of the chosen skeleton."""

from collections import defaultdict, deque
from typing import Any

from anthroforge.core import graph_records
from anthroforge.core.mirroring import source as original

from . import object_codec, shortcut_codec, storage, vcp_format


def mixed(scene: dict[str, Any]) -> bool:
    if any(row["kind"] in vcp_format.LEGACY for row in scene.get("objects", ())):
        return True
    return any(mixed(row["scene"]) for row in scene.get("reconstruction", {}).get("snapshots", ()))


def records(scene: Any) -> Any:
    for group, kind in (("entities", "SCP"), ("controls", "CONTROL")):
        for row in scene.get(group, ()):
            yield group, kind, row, row
    for row in scene.get("objects", ()):
        yield "objects", row["kind"], row["state"], row


def inventory(scene: Any) -> list[dict[str, Any]]:
    return [dict(id=r["id"], name=r["name"], kind=k.upper(), parent=r.get("parent", ""),
                 anatomy=g == "entities" or k in vcp_format.LEGACY or k in vcp_format.SUPPORTED)
            for g, k, r, _ in records(scene)]


class Selection:
    def __init__(self, scene: Any):
        self.scene = scene
        self.lookup = {r["id"]: (g, k, r, raw) for g, k, r, raw in records(scene)}
        self.extra: dict[str, set[str]] = defaultdict(set)
        self.children: dict[str, list[str]] = defaultdict(list)
        self.drivers = {r["id"]: r for r in scene.get("driving_shortcuts", ())}
        self.selected: set[str] = set()
        self.index_edges()

    def index_edges(self) -> None:
        for key, (group, kind, record, _) in self.lookup.items():
            if group == "entities":
                self.children[record["parent"]].append(key)
            if kind in ("curve", "fiber"):
                for point in record["points"]:
                    if joint := point.get("junction"):
                        self.extra[key].add(joint)
                        self.extra[joint].add(key)
        for key, row in self.drivers.items():
            for formula in row["formulas"]:
                self.extra[formula["target"]["target"]].add(key)

    def subtree(self, keys: Any) -> set[str]:
        found, pending = set(), list(map(original, keys))
        while pending:
            key = pending.pop()
            if key not in found:
                found.add(key)
                pending.extend(self.children.get(key, ()))
        return found

    def visit(self, keys: Any) -> None:
        pending = deque((k, ()) for k in sorted(self.subtree(keys)))
        while pending:
            key, trail = pending.popleft()
            if key in self.selected:
                continue
            self.selected.add(key)
            trail = (*trail, self.label(key))
            for target in sorted(self.dependencies(key, trail)):
                pending.append((target, trail))

    def label(self, key: str) -> str:
        if key in self.lookup:
            return self.lookup[key][2]["name"] + " (" + key + ")"
        return self.drivers.get(key, {}).get("name", key)

    def dependencies(self, key: str, trail: Any) -> set[str]:
        extra = self.extra.get(key, set())
        if key in self.drivers:
            record = shortcut_codec.driver(self.drivers[key])
        elif key in self.lookup:
            group, kind, _, raw = self.lookup[key]
            if kind in vcp_format.LEGACY:
                raise ValueError("Unsupported VCP format in selected anatomy: " + " -> ".join(trail))
            decoders = dict(entities=storage.decode_entity, controls=storage.control, objects=object_codec.decode)
            record = decoders[group](raw)
        else:
            return extra
        return extra | {original(ref.target) for ref in graph_records.references(record)}

    def projected(self, variants: Any) -> Any:
        scene = dict(self.scene)
        for group in ("entities", "controls", "objects"):
            scene[group] = [raw for g, _, r, raw in records(self.scene) if g == group and r["id"] in self.selected]
        self.filter_links(scene)
        self.filter_passes(scene)
        scene["reconstruction"] = reconstruction(self.scene.get("reconstruction", {}), variants)
        return storage.decode_document(scene)

    def filter_passes(self, scene):
        guide = scene.get("guiding_surface", {})
        if "combined_passes" in guide:
            complete = [row for row in guide["combined_passes"]
                        if {row["parent_id"], *row["member_ids"]} <= self.selected]
            scene["guiding_surface"] = dict(guide, combined_passes=complete)

    def filter_mirrors(self, scene: Any) -> None:
        rules = []
        for rule in scene.get("mirror_rules", ()):
            scope = rule.get("scope", ())
            selected = [key for key in scope if key in self.selected]
            if selected or (not scope and rule["target"] in self.selected):
                rules.append(dict(rule, scope=selected))
        scene["mirror_rules"] = rules
        targets = {r["target"] for r in rules}
        scene["mirror_accepted"] = [r for r in scene.get("mirror_accepted", ())
                                    if r["source"] in self.selected and r["rule"] in targets]

    def filter_links(self, scene: Any) -> None:
        self.filter_mirrors(scene)
        for field, key in (("junctions", "id"), ("driving_shortcuts", "id")):
            scene[field] = [r for r in scene.get(field, ()) if r[key] in self.selected]
        scene["shortcuts"] = [r for r in scene.get("shortcuts", ()) if r["reference"]["target"] in self.selected]
        formulas = {f["id"] for d in scene["driving_shortcuts"] for f in d["formulas"]}
        scene["formula_results"] = [r for r in scene.get("formula_results", ()) if r["formula"] in formulas]
        scene["shared_mirror_targets"] = [r for r in scene.get("shared_mirror_targets", ()) if r["source"] in self.selected]


def reconstruction(state: Any, selected: Any) -> dict[str, Any]:
    result = dict(state)
    result["variants"] = [r for r in state.get("variants", ()) if r["id"] in selected]
    retained = {r[key] for r in result["variants"] for key in ("baseline", "current")}
    snapshots = [r for r in state.get("snapshots", ()) if r["id"] in retained]
    for row in snapshots:
        vcp_format.require(row["scene"], "selected snapshot/" + row["id"])
    result["snapshots"] = snapshots
    for key in ("regions", "stages", "reviews", "work"):
        result[key] = [r for r in state.get(key, ()) if not r.get("variant") or r["variant"] in selected]
    return result


def document(scene: Any, keys: Any, options: Any) -> Any:
    from . import vcp_format
    vcp_format.require(scene, "assembly")
    selection = Selection(scene)
    selection.visit(keys)
    if options.get("include_attached_tissues"):
        raise ValueError("Legacy VCPs have no accepted guide provenance. Select bones explicitly.")
    return selection.projected(options.get("variants", ()))


def skeleton_inventory(source: Any) -> Any:
    from types import SimpleNamespace

    from . import assembly_codec

    if source.document is not None:
        return source.document
    scene = source.metadata["document"]
    bones = [SimpleNamespace(**{k: row[k] for k in ("id", "name", "parent")}) for row in scene["entities"]]
    imports = tuple(assembly_codec.provenance(r) for r in scene.get("imports", ()))
    return SimpleNamespace(id=scene["id"], entities=bones, imports=imports)

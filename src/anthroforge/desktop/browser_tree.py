"""Small canonical construction references for the stage hierarchy."""

from anthroforge.application.workspace_policy import object_anatomy
from anthroforge.core.mirroring import source

from .construction_changes import relationships_changed


def changed(changes, full):
    return full or bool(changes.objects or changes.controls) or relationships_changed(changes)


def links(document, item):
    keys = set(document.registry.consumers.get(item.id, ())) | object_anatomy(item)
    keys.add(getattr(item, "parent", "") or getattr(item, "follow", ""))
    return {source(key) for key in keys if key}


def owners(document, key):
    pending, visited, result = [key], set(), set()
    while pending:
        current = pending.pop()
        if current in visited:
            continue
        visited.add(current)
        if current in document.registry.anatomy:
            result.add(current)
        elif current in document.registry.records:
            pending.extend(links(document, document.object(current)))
    return sorted(result)


def references(document, records):
    fields = ("id", "name", "kind", "readonly", "status")
    return [
        dict({name: row.get(name) for name in fields}, owners=owners(document, key))
        for key, row in records.items()
    ]

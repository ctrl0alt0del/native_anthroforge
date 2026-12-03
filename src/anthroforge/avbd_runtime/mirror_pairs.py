"""Incremental checkpoint boundaries for physical SCP instances in authored order."""


def compatible(first, second):
    a, b = first.get("source", {}), second.get("source", {})
    return (
        first.get("route") == second.get("route") == "follow"
        and first.get("settings", {}) == second.get("settings", {})
        and a.get("kind") == b.get("kind") == "SCP"
        and bool(a.get("owner"))
        and a["owner"] == b.get("owner")
        and not a.get("instance")
        and bool(b.get("instance"))
    )


def groups(bones):
    index = 0
    while index < len(bones):
        paired = 0 < index < len(bones) - 1 and compatible(bones[index], bones[index + 1])
        end = index + (2 if paired else 1)
        yield tuple(range(index, end))
        index = end

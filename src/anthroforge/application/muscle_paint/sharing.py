"""Describe an Update conflict using visible Fiber and consumer names."""

from anthroforge.core.mirroring import parse


def label(value):
    text = " ".join(value.split())
    return text if len(text) <= 32 else text[:23] + "…" + text[-8:]


def named_consumer(doc, key):
    record = doc.registry.records.get(key)
    if name := getattr(record, "name", ""):
        return label(name)
    for control in doc.controls:
        if control.id == key:
            return label(control.name)
    for item in (*doc.shortcuts, *doc.driving_shortcuts):
        if item.id == key:
            return label(item.label) or "a shortcut"
    return ""


def consumers(doc, users):
    direct = [key for key in users if not parse(key)]
    mirrors = len(users) - len(direct)
    names = sorted(filter(None, (named_consumer(doc, key) for key in direct)), key=str.casefold)
    parts = names[:1]
    other = len(direct) - len(parts)
    if other:
        parts.append("another object" if other == 1 else f"{other} other objects")
    if mirrors:
        parts.append("1 mirror" if mirrors == 1 else f"{mirrors} mirrors")
    return " and ".join(parts)


def conflict(doc, draft, key, users, *, junction=False):
    fiber = label(doc.object(key).name.removeprefix(draft.name + " "))
    subject = f"A junction on {fiber}" if junction else fiber
    action = "Keep the current count" if draft.revision == draft.fitted else "Undo the edit"
    return ValueError(f"{subject} is shared by {consumers(doc, users)}. "
                      f"{action} or start a new painting.")

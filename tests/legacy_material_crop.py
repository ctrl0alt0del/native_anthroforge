"""Build the authored material-cut record that earlier 0.4.5 files persisted."""

from dataclasses import replace

from anthroforge.application import object_operations


def install(session, target, **changes):
    item = session.document.object(target)
    session.begin()
    object_operations.install(session, replace(item, crop=replace(item.crop, **changes)))
    session.commit()
    session.wait()

"""Find neighboring, unshared paths without anatomical labels, units or a fixed digit count."""
from collections import Counter

from anthroforge.core.entities import descendants

from . import guide_chain_geometry as geometry


def ancestors(doc, key):
    while key:
        yield key
        key = doc.entity(key).parent


def common(doc, keys):
    shared = set.intersection(*(set(ancestors(doc, key)) for key in keys))
    return next((p for p in ancestors(doc, keys[0]) if p in shared), "")


class Region:
    def __init__(self, context):
        self.context = context
        self.doc = context.document
        self.children = self.doc.index.structure.children
        self.bones = {}

    def bone(self, key):
        if key not in self.bones:
            self.bones[key] = geometry.evaluated(self.context, key)
        return self.bones[key]

    # Expand across short supports until reaching the next shared shaft.
    def scope(self, member):
        root = member
        for key in ancestors(self.doc, member):
            bone = self.bone(key)
            if bone and bone.slender:
                forks = [k for k in self.children.get(key, ()) if self.children.get(k)]
                if len(forks) >= 2 or (not forks and self.fork(key)):
                    return key
                if self.fork(root):
                    return root
                if member == key and len(forks) == 1 and self.fork(forks[0]):
                    return key
            if self.fork(key):
                root = key
        return root

    def fork(self, key):
        children = self.children.get(key, ())
        if len(children) < 2:
            return False
        main = [k for k in children if self.children.get(k) or self.shaft(k)]
        return len(main) > 1 or all(not self.children.get(k) for k in children)

    def shaft(self, key):
        bone = self.bone(key)
        return bone and bone.slender

    def collect(self, root):
        keys = descendants(self.doc.entities, root)
        parent = self.doc.entity(root).parent
        if parent:
            self.bone(parent)
        selected = [e.id for e in self.doc.entities if e.id in keys]
        return {k: self.bone(k) for k in selected if self.bone(k)}

    def paths(self, key, bones):
        children = [k for k in self.children.get(key, ()) if k in bones]
        if not children:
            return [(key,)]
        tails = [path for k in children for path in self.paths(k, bones)]
        continuing = [path for path in tails if len(path) > 1]
        if not continuing:
            return [(key, *path) for path in tails]
        longest = max(sum(bones[k].length for k in path) for path in continuing)
        # A small terminal spur alongside a continuing path is still selectable manually.
        return [(key, *path) for path in tails
                if len(path) > 1 or bones[path[0]].length >= longest * .35]

    def candidates(self, bones):
        starts = [k for k in bones if self.doc.entity(k).parent not in bones]
        paths = [path for key in starts for path in self.paths(key, bones)]
        count = Counter(k for path in paths for k in path)
        result = []
        for path in paths:
            tail = [k for k in path if count[k] == 1]
            start = next((i for i, k in enumerate(tail) if bones[k].slender), 0)
            if tail:
                result.append(tail[start:])
        return result

    def segments(self, bones):
        return {k: geometry.segment(self.context, k, self.bones) for k in bones}


def ordered(paths, segments):
    if len(paths) < 2:
        return paths
    across = geometry.projection(segments, paths)[0]
    return sorted(paths, key=lambda path: segments[path[-1]][1] @ across)

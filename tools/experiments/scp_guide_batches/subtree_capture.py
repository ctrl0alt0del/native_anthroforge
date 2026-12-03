"""Capture one maximal rooted Follow component and its actual physical instances."""

import json
import sys
from pathlib import Path
from types import SimpleNamespace

from anthroforge.core.skin_tree import preorder
from tools.experiments.scp_guide_batches.study import capture_project, follow_inputs


def rooted_component(document, policies, owner):
    parent = document.entity(owner).parent
    while parent and policies[parent].mode == policies[owner].mode:
        owner, parent = parent, document.entity(parent).parent
    return owner


def capture(package, dist, directory):
    args = SimpleNamespace(project=package, dist=dist, serial=False, width=None, limit=None)
    _, request = capture_project(args)
    directory.mkdir(parents=True)
    follow_inputs(args, request, directory)
    rows = json.loads((directory / "recipe.json").read_text())["bones"]
    policies = dict(preorder(request.document))
    members = []
    for row in rows:
        source = row["source"]
        root = rooted_component(request.document, policies, source["owner"])
        members.append(dict(component=root, **source))
    (directory / "components.json").write_text(json.dumps(members))


if __name__ == "__main__":
    capture(*map(Path, sys.argv[1:]))

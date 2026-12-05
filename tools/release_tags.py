"""Read published main and its version tags together, independent of local tags."""

import re
import subprocess

MAIN = "refs/remotes/origin/main"
TAGS = "refs/anthroforge/origin-tags/"


def git(root, *args):
    return subprocess.check_output(["git", *args], cwd=root, text=True, encoding="utf-8").strip()


def refresh(root):
    git(
        root,
        "fetch",
        "--atomic",
        "--prune",
        "--no-tags",
        "origin",
        "+refs/heads/*:refs/remotes/origin/*",
        "+refs/tags/*:" + TAGS + "*",
    )


def versions_by_commit(root):
    result = {}
    fmt = "%(refname) %(objectname) %(*objectname)"
    for line in git(root, "for-each-ref", "--format=" + fmt, TAGS).splitlines():
        ref, *objects = line.split()
        match = re.fullmatch(r"v?([0-9]+\.[0-9]+\.[0-9]+)", ref.removeprefix(TAGS))
        if match:
            version = match[1]
            rank = tuple(map(int, version.split(".")))
            result.setdefault(objects[-1], []).append((rank, version))
    return result


def main_versions(root, commit):
    versions = versions_by_commit(root)
    for ancestor in git(root, "rev-list", "--first-parent", commit).splitlines():
        if ancestor in versions:
            yield from (version for _, version in sorted(versions[ancestor], reverse=True))


def main_version(root, commit):
    version = next(main_versions(root, commit), None)
    if version:
        return version
    raise ValueError("Publish a release tag such as 0.4.6 on main to enable builds.")

"""Inspect recent branch tips against published main without changing a checkout."""

import json
import subprocess
import time

from release_tags import MAIN, git, main_version, refresh

LOCAL = "refs/heads/"
REMOTE = "refs/remotes/origin/"


def ref_rows(root, cutoff):
    fmt = "%(refname)%09%(objectname)%09%(committerdate:unix)%09%(symref)"
    lines = git(root, "for-each-ref", "--format=" + fmt, LOCAL, REMOTE).splitlines()
    groups = {}
    for line in lines:
        ref, sha, when, *symbol = line.split("\t")
        name = ref.removeprefix(LOCAL).removeprefix(REMOTE)
        if any(symbol) or (int(when) < cutoff and name != "main"):
            continue
        groups.setdefault((name, sha), []).append(ref)
    return groups


def scope_label(refs):
    if len(refs) == 2:
        return "local + origin"
    return "local" if refs[0].startswith(LOCAL) else "origin"


def missing_commits(root, base, tip):
    lines = git(root, "log", "--format=%H%x09%cs%x09%s", base + ".." + tip).splitlines()
    return [line.split("\t", 2) for line in lines]


def local_branch(root):
    ref = git(root, "rev-parse", "--symbolic-full-name", "HEAD")
    return ref if ref.startswith(LOCAL) else None


def current_view(root, main):
    ref = local_branch(root)
    if ref is None:
        return None
    sha = git(root, "rev-parse", ref)
    return dict(
        ref=ref, sha=sha, name=ref.removeprefix(LOCAL), missing=missing_commits(root, sha, main)
    )


def comparison(root, main, name, sha, refs):
    behind, ahead = map(
        int, git(root, "rev-list", "--left-right", "--count", main + "..." + sha).split()
    )
    return dict(
        name=name,
        scope=scope_label(refs),
        ref=MAIN if MAIN in refs else refs[0],
        sha=sha,
        ahead=ahead,
        behind=behind,
        commits=missing_commits(root, main, sha),
    )


def inventory(root):
    refresh(root)
    main = git(root, "rev-parse", MAIN)
    groups = ref_rows(root, time.time() - 21 * 86400)
    rows = [comparison(root, main, name, sha, refs) for (name, sha), refs in groups.items()]
    rows.sort(key=lambda row: (row["ref"] != MAIN, -row["ahead"], row["name"], row["scope"]))
    info = dict(main=main, branches=rows, current=current_view(root, main))
    try:
        return dict(info, version=main_version(root, main))
    except ValueError as error:
        return dict(info, version=None, error=str(error))


def revision(root, ref=MAIN):
    if ref != MAIN and (not ref.startswith(LOCAL) or ref != local_branch(root)):
        raise ValueError(
            "Select published main or the branch currently checked out. Refresh and retry."
        )
    main = git(root, "rev-parse", MAIN)
    sha = git(root, "rev-parse", "--verify", ref)
    return dict(commit=sha, main=main, version=main_version(root, main), branch=ref)


def cli(root, args):
    if args == ["list"]:
        print(json.dumps(inventory(root)))
        return
    if len(args) != 5 or args[0] not in ("quick", "full", "native"):
        raise ValueError("Choose Main or Current branch, then select a build.")
    from portable_update import run_selected

    refresh(root)
    target = revision(root, args[1])
    if args[2:] != [target["commit"], target["main"], target["version"]]:
        raise ValueError(
            "The selected branch, published main or its release tag moved. Refresh and retry."
        )
    run_selected(root, args[0], target)


if __name__ == "__main__":
    import sys
    from pathlib import Path

    try:
        cli(Path(__file__).resolve().parents[1], sys.argv[1:])
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))

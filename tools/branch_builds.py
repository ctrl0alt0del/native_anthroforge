"""Inspect recent branch tips against published main without changing a checkout."""

import json
import subprocess
import time
import tomllib

from release_candidate import git
from release_evidence import version_number

MAIN = "refs/remotes/origin/main"
LOCAL = "refs/heads/"
REMOTE = "refs/remotes/origin/"


def refresh(root):
    git(root, "fetch", "--prune", "--no-tags", "origin", "+refs/heads/*:" + REMOTE + "*")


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


def comparison(root, main, name, sha, refs):
    behind, ahead = map(
        int, git(root, "rev-list", "--left-right", "--count", main + "..." + sha).split()
    )
    lines = git(root, "log", "--format=%H%x09%cs%x09%s", main + ".." + sha).splitlines()
    return dict(
        name=name,
        scope=scope_label(refs),
        ref=MAIN if MAIN in refs else refs[0],
        sha=sha,
        ahead=ahead,
        behind=behind,
        commits=[line.split("\t", 2) for line in lines],
    )


def inventory(root):
    refresh(root)
    main = git(root, "rev-parse", MAIN)
    groups = ref_rows(root, time.time() - 21 * 86400)
    rows = [comparison(root, main, name, sha, refs) for (name, sha), refs in groups.items()]
    rows.sort(key=lambda row: (row["ref"] != MAIN, -row["ahead"], row["name"], row["scope"]))
    return {"main": main, "branches": rows}


def revision(root, ref, sha):
    if (ref != "HEAD" and not ref.startswith((LOCAL, REMOTE))) or git(
        root, "rev-parse", "--verify", ref
    ) != sha:
        raise ValueError("The selected branch moved. Refresh and select its current tip.")
    metadata = tomllib.loads(git(root, "show", f"{sha}:pyproject.toml"))
    return dict(
        commit=sha,
        main=git(root, "rev-parse", MAIN),
        version=version_number(metadata["project"]["version"]),
        branch=ref,
    )


def cli(root, args):
    if args == ["list"]:
        print(json.dumps(inventory(root)))
        return
    if len(args) != 3 or args[0] not in ("quick", "full"):
        raise ValueError("Choose a branch and a Quick or Full build.")
    from portable_update import run_selected

    refresh(root)
    run_selected(root, args[0], revision(root, args[1], args[2]))


if __name__ == "__main__":
    import sys
    from pathlib import Path

    try:
        cli(Path(__file__).resolve().parents[1], sys.argv[1:])
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))

"""Keep development packaging away from the versioned installation."""

from pathlib import Path


def staging_path(path: Path) -> Path:
    target = path.resolve()
    for parent in (target, *target.parents):
        if parent.name.lower() == "dist" and (parent.parent / ".git").exists():
            raise ValueError(f"Use release_candidate.py promote to write to {parent}")
    return target

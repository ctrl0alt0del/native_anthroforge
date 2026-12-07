"""Ship the isolated worker and its locked binary wheels alongside the existing Python runtime."""

import shutil
from importlib.metadata import distribution
from pathlib import Path


def install(root: Path, target: Path) -> None:
    source = root / "src/anthroforge/harmonic_runtime"
    shutil.copytree(
        source, target, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__")
    )
    for name in ("libigl", "warp-lang"):
        copy_distribution(name, target / "packages")


def copy_distribution(name: str, target: Path) -> None:
    package = distribution(name)
    for relative in package.files or ():
        if ".." in relative.parts or "__pycache__" in relative.parts:
            continue
        dest = target / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(package.locate_file(relative), dest)

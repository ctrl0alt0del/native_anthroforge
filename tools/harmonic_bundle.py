"""Ship the isolated worker and its locked binary wheels alongside the existing Python runtime."""

import shutil
from importlib.metadata import distribution
from pathlib import Path

import PySide6


def install(root: Path, target: Path) -> None:
    source = root / "src/anthroforge/harmonic_runtime"
    shutil.copytree(
        source, target, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__")
    )
    install_interpreter(target)
    for name in ("libigl", "warp-lang"):
        copy_distribution(name, target / "packages")


VC_RUNTIME = (
    "msvcp140.dll",
    "msvcp140_1.dll",
    "msvcp140_2.dll",
    "concrt140.dll",
    "vcruntime140.dll",
    "vcruntime140_1.dll",
)


def install_interpreter(target: Path) -> None:
    # The qualified AVBD worker has an older private MSVC runtime. libigl needs the Qt toolset.
    launcher = target / "python"
    launcher.mkdir(exist_ok=True)
    shared = target.parent / "_runtime/avbd/python"
    for name in ("python.exe", "python312.dll", "python3.dll"):
        shutil.copy2(shared / name, launcher / name)
    runtime = Path(PySide6.__file__).parent
    for library in VC_RUNTIME:
        shutil.copy2(runtime / library, launcher / library)
    paths = ["../../_runtime/avbd/python/" + p for p in ("Lib", "DLLs", "Lib/site-packages")]
    (launcher / "python312._pth").write_text(
        "\n".join([*paths, "import site", ""]), encoding="utf-8"
    )


def copy_distribution(name: str, target: Path) -> None:
    package = distribution(name)
    for relative in package.files or ():
        if ".." in relative.parts or "__pycache__" in relative.parts:
            continue
        dest = target / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(package.locate_file(relative), dest)

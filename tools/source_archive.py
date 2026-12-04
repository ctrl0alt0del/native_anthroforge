"""Create the corresponding application source archive without SDKs or local outputs."""

import argparse
import subprocess
import zipfile
from pathlib import Path

from avbd_sources import include_source
from boolean_dependencies import archive_headers
from release_paths import staging_path

from anthroforge import __version__

ROOT = Path(__file__).resolve().parents[1]
FOLDERS = ("src", "native", "tests", "tools", "docs", "examples", "licenses", ".github", ".vscode")


def sources():
    for path in ROOT.iterdir():
        if path.name in (".git", "__init__.py") or path.name.endswith(".anthroforge.lock"):
            continue
        if path.is_file() and path.suffix in (".md", ".toml", ".lock", ".json", ".txt", ".py"):
            yield path
        elif path.is_file() and (path.name.startswith(".") or path.name == "LICENSE"):
            yield path
    for folder in FOLDERS:
        for path in (ROOT / folder).rglob("*"):
            if path.is_file() and "__pycache__" not in path.parts:
                yield path


def main():
    args = arguments()
    target = staging_path(args.output)
    target.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in tracked_sources() if args.tracked_only else sources():
            archive.write(path, "anthroforge/" + path.relative_to(ROOT).as_posix())
        archive_headers(archive)
        include_source(archive, args.avbd_runtime)
    print(target)


def tracked_sources():
    names = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode("utf-8")
    return (ROOT / name for name in names.split("\0") if name)


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    stage = ROOT / "build/portable" / __version__
    parser.add_argument("--tracked-only", action="store_true")
    parser.add_argument(
        "--output", type=Path, default=stage / f"AnthroForge-{__version__}-source.zip"
    )
    parser.add_argument(
        "--avbd-runtime",
        type=Path,
        default=stage / "AnthroForge.dist/anthroforge/_runtime/avbd",
    )
    return parser.parse_args()


if __name__ == "__main__":
    main()

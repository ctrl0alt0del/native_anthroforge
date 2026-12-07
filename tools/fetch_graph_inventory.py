"""Fetch the graph SCP test inventory (specification §10) into a folder outside the repository.

The meshes come from the BodyParts3D mirror at one pinned commit (tools/graph_inventory.json).
Each file is checked against its size, its git blob SHA-1 from the mirror's tree and, once known,
its SHA-256 before it is kept; a file that does not match is never written. Meshes are never
committed. The credit the licence requires is written beside them.

    python -I tools/fetch_graph_inventory.py --dest D:/data/bodyparts3d [--seed DIR] [--check]
        [--pin]

--seed copies matching files from a local folder instead of downloading them, --check only
verifies what is already there (no network), and --pin records the SHA-256 of every verified
file in the manifest.
"""

import argparse
import hashlib
import json
import os
import sys
import tempfile
import urllib.request
from pathlib import Path
from typing import Any

MANIFEST = Path(__file__).with_name("graph_inventory.json")
REPOSITORY = Path(__file__).resolve().parents[1]
AGENT = "anthroforge-inventory"  # Generic client name for the download requests.


def main(argv: list[str] | None = None) -> int:
    args = _arguments(argv)
    manifest = json.loads(MANIFEST.read_text("utf-8"))
    dest = _destination(Path(args.dest), create=not args.check)
    states = {
        entry["fma"]: _fetch(entry, manifest["source"], dest, args) for entry in manifest["bones"]
    }
    for fma, state in states.items():
        print(f"{fma:9s} {state}")
    if args.pin:
        _pin(manifest, dest)
    if not args.check:
        _credit(dest, manifest)
    return 0 if all(state != "missing" for state in states.values()) else 1


def _arguments(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dest", required=True, help="Folder outside the repository.")
    parser.add_argument("--seed", help="Local folder with some of the files, used first.")
    parser.add_argument("--check", action="store_true", help="Only verify what is there.")
    parser.add_argument("--pin", action="store_true", help="Record SHA-256 of verified files.")
    return parser.parse_args(argv)


def _destination(path: Path, create: bool) -> Path:
    folder = path.resolve()
    if folder == REPOSITORY or REPOSITORY in folder.parents:
        raise SystemExit("The inventory must stay outside the repository.")
    if create:
        folder.mkdir(parents=True, exist_ok=True)
    return folder


def _fetch(entry: dict[str, Any], source: dict[str, Any], dest: Path, args: Any) -> str:
    target = dest / f"{entry['fma']}.stl"
    if target.exists() and _verified(target.read_bytes(), entry):
        return "present"
    if args.check:
        return "missing"
    seeded = _seeded(entry, args.seed)
    data = seeded if seeded is not None else _downloaded(entry, source)
    if not _verified(data, entry):
        raise SystemExit(f"{entry['fma']} does not match its checksums; nothing was written.")
    _write(target, data)
    return "seeded" if seeded is not None else "downloaded"


def _verified(data: bytes, entry: dict[str, Any]) -> bool:
    if len(data) != entry["size"] or _git_sha1(data) != entry["git_sha1"]:
        return False
    return entry["sha256"] is None or hashlib.sha256(data).hexdigest() == entry["sha256"]


def _git_sha1(data: bytes) -> str:
    """The blob id git gives the file, as the mirror's tree lists it."""
    header = f"blob {len(data)}\0".encode()
    return hashlib.sha1(header + data, usedforsecurity=False).hexdigest()


def _seeded(entry: dict[str, Any], seed: str | None) -> bytes | None:
    path = Path(seed) / f"{entry['fma']}.stl" if seed else None
    if path is None or not path.is_file():
        return None
    data = path.read_bytes()
    return data if _verified(data, entry) else None


def _downloaded(entry: dict[str, Any], source: dict[str, Any]) -> bytes:
    url = "https://raw.githubusercontent.com/{repository}/{commit}/{folder}/".format(**source)
    request = urllib.request.Request(url + f"{entry['fma']}.stl", headers={"User-Agent": AGENT})
    with urllib.request.urlopen(request, timeout=120) as response:
        data: bytes = response.read()
    return data


def _write(target: Path, data: bytes) -> None:
    descriptor, name = tempfile.mkstemp(prefix=".inventory-", dir=target.parent)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(data)
        os.replace(name, target)
    finally:
        Path(name).unlink(missing_ok=True)


def _pin(manifest: dict[str, Any], dest: Path) -> None:
    for entry in manifest["bones"]:
        target = dest / f"{entry['fma']}.stl"
        if target.exists() and _verified(target.read_bytes(), entry):
            entry["sha256"] = hashlib.sha256(target.read_bytes()).hexdigest()
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", "utf-8", newline="\n")


def _credit(dest: Path, manifest: dict[str, Any]) -> None:
    lines = [manifest["source"]["credit"], "", *manifest["notes"].values(), ""]
    lines += [
        f"{entry['fma']}.stl  {entry['bone']}: {entry['name']}" for entry in manifest["bones"]
    ]
    (dest / "CREDIT.txt").write_text("\n".join(lines) + "\n", "utf-8")


if __name__ == "__main__":
    sys.exit(main())

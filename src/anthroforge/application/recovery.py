"""Owned recovery packages with metadata, atomic writes and bounded retention."""

import hashlib
import json
import os
import zipfile
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from threading import Event
from typing import Any
from uuid import uuid4

from anthroforge.core.document import Document

from .resources import Resources
from .skin_checkpoint_storage import needs_extended
from .storage import FileLock, atomic_save


def project_group(document: Document, origin: str) -> str:
    identity = str(document.id) + os.path.normcase(origin)
    return hashlib.sha256(identity.encode()).hexdigest()[:24]


def metadata(document: Document, origin: str) -> dict[str, Any]:
    return dict(
        schema=1,
        group=project_group(document, origin),
        name=Path(origin).stem if origin else document.name,
        origin=origin,
        revision=document.revision,
        created=datetime.now(UTC).isoformat(),
    )


def inspect(path: Path) -> dict[str, Any]:
    with zipfile.ZipFile(path) as archive:
        entry = archive.getinfo("recovery.json")
        if entry.file_size > 65536:
            raise ValueError("Recovery metadata is too large.")
        data = json.loads(archive.read(entry))
    if not isinstance(data, dict) or data.get("schema") != 1:
        raise ValueError("Unsupported recovery metadata.")
    if any(not isinstance(data.get(key), str) for key in ("group", "name", "origin", "created")):
        raise ValueError("Invalid recovery metadata.")
    return {**data, "path": str(path.resolve())}


def project_key(row: dict[str, Any]) -> tuple[str, str]:
    if row["origin"]:
        return "saved", os.path.normcase(os.path.normpath(row["origin"]))
    return "untitled", row["group"]


def expired_copies(
    rows: list[dict[str, Any]], max_files: int, superseded: tuple[str, str] | None
) -> Iterator[Path]:
    kept: set[tuple[str, str]] = set()
    for row in rows:
        key = project_key(row)
        if key == superseded or key in kept or len(kept) >= max_files:
            yield Path(row["path"])
        else:
            kept.add(key)


class RecoveryStore:
    def __init__(self, directory: Path) -> None:
        self.directory = directory.resolve()

    def owns(self, path: Path) -> bool:
        return path.resolve().parent == self.directory and path.name.startswith("autosave-")

    def scan(self) -> tuple[list[dict[str, Any]], int]:
        rows, unreadable = [], 0
        for path in self.directory.glob("autosave-*.anthroforge*"):
            if path.suffix.lower() not in (".anthroforge", ".anthroforgex"):
                continue
            try:
                rows.append(inspect(path))
            except (OSError, ValueError, KeyError, zipfile.BadZipFile):
                unreadable += 1
        return sorted(rows, key=lambda row: (row["created"], row["path"]), reverse=True), unreadable

    def write(
        self, document: Document, resources: Resources, origin: str, cancel: Event, max_files: int
    ) -> dict[str, Any]:
        self.directory.mkdir(parents=True, exist_ok=True)
        info = metadata(document, origin)
        suffix = ".anthroforgex" if needs_extended(document) else ".anthroforge"
        path = self.directory / f"autosave-{info['group']}-{uuid4().hex}{suffix}"
        atomic_save(path, document, resources, cancel, info)
        superseded = ("untitled", project_group(document, "")) if origin else None
        warning = self.prune(max_files, superseded)
        return {**info, "path": str(path), "warning": warning}

    def prune(self, max_files: int, superseded: tuple[str, str] | None = None) -> str:
        rows, _ = self.scan()
        failures = 0
        for path in reversed(list(expired_copies(rows, max_files, superseded))):
            try:
                self.remove(path)
            except (OSError, ValueError):
                failures += 1
        return f"Could not remove {failures} older recovery copies." if failures else ""

    def remove(self, path: Path) -> None:
        if not self.owns(path):
            raise ValueError("This file is not an owned recovery copy.")
        lock = FileLock(path)
        try:
            path.unlink(missing_ok=True)
        finally:
            lock.close()
        Path(str(path) + ".lock").unlink(missing_ok=True)

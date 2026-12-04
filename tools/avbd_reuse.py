"""Reuse an unchanged, checksum-verified private runtime during application-only releases."""

import hashlib
import json
import os
import shutil
from pathlib import Path


def configured(target):
    value = os.environ.get("AF_AVBD_BUNDLE")
    if not value:
        return False
    source = Path(value).resolve()
    manifest = json.loads((source / "manifest.json").read_text())
    if manifest.get("schema") != 1:
        raise ValueError("Unsupported qualified AVBD bundle schema.")
    verify(source, manifest)
    shutil.copytree(source, target)
    return True


def verify(source, manifest):
    for name, record in manifest["files"].items():
        path = (source / name).resolve()
        if not path.is_relative_to(source):
            raise ValueError("AVBD manifest path escaped its runtime.")
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if digest != record["sha256"] or path.stat().st_size != record["size"]:
            raise ValueError("Qualified AVBD bundle changed: " + name)

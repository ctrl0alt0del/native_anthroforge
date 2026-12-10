"""Full-history project payloads. Immutable blobs share one ZIP64 archive with its manifest."""

import hashlib
import io
import json
import os
import struct
import weakref
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any, BinaryIO
from zipfile import ZIP_STORED, ZipFile

import numpy as np
import zstandard as zstd

from .skin_assets import SkinAsset


class Writer(ZipFile):
    def blob(self, data: bytes) -> str:
        digest = hashlib.sha256(data).hexdigest()
        name = "blobs/" + digest
        if name not in self.NameToInfo:
            self.writestr(name, zstd.ZstdCompressor(level=3).compress(data), ZIP_STORED)
        return digest

    def graph(self, name: str, data: bytes) -> None:
        parts = [self.blob(part) for part in graph_parts(data)]
        self.writestr(name + ".parts", json.dumps(parts))

    def checkpoint(self, key: str, asset: Any) -> None:
        if isinstance(asset.arrays, CheckpointArrays):
            files = asset.arrays.files
            for digest in files.values():
                name = "blobs/" + digest
                if name not in self.NameToInfo:
                    self.writestr(name, asset.arrays.archive.read(name), ZIP_STORED)
        else:
            files = {name: self.blob(value.tobytes()) for name, value in asset.arrays.items()}
        self.writestr(f"skin/{key}/files.json", json.dumps(files))


def graph_parts(data: bytes) -> tuple[bytes, ...]:
    """Isolate the original compressed source member and retain its ZIP headers verbatim."""
    with ZipFile(io.BytesIO(data)) as nested:
        sources = [
            f for f in nested.infolist() if f.filename.startswith("source/") and not f.is_dir()
        ]
    if len(sources) != 1:
        return (data,)
    source = sources[0]
    name, extra = struct.unpack_from("<HH", data, source.header_offset + 26)
    start = source.header_offset + 30 + name + extra
    end = start + source.compress_size
    return data[:start], data[start:end], data[end:]


def shared_file(path: Path) -> BinaryIO:
    """A checkpoint pins its file generation across atomic replacement, including on Windows."""
    if os.name != "nt":
        return path.open("rb")
    import _winapi
    import msvcrt

    handle = _winapi.CreateFile(str(path), _winapi.GENERIC_READ, 7, 0, 3, 0, 0)
    try:
        fd = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
    except BaseException:
        _winapi.CloseHandle(handle)
        raise
    return os.fdopen(fd, "rb")


class Reader(ZipFile):
    packed = False

    def __init__(self, path: Path) -> None:
        stream = shared_file(path)
        try:
            super().__init__(stream)
        except BaseException:
            stream.close()
            raise
        self._release = weakref.finalize(self, stream.close)

    def close(self) -> None:
        super().close()
        if release := getattr(self, "_release", None):
            release()

    def blob(self, digest: str) -> bytes:
        data = zstd.ZstdDecompressor().decompress(self.read("blobs/" + digest))
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError("Project blob checksum mismatch.")
        return data

    def graph(self, name: str) -> bytes:
        return b"".join(self.blob(key) for key in json.loads(self.read(name + ".parts")))


class PackedCheckpoint(SkinAsset):
    @classmethod
    def from_record(cls, archive: Reader, key: str, row: Any) -> "PackedCheckpoint":
        metadata = json.dumps(
            row["metadata"], sort_keys=True, allow_nan=False, separators=(",", ":")
        )
        return cls(CheckpointArrays(archive, key, row), metadata.encode(), key)

    @property
    def bytes(self) -> int:
        # Profiling counts resident data. The restart buffers belong to the archive.
        return len(self.metadata) + sum(len(k) + len(v) for k, v in self.arrays.files.items())


class CheckpointArrays(Mapping[str, Any]):
    def __init__(self, archive: Reader, key: str, row: Any) -> None:
        self.archive = archive
        self.files = json.loads(archive.read(f"skin/{key}/files.json"))
        if set(self.files) != set(row["arrays"]) or row["digest"] != key:
            raise ValueError("Invalid checkpoint resource index.")
        for digest in self.files.values():
            archive.getinfo("blobs/" + digest)

    def __len__(self) -> int:
        return len(self.files)

    def __iter__(self) -> Iterator[str]:
        return iter(self.files)

    def __getitem__(self, name: str) -> Any:
        return np.frombuffer(self.archive.blob(self.files[name]), dtype=np.uint8)

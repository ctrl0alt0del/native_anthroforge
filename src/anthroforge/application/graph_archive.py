"""Access to the original source member shared by graph SCPs from the same import."""

import struct
from typing import Any
from zipfile import ZipFile, ZipInfo

from . import graph_scp


def compressed_span(data: bytes, member: ZipInfo) -> tuple[int, int]:
    """Skip the local ZIP header, including its variable name and extra fields."""
    name, extra = struct.unpack_from("<HH", data, member.header_offset + 26)
    start = member.header_offset + 30 + name + extra
    return start, start + member.compress_size


def verified(source: bytes, digest: str) -> bytes:
    if graph_scp.content_hash(source) != digest:
        raise ValueError("The embedded source does not match its content hash.")
    return source


class SourceReader:
    """Reuse one verified source across bones. Each archive still validates its local header."""

    def __init__(self) -> None:
        self.last: tuple[tuple[Any, ...], bytes] | None = None

    def read(self, archive: ZipFile, data: bytes, name: str, digest: str) -> bytes:
        member = archive.getinfo(name)
        with archive.open(member) as stream:
            start, end = compressed_span(data, member)
            sizes = member.file_size, member.compress_size
            key = (digest, member.CRC, member.compress_type, sizes, data[start:end])
            previous = self.last
            if previous is not None and previous[0] == key:
                return previous[1]
            source = verified(stream.read(), digest)
        self.last = key, source
        return source

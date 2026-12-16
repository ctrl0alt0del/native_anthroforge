"""Atomic replacement while read-only project snapshots still hold the previous generation."""

import os
from pathlib import Path


def replace(source: Path, target: Path) -> None:
    try:
        os.replace(source, target)
    except PermissionError:
        if os.name != "nt":
            raise
        replace_shared(source, target)


def replace_shared(source: Path, target: Path) -> None:
    import _winapi
    import ctypes

    handle = _winapi.CreateFile(str(source), 0x10000, 7, 0, 3, 0, 0)  # DELETE, share all
    try:
        record = rename_record(target)
        api = ctypes.WinDLL("kernel32", use_last_error=True).SetFileInformationByHandle
        api.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32]
        if not api(handle, 22, ctypes.byref(record), ctypes.sizeof(record)):  # FileRenameInfoEx
            raise ctypes.WinError(ctypes.get_last_error())
    finally:
        _winapi.CloseHandle(handle)


def rename_record(target: Path):
    import ctypes

    name = str(target.resolve()).encode("utf-16-le")
    # FileName is a terminated WCHAR string. FileNameLength excludes that terminator.
    terminated = name + b"\0\0"

    class RenameInfo(ctypes.Structure):
        _fields_ = [("flags", ctypes.c_uint32), ("root", ctypes.c_void_p),
                    ("length", ctypes.c_uint32), ("name", ctypes.c_ubyte * len(terminated))]

    record = RenameInfo(3, None, len(name))  # REPLACE_IF_EXISTS | POSIX_SEMANTICS
    record.name[:] = terminated
    return record


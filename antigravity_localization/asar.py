"""Read and extract the Electron archive and its external entries."""

from __future__ import annotations

import hashlib
import json
import os
from functools import cached_property
from pathlib import Path, PureWindowsPath
import shutil
import struct
from dataclasses import dataclass


@dataclass(frozen=True)
class Entry:
    size: int
    offset: int | None
    executable: bool


def _file_stamp(stat):
    return stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns


def filesystem_path(path):
    """Use Win32 extended paths for deep application dependencies."""
    path = Path(path)
    if os.name != "nt":
        return path
    absolute = str(path.absolute())
    if absolute.startswith("\\\\?\\"):
        return Path(absolute)
    if absolute.startswith("\\\\"):
        return Path("\\\\?\\UNC\\" + absolute[2:])
    return Path("\\\\?\\" + absolute)


def file_stamp(path):
    try:
        return _file_stamp(path.stat())
    except FileNotFoundError:
        return None


class AsarArchive:
    def __init__(self, path):
        self.path = Path(path)
        archive_name = self.path.name
        if archive_name.endswith(".disabled"):
            archive_name = archive_name[:-len(".disabled")]
        self.unpacked = self.path.with_name(archive_name + ".unpacked")
        with self.path.open("rb") as stream:
            stat = os.fstat(stream.fileno())
            self._stamp = _file_stamp(stat)
            prefix = stream.read(16)
            if len(prefix) != 16:
                raise ValueError(f"ASAR 文件头不完整 ({self.path.name})")
            size_pickle, header_size, header_pickle, json_size = struct.unpack("<4I", prefix)
            self._base = 8 + header_size
            if (size_pickle != 4 or header_pickle != header_size - 4
                    or not 0 < json_size <= header_size - 8 or self._base > stat.st_size):
                raise ValueError(f"ASAR 文件头长度无效 ({self.path.name})")
            raw = stream.read(json_size)
        self.index_hash = hashlib.sha256(raw).hexdigest()
        self._data_size = stat.st_size - self._base
        self.entries: dict[str, Entry] = {}
        self._directories: list[str] = []
        header = json.loads(raw)
        if not isinstance(header, dict):
            raise ValueError("ASAR 文件索引无效")
        self._index(header.get("files"))

    def _index(self, files, prefix=""):
        if not isinstance(files, dict):
            raise ValueError("ASAR 文件索引无效")
        for name, record in files.items():
            if (not name or name in (".", "..") or any(c in name for c in '/\\:\x00')
                    or _invalid_windows_name(name)):
                raise ValueError(f"ASAR 非法条目名 {name!r}")
            path = prefix + name
            if not isinstance(record, dict):
                raise ValueError(f"ASAR 条目无效 {path}")
            if "files" in record:
                self._directories.append(path)
                self._index(record["files"], path + "/")
                continue
            if "link" in record:
                raise ValueError(f"ASAR 含有不支持的链接条目 {path}")

            size = record.get("size")
            if type(size) is not int or size < 0:
                raise ValueError(f"ASAR 文件大小无效 {path}")
            offset = None
            if not record.get("unpacked"):
                raw_offset = record.get("offset")
                if not (type(raw_offset) is int or isinstance(raw_offset, str) and raw_offset.isdecimal()):
                    raise ValueError(f"ASAR 文件偏移无效 {path}")
                offset = int(raw_offset)
                if offset < 0 or offset + size > self._data_size:
                    raise ValueError(f"ASAR 文件偏移越界 {path}")
            self.entries[path] = Entry(size, offset, bool(record.get("executable")))

    def verify_unchanged(self):
        if file_stamp(self.path) != self._stamp:
            raise ValueError(f"官方核心包在准备期间发生变化 ({self.path.name})，请在更新完成后重试")

    @cached_property
    def _unpacked_root(self):
        return filesystem_path(self.unpacked).resolve()

    def _unpacked_file(self, name, entry):
        path = (self._unpacked_root / name).resolve()
        path.relative_to(self._unpacked_root)
        if not path.is_file() or path.stat().st_size != entry.size:
            raise ValueError(f"ASAR 外置文件缺失或大小不匹配 {name}")
        return path

    def validate_unpacked(self):
        for name, entry in self.entries.items():
            if entry.offset is None:
                self._unpacked_file(name, entry)

    def read_files(self, names):
        result = {}
        with self.path.open("rb") as stream:
            for name in names:
                entry = self.entries.get(name)
                if entry is None:
                    continue
                if entry.offset is None:
                    data = self._unpacked_file(name, entry).read_bytes()
                else:
                    stream.seek(self._base + entry.offset)
                    data = stream.read(entry.size)
                if len(data) != entry.size:
                    raise ValueError(f"ASAR 文件读取不完整 {name}")
                result[name] = data
        self.verify_unchanged()
        return result

    def extract(self, destination, replacements):
        """Populate a fresh staging directory, writing patched entries directly."""
        destination = filesystem_path(destination)
        destination.mkdir()
        for name in self._directories:
            (destination / name).mkdir()
        with self.path.open("rb") as stream:
            for name, entry in self.entries.items():
                target = destination / name
                payload = replacements.get(name)
                if payload is not None:
                    target.write_bytes(payload)
                elif entry.offset is None:
                    shutil.copy2(self._unpacked_file(name, entry), target)
                else:
                    stream.seek(self._base + entry.offset)
                    with target.open("wb") as output:
                        remaining = entry.size
                        while remaining:
                            chunk = stream.read(min(remaining, 1024 * 1024))
                            if not chunk:
                                raise ValueError(f"ASAR 文件读取不完整 {name}")
                            output.write(chunk)
                            remaining -= len(chunk)
                if entry.executable and os.name != "nt":
                    target.chmod(target.stat().st_mode | 0o111)
        self.verify_unchanged()


def _invalid_windows_name(name):
    return os.name == "nt" and (name.endswith((".", " ")) or PureWindowsPath(name).is_reserved())

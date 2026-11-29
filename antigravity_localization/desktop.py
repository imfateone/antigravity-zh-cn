"""Prepare and publish a reversible patch for the Antigravity desktop bundle."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import tempfile
from dataclasses import dataclass

from _ag_common import (
    acquire_app_lock,
    cleanup_stale_updater_cache,
    ensure_desktop_shortcut,
    find_app_dir,
    get_resources_dir,
    is_antigravity_running,
    relaunch_antigravity,
    stop_antigravity_desktop_processes,
)
from antigravity_localization.asar import AsarArchive, file_stamp, filesystem_path
from antigravity_localization.native import PATCH_TARGETS, patched_sources

_SOURCE_RECORD = ".ag-zh-source"


def _exists(path):
    return path.exists() or path.is_symlink()


@dataclass(frozen=True)
class Desktop:
    app_dir: str
    resources: Path

    @classmethod
    def find(cls):
        app_dir = find_app_dir()
        if not app_dir:
            raise ValueError("未检测到 Antigravity 桌面端安装目录。")
        app_dir = str(Path(app_dir).resolve(strict=True))
        resources = Path(get_resources_dir(app_dir)).resolve(strict=True)
        if not resources.is_dir():
            raise ValueError(f"未找到 Antigravity 资源目录 {resources}")
        return cls(app_dir, resources)

    @property
    def app(self):
        return self.resources / "app"

    @property
    def asar(self):
        return self.resources / "app.asar"

    @property
    def backup(self):
        return self.resources / "app.asar.disabled"

    @property
    def legacy_update_config(self):
        return self.resources / "app-update.yml.disabled"

    def stop(self):
        print("[执行] 正在关闭目标 Antigravity 桌面端及其语言服务。")
        stop_antigravity_desktop_processes(self.app_dir, wait_timeout=8.0)

    def launch_if_needed(self, changed, relaunch):
        if relaunch and (changed or not is_antigravity_running(self.app_dir)):
            if not relaunch_antigravity(self.app_dir):
                print("[提示] 需要手动启动 Antigravity。")


class Transaction:
    """Stage replacements on the same volume and undo completed renames on error."""

    def __init__(self, resources):
        self.scratch = Path(tempfile.mkdtemp(prefix=".ag-zh-stage-", dir=resources))
        self._moves = []

    def __enter__(self):
        return self

    def move(self, source, destination):
        source.replace(destination)
        self._moves.append((destination, source))

    def retire(self, path):
        if _exists(path):
            self.move(path, self.scratch / f"original-{len(self._moves)}")

    def publish(self, source, target):
        self.retire(target)
        self.move(source, target)

    def __exit__(self, exc_type, exc, traceback):
        if exc_type is not None:
            errors = []
            for current, original in reversed(self._moves):
                try:
                    current.replace(original)
                except OSError as error:
                    errors.append(str(error))
            if errors:
                raise RuntimeError(f"回滚未完成，原始文件和暂存数据保留在 {self.scratch}。{errors[0]}") from exc
        try:
            shutil.rmtree(filesystem_path(self.scratch))
        except OSError as error:
            print(f"[提示] 暂存目录清理失败 {self.scratch}：{error}")


def _package(archive, raw):
    package = json.loads(raw) if raw is not None else None
    if not isinstance(package, dict) or not isinstance(package.get("version"), str) or not package["version"].strip():
        raise ValueError(f"{archive.path.name} 缺少有效的桌面端版本信息")
    name = package.get("name", "antigravity")
    if not isinstance(name, str) or name.lower() != "antigravity":
        raise RuntimeError(f"{archive.path.name} 不属于 Antigravity 桌面端")
    return package


def _restore_update_config(desktop, transaction):
    disabled = desktop.legacy_update_config
    if _exists(disabled):
        official = desktop.resources / "app-update.yml"
        if _exists(official):
            transaction.retire(disabled)
        else:
            transaction.move(disabled, official)
        print("[恢复] 已恢复官方自动更新配置。")


def _matches(path, contents):
    try:
        return path.read_bytes() == contents
    except FileNotFoundError:
        return False


def _refreshable(app, marker, manifest, targets):
    if app.resolve() != app or not app.is_dir():
        return False
    if not _matches(app / _SOURCE_RECORD, marker) or not _matches(app / "package.json", manifest):
        return False
    for name in targets:
        path = app / name
        if path.resolve() != path or not path.parent.is_dir():
            return False
    return True


def _apply(desktop):
    from_update = _exists(desktop.asar)
    archive = AsarArchive(desktop.asar if from_update else desktop.backup)
    official_sources = archive.read_files(("package.json", *PATCH_TARGETS))
    manifest = official_sources.pop("package.json", None)
    package = _package(archive, manifest)
    print(f"[版本] Antigravity {package['version']}")
    sources = patched_sources(official_sources)
    marker = (archive.index_hash + "\n").encode("ascii")

    rebuild = from_update or not _refreshable(desktop.app, marker, manifest, sources)
    changes = {
        name: payload for name, payload in sources.items()
        if not rebuild and not _matches(desktop.app / name, payload)
    }
    if not (rebuild or changes or _exists(desktop.legacy_update_config)):
        print("[完成] 汉化已是当前版本，无需写入或重启正在运行的客户端。")
        return False

    with Transaction(desktop.resources) as transaction:
        if rebuild:
            print("[执行] 正在暂存官方核心包与汉化文件。")
            staged_app = transaction.scratch / "app"
            archive.extract(staged_app, sources)
            (staged_app / _SOURCE_RECORD).write_bytes(marker)
        else:
            staged_files = {}
            for index, (name, payload) in enumerate(changes.items()):
                path = transaction.scratch / f"file-{index}"
                path.write_bytes(payload)
                staged_files[name] = path

        def check_source():
            archive.verify_unchanged()
            if not from_update and _exists(desktop.asar):
                raise ValueError("检测到新的官方核心包，请在官方更新完成后重试。")

        check_source()
        desktop.stop()
        check_source()
        if rebuild:
            transaction.publish(staged_app, desktop.app)
        else:
            for name, path in staged_files.items():
                transaction.publish(path, desktop.app / name)
        if from_update:
            transaction.publish(desktop.asar, desktop.backup)
        _restore_update_config(desktop, transaction)

    if not rebuild:
        print(f"[完成] 已更新 {len(changes)} 个汉化文件。")
    return True


def apply_patch(relaunch=True):
    try:
        desktop = Desktop.find()
        with acquire_app_lock(str(desktop.resources)):
            changed = _apply(desktop)
            if changed:
                ensure_desktop_shortcut(str(Path(desktop.app_dir) / "Antigravity.exe"))
                try:
                    removed = cleanup_stale_updater_cache(desktop.app_dir)
                    if removed:
                        print(f"[清理] 已移除 {len(removed)} 个过期更新缓存文件。")
                except (OSError, ValueError) as error:
                    print(f"[提示] 清理更新缓存跳过：{error}")
                print("[成功] Antigravity 汉化已就绪。")
            desktop.launch_if_needed(changed, relaunch)
    except (OSError, ValueError, RuntimeError) as error:
        print(f"[错误] 汉化失败：{error}")
        return False
    return True


def _restore(desktop):
    def open_package(path):
        archive = AsarArchive(path)
        return archive, _package(archive, archive.read_files(("package.json",)).get("package.json"))

    original_stamp = file_stamp(desktop.asar)
    try:
        archive, package = open_package(desktop.asar)
    except (FileNotFoundError, ValueError):
        archive, package = open_package(desktop.backup)

    promote_backup = archive.path == desktop.backup
    changed = promote_backup or any(_exists(path) for path in (
        desktop.app, desktop.backup, desktop.legacy_update_config,
    ))
    if changed:
        archive.validate_unpacked()
        with Transaction(desktop.resources) as transaction:
            desktop.stop()
            archive.verify_unchanged()
            if promote_backup and file_stamp(desktop.asar) != original_stamp:
                raise ValueError("检测到新的官方核心包，请在官方更新完成后重试。")
            transaction.retire(desktop.app)
            if promote_backup:
                transaction.publish(desktop.backup, desktop.asar)
            else:
                transaction.retire(desktop.backup)
            _restore_update_config(desktop, transaction)
    print(f"[成功] 官方英文版本 Antigravity {package['version']} 已就绪。")
    return changed


def restore(relaunch=True):
    try:
        desktop = Desktop.find()
        with acquire_app_lock(str(desktop.resources)):
            desktop.launch_if_needed(_restore(desktop), relaunch)
    except (OSError, ValueError, RuntimeError) as error:
        print(f"[错误] 还原失败：{error}")
        return False
    return True

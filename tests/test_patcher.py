# coding: utf-8
import importlib.util
import json
import os
import shutil
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_DIR = Path(__file__).resolve().parent.parent
FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"
if str(REPO_DIR) not in sys.path:
    sys.path.insert(0, str(REPO_DIR))

import _ag_common
import Restore
from antigravity_localization import build_preload, desktop, renderer_source
from antigravity_localization.asar import AsarArchive, filesystem_path
from antigravity_localization.native import MENU_EDITS, SWARM_EDIT, patched_sources


def _load_patcher():
    spec = importlib.util.spec_from_file_location("antigravity_patcher", REPO_DIR / "Antigravity-Patcher.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


Patcher = _load_patcher()
DOM_TRANSLATOR_INJECTION = build_preload()


def _build_synthetic_asar(out_path: Path, files_content: dict[str, bytes], *, unpacked=()) -> None:
    """Build an Electron archive with optional external entries."""
    tree: dict = {}
    blobs: list[bytes] = []
    offset = 0
    for rel, content in files_content.items():
        parts = rel.split("/")
        cur = tree
        for folder in parts[:-1]:
            cur = cur.setdefault(folder, {"files": {}})["files"]
        if rel in unpacked:
            cur[parts[-1]] = {"size": len(content), "unpacked": True}
            archive_name = out_path.stem if out_path.suffix == ".disabled" else out_path.name
            target = out_path.with_name(archive_name + ".unpacked") / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
        else:
            cur[parts[-1]] = {"size": len(content), "offset": str(offset)}
            blobs.append(content)
            offset += len(content)

    header_bytes = json.dumps({"files": tree}, separators=(",", ":")).encode("utf-8")
    pad = (-len(header_bytes)) % 4
    header_padded = header_bytes + (b"\x00" * pad)
    header_section = struct.pack("<I", len(header_bytes)) + header_padded
    preamble = struct.pack("<III", 4, len(header_section) + 4, len(header_section))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(preamble + header_section + b"".join(blobs))


def _build_malicious_asar(out_path: Path, bad_name: str) -> None:
    content = b"pwned"
    header = {"files": {bad_name: {"size": len(content), "offset": "0"}}}
    header_bytes = json.dumps(header, separators=(",", ":")).encode("utf-8")
    pad = (-len(header_bytes)) % 4
    header_padded = header_bytes + (b"\x00" * pad)
    header_section = struct.pack("<I", len(header_bytes)) + header_padded
    preamble = struct.pack("<III", 4, len(header_section) + 4, len(header_section))
    out_path.write_bytes(preamble + header_section + content)


class TestAntigravityZhPatcher(unittest.TestCase):
    def test_extract_asar_normal_and_blocks_path_traversal(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            asar_ok = root / "ok.asar"
            external_name = "node_modules/example/" + "x" * 120 + ".js"
            _build_synthetic_asar(
                asar_ok,
                {
                    "package.json": b'{"name":"antigravity","version":"2.34.0"}',
                    "dist/preload.js": b"// preload base\n",
                    external_name: b"// external module",
                },
                unpacked=(external_name,),
            )
            # The external entry fits under the install root but exceeds Win32 MAX_PATH in staging.
            dest = root / ("stage-" + "x" * 105) / "app"
            dest.parent.mkdir()
            extended = filesystem_path(dest)
            try:
                AsarArchive(asar_ok).extract(dest, {})
                self.assertEqual(json.loads((dest / "package.json").read_text(encoding="utf-8"))["version"], "2.34.0")
                self.assertTrue((dest / "dist" / "preload.js").is_file())
                self.assertEqual((extended / external_name).read_bytes(), b"// external module")
            finally:
                if extended.is_dir():
                    shutil.rmtree(extended)

            for evil_name in ("../escape.txt", r"..\escape.txt", "/abs.txt", "a/b.txt", "..", "file:alternate"):
                evil_asar = root / "evil.asar"
                _build_malicious_asar(evil_asar, evil_name)
                with self.assertRaises(ValueError):
                    AsarArchive(evil_asar).extract(root / "dest_evil", {})
                self.assertFalse((root / "escape.txt").exists())

    def test_apply_patch_normal_and_rollback_on_failure(self):
        with tempfile.TemporaryDirectory() as td:
            app_dir = Path(td) / "Antigravity"
            res_dir = app_dir / "resources"
            res_dir.mkdir(parents=True)
            asar_path = res_dir / "app.asar"
            _build_synthetic_asar(
                asar_path,
                {
                    "package.json": b'{"name":"antigravity","version":"2.34.0"}',
                    "dist/preload.js": b"console.log('preload');\n",
                    "dist/menu.js": "\n".join(edit.anchor for edit in MENU_EDITS if edit.path == "dist/menu.js").encode(),
                    "dist/languageServer.js": b"async function startLanguageServer() {}\n",
                    "dist/updater.js": MENU_EDITS[-1].anchor.encode(),
                    "dist/tray.js": b"const a = 'Show Antigravity'; const b = 'Quit';\n",
                    "dist/main.js": b"const q = { title: 'Confirm Quit' };\n",
                    "node_modules/example/index.js": b"exports.ready = true;\n",
                },
                unpacked=("node_modules/example/index.js",),
            )
            (res_dir / "app-update.yml.disabled").write_text("provider: generic\n", encoding="utf-8")

            with mock.patch.dict(os.environ, {"ANTIGRAVITY_APP_DIR": str(app_dir)}), \
                 mock.patch.object(desktop, "stop_antigravity_desktop_processes"), \
                 mock.patch.object(desktop, "ensure_desktop_shortcut"), \
                 mock.patch.object(desktop, "cleanup_stale_updater_cache", return_value=[]):
                ok = Patcher.apply_patch(relaunch=False)

            self.assertTrue(ok)
            self.assertFalse(asar_path.exists())
            self.assertTrue((res_dir / "app.asar.disabled").is_file())
            self.assertTrue((res_dir / "app-update.yml").is_file())
            self.assertFalse((res_dir / "app-update.yml.disabled").exists())
            external = res_dir / "app" / "node_modules" / "example" / "index.js"
            self.assertEqual(external.read_bytes(), b"exports.ready = true;\n")
            self.assertIn(
                "Antigravity Chinese Localization Engine",
                (res_dir / "app" / "dist" / "preload.js").read_text(encoding="utf-8"),
            )
            self.assertIn(
                "item.__agOrigLabel === submenuLabel",
                (res_dir / "app" / "dist" / "menu.js").read_text(encoding="utf-8"),
            )
            ls_js = res_dir / "app" / "dist" / "languageServer.js"
            self.assertEqual(
                ls_js.read_text(encoding="utf-8").count(
                    "// Antigravity Chinese Localization Engine - System Proxy Bridge"
                ),
                1,
            )
            self.assertEqual(_ag_common.read_installed_ag_version(str(app_dir)), "2.34.0")

            # Existing installs must replace the previous renderer & proxy bridge, even without an official update.
            preload = res_dir / "app" / "dist" / "preload.js"
            preload.write_text(
                "console.log('preload');\n// Antigravity Chinese Localization Engine\nlegacyRenderer();\n",
                encoding="utf-8",
            )
            ls_js.write_text(
                "exports.startLanguageServer = async function startLanguageServer() {};\n"
                "// Antigravity Chinese Localization Engine - System Proxy Bridge\nlegacyBridge();\n",
                encoding="utf-8",
            )
            stale_files = {path: path.read_bytes() for path in (preload, ls_js)}
            original_replace = Path.replace

            def fail_second_file(source, target):
                if source.name.startswith("file-") and target == ls_js:
                    raise PermissionError("selective update failed")
                return original_replace(source, target)

            with mock.patch.dict(os.environ, {"ANTIGRAVITY_APP_DIR": str(app_dir)}), \
                 mock.patch.object(desktop, "stop_antigravity_desktop_processes"), \
                 mock.patch.object(Path, "replace", fail_second_file):
                self.assertFalse(Patcher.apply_patch(relaunch=False))
            self.assertEqual({path: path.read_bytes() for path in stale_files}, stale_files)

            with mock.patch.dict(os.environ, {"ANTIGRAVITY_APP_DIR": str(app_dir)}), \
                 mock.patch.object(desktop, "stop_antigravity_desktop_processes") as stop, \
                 mock.patch.object(desktop, "ensure_desktop_shortcut"), \
                 mock.patch.object(desktop, "cleanup_stale_updater_cache", return_value=[]):
                with mock.patch.object(AsarArchive, "extract", side_effect=AssertionError("unexpected extraction")):
                    self.assertTrue(Patcher.apply_patch(relaunch=False))
                stop.assert_called_once()
                stop.reset_mock()
                self.assertTrue(Patcher.apply_patch(relaunch=False))
                stop.assert_not_called()
            localized_preload = preload.read_text(encoding="utf-8")
            self.assertEqual(localized_preload.count("// Antigravity Chinese Localization Engine"), 1)
            self.assertNotIn("legacyRenderer", localized_preload)
            self.assertIn(DOM_TRANSLATOR_INJECTION, localized_preload)
            bridged_ls = ls_js.read_text(encoding="utf-8")
            self.assertEqual(
                bridged_ls.count("// Antigravity Chinese Localization Engine - System Proxy Bridge"),
                1,
            )
            self.assertNotIn("legacyBridge", bridged_ls)
            self.assertIn(renderer_source("system_proxy.js"), bridged_ls)

            # Simulate an official update delivering a corrupt app.asar while unpacked app exists:
            # rollback must keep existing unpacked app & new app.asar intact and leave no staging dir.
            asar_path.write_bytes(b"corrupt-new-asar-not-valid")
            marker_file = res_dir / "app" / "keep_me.txt"
            marker_file.write_text("existing-app-preserved", encoding="utf-8")

            with mock.patch.dict(os.environ, {"ANTIGRAVITY_APP_DIR": str(app_dir)}), \
                 mock.patch.object(desktop, "stop_antigravity_desktop_processes") as stop:
                ok_fail = Patcher.apply_patch(relaunch=False)
                stop.assert_not_called()

            self.assertFalse(ok_fail)
            self.assertEqual(marker_file.read_text(encoding="utf-8"), "existing-app-preserved")
            self.assertTrue(asar_path.exists())
            self.assertEqual(list(res_dir.glob(".ag-zh-stage-*")), [])

    def test_preflight_rejects_missing_renderer_or_external_file_without_stopping(self):
        with tempfile.TemporaryDirectory() as td:
            app_dir = Path(td)
            resources = app_dir / "resources"
            archive = resources / "app.asar"
            with mock.patch.dict(os.environ, {"ANTIGRAVITY_APP_DIR": str(app_dir)}), \
                 mock.patch.object(desktop, "stop_antigravity_desktop_processes") as stop:
                _build_synthetic_asar(archive, {"package.json": b'{"version":"2.36.0"}'})
                self.assertFalse(Patcher.apply_patch(relaunch=False))
                _build_synthetic_asar(archive, {
                    "package.json": b'{"version":"2.36.0"}',
                    "dist/preload.js": b"// preload",
                    "node_modules/example/index.js": b"// external",
                }, unpacked=("node_modules/example/index.js",))
                (resources / "app.asar.unpacked" / "node_modules" / "example" / "index.js").unlink()
                self.assertFalse(Patcher.apply_patch(relaunch=False))
                stop.assert_not_called()
            self.assertTrue(archive.is_file())
            self.assertFalse((resources / "app").exists())
            self.assertFalse((resources / "app.asar.disabled").exists())
            self.assertEqual(list(resources.glob(".ag-zh-stage-*")), [])

    def test_patch_rolls_back_directory_and_previous_backup_when_publishing_fails(self):
        with tempfile.TemporaryDirectory() as td:
            app_dir = Path(td)
            resources = app_dir / "resources"
            archive = resources / "app.asar"
            backup = resources / "app.asar.disabled"
            _build_synthetic_asar(archive, {
                "package.json": b'{"version":"2.36.0"}', "dist/preload.js": b"// official",
            })
            original = archive.read_bytes()
            backup.write_bytes(b"previous official archive")
            current = resources / "app" / "sentinel"
            current.parent.mkdir()
            current.write_bytes(b"previous patched tree")

            replace = Path.replace

            def fail_archive_move(source, target):
                if source == archive and target == backup:
                    raise PermissionError("injected switch failure")
                return replace(source, target)

            with mock.patch.dict(os.environ, {"ANTIGRAVITY_APP_DIR": str(app_dir)}), \
                 mock.patch.object(desktop, "stop_antigravity_desktop_processes"), \
                 mock.patch.object(Path, "replace", fail_archive_move):
                self.assertFalse(Patcher.apply_patch(relaunch=False))

            self.assertEqual(archive.read_bytes(), original)
            self.assertEqual(backup.read_bytes(), b"previous official archive")
            self.assertEqual(current.read_bytes(), b"previous patched tree")
            self.assertEqual(list(resources.glob(".ag-zh-stage-*")), [])

    def test_restore_preserves_newer_official_asar_and_handles_missing(self):
        with tempfile.TemporaryDirectory() as td:
            app_dir = Path(td) / "Antigravity"
            res_dir = app_dir / "resources"
            res_dir.mkdir(parents=True)

            # Case A: Both valid official app.asar (2.34.0) and stale app.asar.disabled (2.33.0) exist
            asar_path = res_dir / "app.asar"
            disabled_path = res_dir / "app.asar.disabled"
            unpacked_dir = res_dir / "app"
            _build_synthetic_asar(asar_path, {"package.json": b'{"version":"2.34.0"}'})
            _build_synthetic_asar(disabled_path, {"package.json": b'{"version":"2.33.0"}'})
            unpacked_dir.mkdir()
            (unpacked_dir / "old.txt").write_text("old", encoding="utf-8")
            (unpacked_dir / "package.json").write_text('{"version":"2.33.0"}', encoding="utf-8")
            self.assertEqual(_ag_common.read_installed_ag_version(str(app_dir)), "2.34.0")

            with mock.patch.dict(os.environ, {"ANTIGRAVITY_APP_DIR": str(app_dir)}), \
                 mock.patch.object(desktop, "stop_antigravity_desktop_processes"):
                self.assertTrue(Restore.restore(relaunch=False))

            self.assertTrue(asar_path.is_file())
            self.assertEqual(_ag_common.read_installed_ag_version(str(app_dir)), "2.34.0")
            self.assertFalse(disabled_path.exists())
            self.assertFalse(unpacked_dir.exists())

            # Case B: Normal patched state (only app.asar.disabled + unpacked app)
            asar_path.rename(disabled_path)
            unpacked_dir.mkdir()
            (unpacked_dir / "patched.txt").write_text("zh", encoding="utf-8")
            with mock.patch.dict(os.environ, {"ANTIGRAVITY_APP_DIR": str(app_dir)}), \
                 mock.patch.object(desktop, "stop_antigravity_desktop_processes"):
                self.assertTrue(Restore.restore(relaunch=False))
            self.assertTrue(asar_path.is_file())
            self.assertFalse(disabled_path.exists())
            self.assertFalse(unpacked_dir.exists())

            # Case C: Neither app.asar nor app.asar.disabled exists -> refuse to delete unpacked app
            asar_path.unlink()
            unpacked_dir.mkdir()
            (unpacked_dir / "only_copy.txt").write_text("keep", encoding="utf-8")
            with mock.patch.dict(os.environ, {"ANTIGRAVITY_APP_DIR": str(app_dir)}), \
                 mock.patch.object(desktop, "stop_antigravity_desktop_processes") as stop:
                self.assertFalse(Restore.restore(relaunch=False))
                stop.assert_not_called()
            self.assertTrue((unpacked_dir / "only_copy.txt").is_file())

    def test_restore_keeps_official_update_that_arrives_during_shutdown(self):
        with tempfile.TemporaryDirectory() as td:
            resources = Path(td) / "resources"
            archive = resources / "app.asar"
            backup = resources / "app.asar.disabled"
            _build_synthetic_asar(backup, {"package.json": b'{"version":"2.34.0"}'})

            def updater_finishes(*args, **kwargs):
                _build_synthetic_asar(archive, {"package.json": b'{"version":"2.36.0"}'})

            with mock.patch.dict(os.environ, {"ANTIGRAVITY_APP_DIR": td}), \
                 mock.patch.object(desktop, "stop_antigravity_desktop_processes", side_effect=updater_finishes):
                self.assertFalse(Restore.restore(relaunch=False))
            self.assertTrue(backup.exists())
            self.assertEqual(_ag_common.read_installed_ag_version(td), "2.36.0")

    def test_cleanup_stale_updater_cache_version_guard(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            app_dir = root / "Antigravity"
            pkg_dir = app_dir / "resources" / "app"
            pkg_dir.mkdir(parents=True)
            (pkg_dir / "package.json").write_text('{"version":"2.34.0"}', encoding="utf-8")

            updater_dir = root / "updater"
            pending_dir = updater_dir / "pending"
            pending_dir.mkdir(parents=True)

            inst = updater_dir / "installer.exe"
            pend_old = pending_dir / "Antigravity-2.34.0.exe"
            pend_new = pending_dir / "Antigravity-2.35.0.exe"
            info_json = pending_dir / "update-info.json"

            inst.write_bytes(b"exe")
            pend_old.write_bytes(b"exe")
            pend_new.write_bytes(b"exe")
            info_json.write_text('{"fileName":"Antigravity-2.35.0.exe"}', encoding="utf-8")

            versions = {
                str(inst): "2.34.0",
                str(pend_old): "2.34.0",
                str(pend_new): "2.35.0",
            }
            removed = _ag_common.cleanup_stale_updater_cache(
                str(app_dir),
                updater_dir=str(updater_dir),
                version_reader=lambda p: versions.get(p, ""),
            )
            self.assertIn(str(inst), removed)
            self.assertIn(str(pend_old), removed)
            self.assertFalse(inst.exists())
            self.assertFalse(pend_old.exists())
            # Newer pending installer (2.35.0 > 2.34.0) and its update-info.json must be preserved!
            self.assertTrue(pend_new.exists())
            self.assertTrue(info_json.exists())

            # Once installed becomes 2.35.0, the 2.35.0 installer & update-info.json are cleaned too
            (pkg_dir / "package.json").write_text('{"version":"2.35.0"}', encoding="utf-8")
            removed2 = _ag_common.cleanup_stale_updater_cache(
                str(app_dir),
                updater_dir=str(updater_dir),
                version_reader=lambda p: versions.get(p, ""),
            )
            self.assertIn(str(pend_new), removed2)
            self.assertIn(str(info_json), removed2)
            self.assertFalse(pend_new.exists())
            self.assertFalse(info_json.exists())

    def test_cross_process_lock_blocks_concurrent_patch_and_recovers_stale_lock(self):
        with tempfile.TemporaryDirectory() as td:
            app_dir = Path(td) / "Antigravity"
            res_dir = app_dir / "resources"
            res_dir.mkdir(parents=True)
            asar_path = res_dir / "app.asar"
            _build_synthetic_asar(
                asar_path,
                {
                    "package.json": b'{"version":"2.34.0"}',
                    "dist/preload.js": b"// preload\n",
                    "dist/menu.js": b"// menu\n",
                },
            )

            # While lock is held, both apply_patch & restore return False without modifying files
            with _ag_common.acquire_app_lock(str(res_dir)):
                with mock.patch.dict(os.environ, {"ANTIGRAVITY_APP_DIR": str(app_dir)}):
                    self.assertFalse(Patcher.apply_patch(relaunch=False))
                    self.assertFalse(Restore.restore(relaunch=False))
                self.assertTrue(asar_path.is_file())
                self.assertFalse((res_dir / "app.asar.disabled").exists())

            # Dead-PID stale lock is automatically cleaned and lock acquisition succeeds
            lock_path = res_dir / ".ag-zh-patch.lock"
            lock_path.write_text('{"pid": 99999999, "ts": 1}', encoding="utf-8")
            with _ag_common.acquire_app_lock(str(res_dir)):
                self.assertTrue(lock_path.is_file())
            self.assertFalse(lock_path.exists())

    def test_dictionary_has_no_duplicate_keys_and_safe_dom_invariants(self):
        """静态守卫：词典无重名覆盖，且注入脚本不含 innerHTML / .value 写入、dead shadowRoot 或全树 characterData。"""
        import re

        js = DOM_TRANSLATOR_INJECTION
        m = re.search(r"const dictionary = \{(.*?)\n\};", js, re.S)
        self.assertIsNotNone(m, "dictionary block missing")
        seen: dict[str, str] = {}
        dups: list[str] = []
        for km in re.finditer(r'"((?:\\.|[^"\\])*)"\s*:\s*"((?:\\.|[^"\\])*)"', m.group(1)):
            k = km.group(1)
            if k in seen:
                dups.append(k)
            seen[k] = km.group(2)
        self.assertEqual(dups, [], f"Duplicate dictionary keys found: {dups}")
        ws_keys = [k for k in seen if k != k.strip()]
        self.assertEqual(ws_keys, [], f"Dictionary keys with leading/trailing whitespace: {ws_keys}")
        self.assertGreater(len(seen), 1500)

        # Hard architectural invariants from Codex P0/P1/P2 review
        self.assertNotIn("innerHTML", js)
        self.assertNotIn("checkEmptyContainer", js)
        self.assertNotIn("node.value =", js)
        self.assertNotIn("node.shadowRoot", js)
        self.assertIn("new Map(Object.entries(dictionary))", js)
        self.assertIn("'data-title'", js)
        # bodyObserver must NOT observe characterData on document.body
        body_obs_match = re.search(r"bodyObserver\.observe\(document\.body,\s*\{(.*?)\}\)", js, re.S)
        self.assertIsNotNone(body_obs_match)
        self.assertNotIn("characterData", body_obs_match.group(1))

    def test_formatter_module_in_node(self):
        import shutil
        import subprocess

        node = shutil.which("node")
        if not node:
            self.skipTest("node not installed")
        subprocess.run(
            [node, str(FIXTURES_DIR / "formatters.cjs"),
             str(REPO_DIR / "antigravity_localization" / "renderer")],
            check=True,
        )

    def test_system_proxy_bridge_in_node(self):
        import shutil
        import subprocess

        node = shutil.which("node")
        if not node:
            self.skipTest("node not installed")
        subprocess.run(
            [node, str(FIXTURES_DIR / "system_proxy.cjs"),
             str(REPO_DIR / "antigravity_localization" / "renderer")],
            check=True,
        )

    @staticmethod
    def _find_chromium_exe() -> str | None:
        import shutil

        candidates = [
            shutil.which("chrome"),
            shutil.which("chromium"),
            shutil.which("msedge"),
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        ]
        for c in candidates:
            if c and os.path.isfile(c):
                return c
        return None

    def _run_in_headless_chromium(self, html_content: str) -> dict:
        import shutil
        import subprocess

        node_exe = shutil.which("node")
        chrome_exe = self._find_chromium_exe()
        if not node_exe or not chrome_exe:
            self.skipTest("node or headless Chromium not installed")

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            ud = root / "profile"
            js_file = root / "loc.js"
            html_file = root / "page.html"
            runner_file = FIXTURES_DIR / "chromium_runner.cjs"
            js_file.write_text(DOM_TRANSLATOR_INJECTION, encoding="utf-8")
            html_contents = html_content.replace("__LOC_JS_URL__", js_file.as_uri())
            fixture_script = FIXTURES_DIR / "antigravity_dom_fixture.js"
            html_contents = html_contents.replace("__FIXTURE_JS_URL__", fixture_script.as_uri())
            html_file.write_text(html_contents, encoding="utf-8")
            proc = subprocess.run(
                [node_exe, str(runner_file), chrome_exe, html_file.as_uri(), str(ud)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=35,
            )
            if proc.returncode != 0:
                self.fail(f"Chromium runner failed (rc={proc.returncode}): {proc.stderr}")
            data = json.loads(proc.stdout.strip())
            if "__error" in data:
                self.fail(f"Browser test threw error: {data['__error']}")
            return data

    def test_chromium_p0_p1_p2_full_regression(self):
        """真实无头 Chromium 浏览器全量回归：覆盖 Codex 全部 P0/P1/P2 复现与正向 UI 槽位。"""
        html = (FIXTURES_DIR / "localization.html").read_text(encoding="utf-8")

        res = self._run_in_headless_chromium(html)

        # App shell & Settings positive localization
        self.assertEqual(res["sb2d"], "2天前")
        self.assertEqual(res["sb5h"], "5小时前")
        self.assertEqual(res["sbAgo"], "3天前")
        self.assertEqual(res["sb2D"], "2D")
        self.assertEqual(res["sb3D"], "3D")
        self.assertEqual(res["sbEmpty"], "暂无项目")
        self.assertEqual(res["sidebarAction"], "新建对话")
        self.assertEqual(res["sidebarUserTitle"], "Open")
        self.assertEqual(res["sidebarUserTooltip"], "Open")
        self.assertEqual(res["sidebarCustomName"], "Editing app.py")
        self.assertEqual(res["titlebarAction"], "打开")
        self.assertEqual(res["titlebarUserTitle"], "Settings")
        self.assertEqual(res["titlebarUserTooltip"], "Settings")
        self.assertTrue(res["origEmptySvgConnected"])
        self.assertEqual(res["setH2"], "设置")
        self.assertEqual(res["setP"], "管理您的系统与声音通知偏好")
        self.assertEqual(res["setTh"], "操作")
        self.assertEqual(res["setTdOpen"], "打开设置")
        self.assertEqual(res["setTd2d"], "2d")
        self.assertEqual(res["tmbApp"], "Antigravity")
        self.assertEqual(res["tmbOptVer"], "版本 v2.34.0")
        self.assertEqual(res["tmbOptUpd"], "检查更新")
        self.assertEqual(res["tmbWs"], "工作区")
        self.assertEqual(res["tmbOptNew"], "新建对话")
        self.assertEqual(res["tmbOptProj"], "创建项目")
        self.assertEqual(res["tmbOptPal"], "命令面板")
        self.assertEqual(res["tmbView"], "视图")
        self.assertEqual(res["tmbWin"], "窗口")
        self.assertEqual(res["chatSearchPlaceholder"], "搜索消息…")
        self.assertEqual(res["chatSearchLabel"], "搜索本对话中的消息")
        self.assertEqual(res["chatSearchValue"], "Search messages…")
        self.assertEqual(res["chatSearchNext"], "下一条匹配")
        self.assertEqual(res["chatSearchTip"], "下一条匹配（Enter）")
        self.assertEqual(res["chatSearchResult"], "Next match")
        self.assertEqual(res["chatSearchResultText"], "Next match")
        self.assertEqual(res["chatSearchInline"], "Close search")
        self.assertEqual(res["homeGreetingTitle"], "欢迎回来，Orabone。我们从哪里继续？")
        self.assertEqual(res["fakeChatGreeting"], "Welcome back, Orabone. Where should we pick up?")
        self.assertEqual(res["selectSysDefault"], "系统默认")
        self.assertEqual(res["effortExtraHigh"], "超高")
        self.assertEqual(res["vpTitle"], "选择 Antigravity 语音")
        self.assertEqual(res["setKnowledge"], "知识工作")
        self.assertEqual(res["setPlanUltra"], "当前计划：Google AI Ultra")
        self.assertEqual(res["setTosPrefix"], "使用本应用即表示您同意其 ")
        self.assertEqual(res["setChangeBtn"], "更改…")
        self.assertEqual(res["setShortcutSearch"], "搜索快捷键...")
        self.assertEqual(res["setShowAll"], "显示全部")
        self.assertEqual(res["setVoiceMode"], "语音模式")
        self.assertEqual(res["setNotSet"], "未设置")
        self.assertEqual(res["setOrchestrator"], "编排器设置")
        self.assertEqual(res["setBrowsingHist"], "浏览历史")
        self.assertEqual(res["setGoBack"], "后退")
        self.assertEqual(res["setTermSelAll"], "终端：全选")
        self.assertEqual(res["setThisComputer"], "本机（本地对话）")
        self.assertEqual(res["setQueuedMsg"], "排队消息")
        self.assertEqual(res["setRemoteData"], "远程智能体数据")

        # P0 destructive rules & P1 prototype pollution
        self.assertEqual(res["diagSee"], "See our server response: custom trace.")
        self.assertEqual(res["diagPatch"], "Patch note: No projects found in the log.")
        self.assertEqual(res["diagReq"], "It requires Node 20 to be installed.")
        self.assertEqual(res["diagThought"], "Thought for a while testing")
        self.assertEqual(res["diagWorked"], "Worked for fun")
        self.assertEqual(res["diagPrefixTrunc"], "Confirming this undo action will make the following changes: custom trace must stay.")
        self.assertEqual(res["diagSettingsTrunc"], "Manage your notification preferences: custom note must stay.")
        self.assertEqual(res["diagEllipsisTrunc"], "Manage your notification preferences only in this workspace…")
        self.assertEqual(res["diagGeminiLong"], "Gemini 4 Argon is now available in preview with custom quota details.")
        self.assertEqual(res["proto1"], "__proto__")
        self.assertEqual(res["proto2"], "hasOwnProperty")
        self.assertEqual(res["proto3"], "constructor")
        self.assertEqual(res["afterProto"], "设置")

        # P0 editable, checkEmptyContainer deletion & NotFoundError
        self.assertEqual(res["cePlain"], "Settings")
        self.assertEqual(res["ceProseText"], "Open")
        self.assertEqual(res["ceProseAria"], "Search")
        self.assertEqual(res["proseEmpty"], "No projects found")
        self.assertTrue(res["draftConnected"])
        self.assertEqual(res["draftVal"], "my draft")
        self.assertEqual(res["draftPh"], "搜索")
        self.assertTrue(res["removeChildOk"])

        # P0 role="button" preview protection (marked + unmarked)
        self.assertEqual(res["previewTd"], "Settings")
        self.assertEqual(res["previewBq"], "Open")
        self.assertEqual(res["previewP"], "Save")
        self.assertEqual(res["previewSpan"], "Review")
        self.assertEqual(res["unmarkedPreviewH1"], "Open")
        self.assertEqual(res["unmarkedPreviewP"], "Settings")

        # P0/P2 independent data-tooltip vs data-title & fault isolation
        self.assertEqual(res["tipTooltip"], "设置")
        self.assertEqual(res["tipInitialDataTitle"], "Custom Keep")
        self.assertEqual(res["tipUpdatedDataTitle"], "打开")
        self.assertEqual(res["tipText"], "保存")
        self.assertEqual(res["faultGoodBtn"], "运行耗时 42秒")

        # P0 form submission values preserved (ALL native <option> untouched, even after removing value!)
        self.assertEqual(res["formIntent"], "delete")
        self.assertEqual(res["formBtnText"], "删除")
        self.assertEqual(res["formInputVal"], "Save")
        self.assertEqual(res["optImplicitText"], "Open")
        self.assertEqual(res["formSelectMode"], "Close")
        self.assertEqual(res["optNestedMode"], "Open")
        self.assertEqual(res["optNestedSpanText"], "Open")
        self.assertEqual(res["optExplicitText"], "Close")
        self.assertEqual(res["optExplicitVal"], "Close")

        # P1 positive UI slots inside chat & dynamic Composer button & unreset prose restoration
        self.assertEqual(res["btnWorked"], "运行耗时 22秒")
        self.assertEqual(res["migratedText"], "Worked for 99s")
        self.assertEqual(res["unresetInitial"], "运行耗时 7秒")
        self.assertEqual(res["unresetProseText"], "Worked for 7s")
        self.assertEqual(res["btnThought"], "思考耗时 1分 5秒 >")
        self.assertEqual(res["btnThoughtLate"], "思考耗时 8秒")
        self.assertEqual(res["btnExplored"], "已浏览 2 个文件")
        self.assertEqual(res["btnEditing"], "正在编辑 foo$&bar.py +3 -1")
        self.assertEqual(res["sumSingle"], "2 个文件已修改 +99 -23 >")
        self.assertEqual(res["sumReview1"], "审阅")
        self.assertEqual(res["sumSplitLbl"], "2 个文件已修改")
        self.assertEqual(res["sumSplitAdd"], "+99")
        self.assertEqual(res["sumSplitDel"], "-23")
        self.assertEqual(res["sumReview2"], "审阅")
        self.assertEqual(res["dlgTitle"], "允许写入此路径吗？")
        self.assertEqual(res["dlgCode"], "/tmp/Settings")
        self.assertEqual(res["dlgDiag"], "See our server response: custom trace.")
        self.assertEqual(res["dlgAllow"], "是，仅本次允许")
        self.assertEqual(res["confirmTitle"], "确认撤销")
        self.assertEqual(res["confirmInfo"], "确认此撤销操作将做出以下更改：")
        self.assertEqual(res["confirmPath"], "Review")
        self.assertEqual(res["confirmButton"], "确认")
        self.assertEqual(res["fbCopy"], "复制")
        self.assertEqual(res["fbGood"], "好的回答")
        self.assertEqual(res["fbBad"], "差的回答")
        self.assertEqual(res["agyTurnPill"], "用量 1.9M tok")
        self.assertEqual(res["tsInitial"], "刚刚")
        self.assertEqual(res["tsUpdated"], "2分钟前")
        self.assertEqual(res["compPh"], "搜索")
        self.assertEqual(res["compOverlay"], "输入任何问题，使用 @ 提及")
        self.assertEqual(res["compLexical"], "Settings")
        self.assertEqual(res["compVal"], "draft")
        self.assertEqual(res["compSend"], "发送")
        self.assertEqual(res["compSendUpdated"], "停止")

        # P0 bare unclassed AI reply & Round-2 prose slot bypasses all zero-write
        self.assertEqual(res["userMsg"], "Settings")
        self.assertEqual(res["bareSettings"], "Settings")
        self.assertEqual(res["bare2m"], "2m")
        self.assertEqual(res["bareFalse"], "false")
        self.assertEqual(res["bareJustNow"], "Just now")
        self.assertEqual(res["bare3dAgo"], "3d ago")
        self.assertEqual(res["bareWorking"], "Working...")
        self.assertEqual(res["bareReview"], "Review")
        self.assertEqual(res["bareEmpty"], "No projects found")
        self.assertEqual(res["bareSummaryProse"], "2 files changed +99 -23 >")
        self.assertEqual(res["bareDirectHost"], "Settings")
        self.assertEqual(res["prosePBtnText"], "Review")
        self.assertEqual(res["prosePBtnAria"], "Settings")
        self.assertEqual(res["proseHdrSettings"], "Settings")
        self.assertEqual(res["proseHdrReview"], "Review")
        self.assertEqual(res["proseDlgSettings"], "Settings")
        self.assertEqual(res["proseDlgReview"], "Review")
        self.assertEqual(res["proseDlgTrunc"], "Confirming this undo action will make the following changes: custom trace must stay.")
        self.assertEqual(res["proseFakeFbBtnText"], "Good response")
        self.assertEqual(res["proseFakeFbBtnAria"], "Good response")
        self.assertEqual(res["proseFakeFbTs"], "2m")
        self.assertEqual(res["proseFakeSumLbl"], "2 files changed")
        self.assertEqual(res["proseFakeSumBtn"], "Review")
        self.assertEqual(res["bareRoleBtnReview"], "Review")

        # P0 virtual unmount, deep nesting, empty chat w/ nav, history w/ aside + new turn, portals, artifact & migration
        self.assertEqual(res["virtDeepP"], "Review")
        self.assertEqual(res["virtDeepBare"], "Open")
        self.assertEqual(res["virtNewDiv"], "Settings")
        self.assertEqual(res["virtNewSpan"], "2m")
        self.assertEqual(res["emptyChatSettings"], "Settings")
        self.assertEqual(res["emptyChat2m"], "2m")
        self.assertEqual(res["histAiSettings"], "Settings")
        self.assertEqual(res["histNewTurn"], "Settings")
        self.assertEqual(res["tpSettings"], "Settings")
        self.assertEqual(res["tp2m"], "2m")
        self.assertEqual(res["lateTpSettings"], "Settings")
        self.assertEqual(res["lateTp2m"], "2m")
        self.assertEqual(res["lateTpAfterUnmount"], "Settings")
        self.assertEqual(res["raceTpSettings"], "Settings")
        self.assertEqual(res["raceTpTitle"], "Settings")
        self.assertEqual(res["raceTp2m"], "2m")
        self.assertEqual(res["raceBtnText"], "思考耗时 9秒")
        self.assertEqual(res["artH1"], "Settings")
        self.assertEqual(res["artBody"], "Open")
        self.assertEqual(res["artContentBtn"], "Review")
        self.assertEqual(res["artUnmarkedPreview"], "Review")
        self.assertEqual(res["artClose"], "关闭")
        self.assertEqual(res["dynArtH1"], "Settings")
        self.assertEqual(res["iframeText"], "Settings")
        self.assertEqual(res["relocCompProse"], "Settings")
        self.assertEqual(res["detachedText"], "Settings")

    def test_chromium_content_ownership_and_node_reuse(self):
        html = (FIXTURES_DIR / "ownership.html").read_text(encoding="utf-8")
        self.assertEqual(self._run_in_headless_chromium(html)["contentWrites"], 0)

    def test_chromium_mutation_races(self):
        html = (FIXTURES_DIR / "mutation_races.html").read_text(encoding="utf-8")
        result = self._run_in_headless_chromium(html)
        self.assertEqual(result.pop("migratedTextRecords"), 0, result)
        for scenario, passed in result.items():
            with self.subTest(scenario=scenario):
                self.assertTrue(passed)

    def test_chromium_236_ui_protection_and_streaming_with_open_tooltips(self):
        html = (FIXTURES_DIR / "review_236.html").read_text(encoding="utf-8")
        results = self._run_in_headless_chromium(html)
        self.assertEqual(results["labels"], {
            "settings-empty": "找不到与“No settings match “”匹配的设置",
            "count": "2+ 条匹配",
            "older": "加载更早的消息",
            "loading": "正在搜索消息…",
            "retry": "重试",
            "more": "正在加载更多结果…",
            "empty": "找不到与“No matches”匹配的消息（仅搜索已加载的消息）。",
            "inbox": "收件箱模式",
            "sort": "排序方式",
            "manual": "手动排序",
            "menu-zoom": "缩放",
            "menu-updates": "检查更新",
            "menu-file": "新建对话",
            "auth-instructions": "在浏览器中登录，然后粘贴回调页面上显示的授权码。",
            "auth-label": "授权码",
            "authorize": "提交授权码",
            "options": "其他登录方式",
            "trigger": "添加触发器",
            "comment": "评论计划",
            "feed-empty": "已处理完毕",
            "plugin-section": "插件",
            "permission": "权限",
            "allow": "1仅本次允许",
        })
        self.assertEqual(results["settings"], ["搜索设置", "搜索设置", "Settings"])
        self.assertEqual(results["resultLabels"], ["设置搜索结果", "搜索结果"])
        self.assertEqual(results["sidebarLabels"], ["收件箱模式", "按状态分组时无法更改排序"])
        self.assertEqual(results["auth"], ["粘贴授权码", "Settings"])
        self.assertEqual(results["automation"], ["未命名", "名称", "Untitled"])
        self.assertEqual(results["afterTooltip"], ["Settings", "Settings"])
        self.assertEqual(results["reopened"], ["设置", "设置"])
        self.assertEqual(results["swarm"], ["蜂群", "蜂群", "蜂群", "蜂群", "蜂群标签页"])
        self.assertEqual(results["swarmReused"], ["Swarm", "Swarm", "Swarm", "Swarm", "Swarm tab"])
        self.assertEqual(results["protectedWrites"], 0)
        self.assertTrue(results["protectedEqual"])
        self.assertTrue(results["streamProtected"])
        self.assertLessEqual(results["subtreeQueries"], results["chunks"])

    def test_chromium_portal_history_before_display_writes(self):
        html = (FIXTURES_DIR / "portal_history.html").read_text(encoding="utf-8")
        result = self._run_in_headless_chromium(html)
        self.assertTrue(result["engineCallbackWasHeld"])
        self.assertTrue(result["earlierShadowsTrailing"])
        self.assertTrue(result["crossedFrame"])
        self.assertTrue(result["mutationDuringSettlement"])
        self.assertEqual(result["removedSubtreeScans"], 1)
        ordinary_ui = {
            "control_fake_outside_chat_localized",
            "control_new_earlier_duplicate",
            "control_id_reused_after_both_removed",
            "control_new_earlier_for_preexisting",
        }
        self.assertTrue(ordinary_ui.issubset(result["cases"]))
        for scenario, state in result["cases"].items():
            with self.subTest(scenario=scenario):
                translated = scenario in ordinary_ui
                expected = "设置" if translated else "Settings"
                self.assertEqual(state["text"], expected)
                self.assertEqual(state["title"], expected)
                self.assertEqual(state["writes"], 2 if translated else 0)

    def test_chromium_streaming_performance_benchmark(self):
        """真实无头 Chromium 性能与生命周期回归：原位流式、结构化流式、迁移解绑、2000 按钮批量挂载与重插复绑。"""
        html = (FIXTURES_DIR / "streaming.html").read_text(encoding="utf-8")

        res = self._run_in_headless_chromium(html)
        for key in ("turns2000", "spans2000"):
            m = res[key]
            self.assertEqual(m["totalRecords"], 0, f"{key} received prose MutationRecords: {m}")
            self.assertEqual(m["totalCbCalls"], 0, f"{key} invoked observer callbacks: {m}")
            self.assertEqual(m["totalQsCalls"], 0, f"{key} executed querySelector during streaming: {m}")
            self.assertEqual(m["finalText"], "No projects found", f"{key} mutated prose text: {m}")
            self.assertLess(m["medianCbMs"], 2.0, f"{key} exceeded 2ms budget: {m}")

        # Structured streaming (including inside chat role="dialog"!): 0 querySelector calls and 0 prose writes!
        for key in ("structTurns", "structSpans", "structChatDialog", "structChatMenu"):
            self.assertEqual(res[key]["qsCalls"], 0, f"{key} ran querySelector on structured prose: {res[key]}")
            self.assertTrue(res[key]["untouched"], f"{key} mutated structured prose: {res[key]}")

        # Migrated Text into .prose (both single node and >520-sibling subtree): 0 characterData records!
        self.assertEqual(res["migratedBench"]["charDataRecords"], 0, res["migratedBench"])
        self.assertEqual(res["migratedBench"]["finalText"], "Worked for 119s")
        self.assertEqual(res["bigMigratedBench"]["restored"], "Worked for 17s", res["bigMigratedBench"])
        self.assertEqual(res["bigMigratedBench"]["charDataRecords"], 0, res["bigMigratedBench"])
        self.assertEqual(res["bigMigratedBench"]["finalText"], "Worked for 119s")

        # 2,000-slot mount: zero disconnect storm, linear observe count, no 1s long task, detached button re-binds!
        b = res["bulk2000"]
        self.assertEqual(b["firstMount"], {"disconnects": 0, "observations": 2000}, b)
        self.assertEqual(b["reorder"], {"disconnects": 0, "observations": 0, "writes": 0}, b)
        self.assertEqual(b["remount"]["disconnects"], 2000, b)
        self.assertEqual(b["remount"]["observations"], 2000, b)
        self.assertTrue(b["remount"]["all2000Restored"], b)
        self.assertTrue(b["remount"]["all2000Rebound"], b)
        self.assertLess(b["maxRafMs"], 40.0, f"long task regressed: {b}")
        self.assertTrue(b["all2000Translated"], f"not all 2000 buttons translated: {b}")
        self.assertEqual(b["reinsertedBtnText"], "运行耗时 99秒", f"re-inserted button failed to re-bind: {b}")

    def test_chromium_startup_2000_buttons_no_long_task(self):
        """真实无头 Chromium 启动性能回归：页面初始已有 2,000 个按钮时分帧初始化，不产生 Long Task。"""
        html = (FIXTURES_DIR / "startup.html").read_text(encoding="utf-8")

        for scenario, expected_count in (("steady", 2000), ("remove-once", 1999)):
            with self.subTest(scenario=scenario):
                res = self._run_in_headless_chromium(html.replace("__STARTUP_SCENARIO__", scenario))
                self.assertEqual(res["buttonCount"], expected_count, res)
                self.assertTrue(res["allTranslated"], res)
                self.assertTrue(res["tailTranslated"], res)
                self.assertTrue(res["reportsLongTasks"], "Chromium did not support Long Task instrumentation")
                self.assertLess(res["dclBootMs"], 30.0, res)
                self.assertLess(res["maxRafMs"], 30.0, res)
                self.assertEqual(res["longTasks"], [], res)

    def test_shortcut_preserves_custom_proxy_wrapper_and_relaunch_spec(self):
        self.assertEqual(_ag_common.split_windows_cmdline(""), [])
        self.assertEqual(_ag_common.split_windows_cmdline("   "), [])
        self.assertEqual(
            _ag_common.split_windows_cmdline(
                r'"C:\proxy\launch-antigravity.pyw" "D:\Tools\Antigravity\antigravity\Antigravity.exe" --proxy-server=http://127.0.0.1:7897'
            ),
            [
                r"C:\proxy\launch-antigravity.pyw",
                r"D:\Tools\Antigravity\antigravity\Antigravity.exe",
                "--proxy-server=http://127.0.0.1:7897",
            ],
        )

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            app_dir = root / "antigravity"
            app_dir.mkdir(parents=True)
            exe_path = app_dir / "Antigravity.exe"
            exe_path.write_bytes(b"MZ")

            wrapper_dir = root / "python312"
            wrapper_dir.mkdir(parents=True)
            wrapper_exe = wrapper_dir / "pythonw.exe"
            wrapper_exe.write_bytes(b"MZ")
            wrapper_script = root / "launch-antigravity.pyw"
            wrapper_script.write_text("# wrapper", encoding="utf-8")

            self.assertTrue(
                _ag_common.is_custom_wrapper_shortcut(
                    str(wrapper_exe),
                    f'"{wrapper_script}" "{exe_path}"',
                    str(exe_path),
                )
            )
            self.assertFalse(
                _ag_common.is_custom_wrapper_shortcut(str(exe_path), "", str(exe_path))
            )
            self.assertFalse(
                _ag_common.is_custom_wrapper_shortcut(
                    str(root / "missing-launcher.exe"), "", str(exe_path)
                )
            )

            # Case 1: Custom proxy wrapper shortcut
            cmd1, cwd1 = _ag_common.resolve_windows_launch_spec(
                str(app_dir),
                lnk_path=str(root / "Antigravity.lnk"),
                shortcut_reader=lambda _p: {
                    "TargetPath": str(wrapper_exe),
                    "Arguments": f'"{wrapper_script}" "{exe_path}"',
                    "WorkingDirectory": str(wrapper_dir),
                },
            )
            self.assertEqual(
                cmd1,
                [str(wrapper_exe), str(wrapper_script), str(exe_path), "--remote-debugging-port=0"],
            )
            self.assertEqual(cwd1, str(wrapper_dir))

            # Case 2: Direct Antigravity.exe shortcut with custom --proxy-server flag
            cmd2, cwd2 = _ag_common.resolve_windows_launch_spec(
                str(app_dir),
                lnk_path=str(root / "Antigravity.lnk"),
                shortcut_reader=lambda _p: {
                    "TargetPath": str(exe_path),
                    "Arguments": "--proxy-server=http://127.0.0.1:7897",
                    "WorkingDirectory": str(app_dir),
                },
            )
            self.assertEqual(
                cmd2,
                [str(exe_path), "--proxy-server=http://127.0.0.1:7897", "--remote-debugging-port=0"],
            )
            self.assertEqual(cwd2, str(app_dir))

            # Case 3: Legacy corrupted shortcut (TargetPath=Antigravity.exe, Arguments starts with .pyw)
            cmd3, cwd3 = _ag_common.resolve_windows_launch_spec(
                str(app_dir),
                lnk_path=str(root / "Antigravity.lnk"),
                shortcut_reader=lambda _p: {
                    "TargetPath": str(exe_path),
                    "Arguments": f'"{wrapper_script}" "{exe_path}" --remote-debugging-port=0',
                    "WorkingDirectory": str(app_dir),
                },
            )
            self.assertEqual(cmd3, [str(exe_path), "--remote-debugging-port=0"])
            self.assertEqual(cwd3, str(app_dir))

            if sys.platform == "win32":
                import subprocess

                desktop = root / "Desktop"
                desktop.mkdir()
                lnk = desktop / "Antigravity.lnk"
                ps_create = (
                    f"$wsh = New-Object -ComObject WScript.Shell; "
                    f"$s = $wsh.CreateShortcut('{str(lnk).replace(chr(39), chr(39)*2)}'); "
                    f"$s.TargetPath = '{str(wrapper_exe).replace(chr(39), chr(39)*2)}'; "
                    f"$s.Arguments = '\"{wrapper_script}\" \"{exe_path}\"'; "
                    f"$s.WorkingDirectory = '{str(wrapper_dir).replace(chr(39), chr(39)*2)}'; "
                    f"$s.Save()"
                )
                subprocess.run(
                    ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_create],
                    check=True,
                )

                with mock.patch.object(_ag_common, "get_desktop_dir", lambda: str(desktop)):
                    _ag_common.ensure_desktop_shortcut(str(exe_path))
                    info = _ag_common.read_windows_shortcut(str(lnk))
                    self.assertIsNotNone(info)
                    self.assertEqual(Path(info["TargetPath"]).resolve(), wrapper_exe.resolve())
                    self.assertEqual(Path(info["WorkingDirectory"]).resolve(), wrapper_dir.resolve())
                    self.assertIn(str(wrapper_script), info["Arguments"])
                    self.assertIn("--remote-debugging-port=0", info["Arguments"])
                    self.assertEqual(info["Arguments"].count("--remote-debugging-port"), 1)
                    self.assertTrue(info["IconLocation"].startswith(str(exe_path)))

                    # Second call must be completely idempotent
                    _ag_common.ensure_desktop_shortcut(str(exe_path))
                    info2 = _ag_common.read_windows_shortcut(str(lnk))
                    self.assertEqual(info2["Arguments"], info["Arguments"])
                    self.assertEqual(info2["TargetPath"], info["TargetPath"])

    def test_native_menu_behavior_in_node(self):
        import shutil
        import subprocess

        node = shutil.which("node")
        if not node:
            self.skipTest("node not installed")
        subprocess.run(
            [node, str(FIXTURES_DIR / "native_menu.cjs"),
             str(REPO_DIR / "antigravity_localization" / "renderer")],
            check=True,
        )

    def test_swarm_sidecar_assets_in_node(self):
        import subprocess

        node = shutil.which("node")
        if not node:
            self.skipTest("node not installed")
        redirects = (
            "const REDIRECT_STATUSES = new Set([302]);\n"
            + SWARM_EDIT.anchor
            + "\n    }\n    return response;\n}\nmodule.exports = pluginResponse;\n"
        ).encode("utf-8")
        official = {"dist/preload.js": b"// preload", SWARM_EDIT.path: redirects}
        patched = patched_sources(official)
        self.assertNotEqual(patched[SWARM_EDIT.path], redirects)
        for drifted in (b"// new protocol handler", redirects + redirects):
            official[SWARM_EDIT.path] = drifted
            self.assertEqual(patched_sources(official)[SWARM_EDIT.path], drifted)
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "redirects.js"
            script.write_bytes(patched[SWARM_EDIT.path])
            subprocess.run(
                [node, str(FIXTURES_DIR / "swarm_board.cjs"), str(script)],
                check=True,
                timeout=15,
            )

    def test_native_menu_edits_fall_back_together_when_an_anchor_drifts(self):
        official = {
            "dist/preload.js": b"// preload",
            "dist/menu.js": "\n".join(edit.anchor for edit in MENU_EDITS if edit.path == "dist/menu.js").encode(),
            "dist/updater.js": b"// updater with new structure",
            "dist/main.js": b"const labels = { label: 'Quit' };\r\n",
        }
        result = patched_sources(official)
        self.assertEqual(result["dist/menu.js"], official["dist/menu.js"])
        self.assertEqual(result["dist/updater.js"], official["dist/updater.js"])
        self.assertIn("label: '退出'", result["dist/main.js"].decode())
        self.assertIn(DOM_TRANSLATOR_INJECTION, result["dist/preload.js"].decode())

        official["dist/main.js"] *= 2
        self.assertEqual(patched_sources(official)["dist/main.js"], official["dist/main.js"])

    def test_chromium_overview_and_p0_regressions(self):
        html = (FIXTURES_DIR / "overview_and_p0.html").read_text(encoding="utf-8")
        res = self._run_in_headless_chromium(html)

        self.assertEqual(res["ddOverview"], "概览")
        self.assertEqual(res["ddCustomizeAria"], "自定义分区")
        self.assertEqual(res["ddReview"], "审阅")
        self.assertEqual(res["ddFiles"], "文件")
        self.assertEqual(res["ddTerminal"], "终端")
        self.assertEqual(res["ddPlugins"], "插件")
        self.assertEqual(res["ddBgLbl"], "后台任务")
        self.assertEqual(res["ddBgBadge"], "8")
        self.assertTrue(res["ddBgBadgeSameNode"])
        self.assertEqual(res["ddBgMore"], "展开其余 3 项")
        self.assertEqual(res["ddBgCustomBtn"], "Review")
        self.assertEqual(res["nestedP1Lbl"], "Settings")
        self.assertEqual(res["nestedP1Btn"], "Review")
        self.assertEqual(res["extHostHdr"], "Settings")
        self.assertEqual(res["extDecorator"], "Settings")
        self.assertEqual(res["extAccumulated"], "Settings")
        self.assertEqual(res["ddReviewDetail"], "Settings")
        self.assertEqual(res["ddDiffStats"], "Settings")
        self.assertEqual(res["ddPluginItem"], "Settings")
        self.assertEqual(res["ddBgTaskText"], "Settings")

        self.assertEqual(res["dockOverview"], "概览")
        self.assertEqual(res["dockReview"], "审阅")
        self.assertEqual(res["dockBgLbl"], "后台任务")
        self.assertEqual(res["dockBgBadge"], "4")
        self.assertEqual(res["auxBgLbl"], "后台任务")
        self.assertEqual(res["auxBgBadge"], "2")

        self.assertEqual(res["permCmd"], "false")
        self.assertEqual(res["permArg"], "Open")
        self.assertEqual(res["permPh"], "Edit")
        self.assertEqual(res["permVal"], "Settings")
        self.assertEqual(res["permConfirm"], "正在保存...")
        self.assertEqual(res["declPermTitle"], "配置 Settings")
        self.assertEqual(res["declPermCloseAria"], "关闭")
        self.assertEqual(res["permIntroText"], "Settings 在运行前需要您补充以下信息。")
        self.assertTrue(res["permExtNodePreserved"])
        self.assertEqual(res["permFormCollText"], "Workspaces 在运行前需要您补充以下信息。")
        self.assertTrue(res["permFormCollExtPreserved"])
        self.assertEqual(
            res["permReviewCollText"],
            "由 Access grants 创建的智能体将在独立的 workspace 中运行，拥有独立权限，您可以随时在 workspace 设置页面中更改。 在默认权限之外，Workspaces 还请求以下访问权限。",
        )
        self.assertTrue(res["permReviewCollExtPreserved"])
        self.assertEqual(res["permRevWsHdr"], "工作区")
        self.assertEqual(res["permRevWsDesc"], "这些智能体可访问的文件夹。")
        self.assertEqual(res["permRevAgHdr"], "访问授权")
        self.assertEqual(res["permRevAgDesc"], "这些智能体可使用的命令和文件。")
        self.assertEqual(res["bundleCautionTitle"], "添加捆绑包前审阅")
        self.assertEqual(res["bundleCautionSingleIntro"], "捆绑包 Open 中的此插件代码审核标准可能较为宽松。添加捆绑包前请先审阅其内容。")
        self.assertEqual(res["bundleCautionPluralIntro"], "捆绑包 Files 中的这些插件代码审核标准可能较为宽松。添加捆绑包前请先审阅其内容。")
        self.assertEqual(res["bundleCautionMember"], "Settings")
        self.assertEqual(res["conflictCurLbl"], "当前已安装")
        self.assertEqual(res["conflictCurName"], "Files")
        self.assertEqual(res["conflictCurDesc"], "Review")
        self.assertEqual(res["conflictIncLbl"], "替换为")
        self.assertEqual(res["conflictIncName"], "Settings")
        self.assertEqual(res["permNoFolder"], "未选择文件夹")
        self.assertEqual(res["permBrowse"], "浏览")
        self.assertEqual(res["permGrantHdr"], "访问授权")
        self.assertEqual(res["permGrantDesc"], "这些智能体可使用的命令和文件。")
        self.assertEqual(res["permGrantToggleAria"], "命令，2 项授权")
        self.assertEqual(res["permGrantLbl"], "命令")
        self.assertEqual(res["permFooterHint"], "请填写所有必填项以继续。")
        self.assertEqual(res["permBack"], "返回")
        self.assertEqual(res["permCancel"], "取消")
        self.assertEqual(res["permNext"], "下一步：审阅权限")
        self.assertEqual(res["cautionTitle"], "安装前审阅插件")
        self.assertEqual(res["cautionIntro"], "此插件的源码位于 third_party，审核标准可能较标准 Google 代码更为宽松。安装前请先审阅其内容。")
        self.assertEqual(res["cautionPluginName"], "Files")
        self.assertEqual(res["cautionCancel"], "取消")
        self.assertEqual(res["cautionConfirm"], "仍要添加")
        self.assertEqual(res["cautionReview"], "审阅内容")
        self.assertEqual(res["conflictTitle"], '安装目录“Settings”已被占用')
        self.assertEqual(res["conflictIntro"], "替换将移除当前已安装的插件，并在原位置安装新插件。")
        self.assertEqual(res["conflictCancel"], "取消")
        self.assertEqual(res["conflictReplace"], "正在替换...")
        self.assertEqual(res["delMcpTitle"], "删除 MCP 服务器")
        self.assertEqual(res["delMcpBody"], "确定要删除 Settings 吗？此操作会将其从 MCP 配置中移除。")
        self.assertEqual(res["delMcpName"], "Settings")
        self.assertEqual(res["delMcpCancel"], "取消")
        self.assertEqual(res["delMcpConfirm"], "删除")
        self.assertEqual(res["delSidecarTitle"], "删除任务")
        self.assertEqual(res["delSidecarBody"], "确定要删除 Review 吗？此操作无法撤销。")
        self.assertEqual(res["delSidecarName"], "Review")
        self.assertEqual(res["delSidecarCancel"], "取消")
        self.assertEqual(res["delSidecarConfirm"], "删除")
        self.assertEqual(res["delSkillTitle"], "删除技能")
        self.assertEqual(res["delSkillBody"], "删除 Files 吗？此操作会将其从配置目录中移除。")
        self.assertEqual(res["delSkillName"], "Files")
        self.assertEqual(res["delSkillNote"], "此技能来自扩展市场，之后您随时可以重新添加。")
        self.assertEqual(res["delSkillErr"], "Open")
        self.assertEqual(res["customSidebarTitle"], "自定义侧边栏")
        self.assertEqual(res["customRowGroupBy"], "分组方式")
        self.assertEqual(res["customBtnGroupBy"], "工作区")
        self.assertEqual(res["customBtnGroupByAria"], "分组方式：工作区")
        self.assertEqual(res["customRowAutoPin"], "自动固定")
        self.assertEqual(res["customRowIdle"], "空闲对话")
        self.assertEqual(res["customBtnIdle"], "显示 5 项")
        self.assertEqual(res["customBtnIdleAria"], "空闲对话：显示 5 项")
        self.assertEqual(res["customSecDec"], "装饰项")
        self.assertEqual(res["customSecFilters"], "筛选")
        self.assertEqual(res["customRowSched"], "显示自动化对话")
        self.assertEqual(res["customExtName"], "Settings")
        self.assertEqual(res["tipIdleText"], "仅在按状态分组时生效")
        self.assertEqual(res["ctxHdr"], "添加上下文")
        self.assertEqual(res["ctxFiles"], "文件")
        self.assertEqual(res["ctxFolder"], "文件夹")
        self.assertEqual(res["ctxMentions"], "提及")
        self.assertEqual(res["ctxActions"], "操作")
        self.assertEqual(res["ctxBrowser"], "浏览器")
        self.assertEqual(res["ctxScreenRec"], "屏幕录制")
        self.assertEqual(res["ctxDrive"], "云端硬盘")
        self.assertEqual(res["ctxSetup"], "配置")
        self.assertEqual(res["ctxLogin"], "登录")
        self.assertEqual(res["ctxConn"], "连接器")
        self.assertEqual(res["ctxConnBadge"], "3 个已开启")
        self.assertEqual(res["ctxHdrAfter"], "Add Context")
        self.assertEqual(res["ctxDriveAfter"], "Drive")
        self.assertEqual(res["ctxConnServer"], "Settings")
        self.assertEqual(res["ctxConnFiles"], "Files")
        self.assertEqual(res["ctxConnBrowser"], "Browser")
        self.assertEqual(res["connDomNestedFiles"], "Files")
        self.assertEqual(res["ctxSpoofItem"], "Settings")
        self.assertEqual(res["ctxSpoofFiles"], "Files")
        self.assertEqual(res["palFilterAria"], "排序和筛选对话（已启用 2 项）")
        self.assertEqual(res["palSortHdr"], "对话排序")
        self.assertEqual(res["palLastUpd"], "最后更新")
        self.assertEqual(res["palFilterHdr"], "筛选")
        self.assertEqual(res["palOnlyAuto"], "仅看自动化")
        self.assertEqual(res["palSortHdrAfter"], "Sort Conversations")
        self.assertEqual(res["palLastUpdAfter"], "Last Updated")
        self.assertEqual(res["palFilterHdrAfter"], "Filter")
        self.assertEqual(res["palOnlyAutoAfter"], "Only Automations")
        self.assertEqual(res["haspHdrBefore"], "添加上下文")
        self.assertEqual(res["haspFilesBefore"], "文件")
        self.assertEqual(res["haspHdrAfter"], "Add Context")
        self.assertEqual(res["haspFilesAfter"], "Files")
        self.assertEqual(res["ariaChgHdrBefore"], "添加上下文")
        self.assertEqual(res["ariaChgHdrAfter"], "Add Context")
        self.assertEqual(res["dupMenuBefore"], "文件")
        self.assertEqual(res["dupMenu1After"], "Files")
        self.assertEqual(res["dupMenu2After"], "Files")
        self.assertEqual(res["forgedItem1"], "Files")
        self.assertEqual(res["forgedItem2"], "Files")
        self.assertEqual(res["forgedItem3"], "Last Updated")
        self.assertEqual(res["ttLiveBefore"], "设置")
        self.assertEqual(res["ttLiveMutated"], "重新加载")
        self.assertEqual(res["ttLive1After"], "Reload")
        self.assertEqual(res["ttLive2After"], "Reload")
        self.assertEqual(res["ttCeBefore"], "设置")
        self.assertEqual(res["ttCeAfter"], "Settings")
        self.assertEqual(res["runStopAria"], "Stop execution")
        self.assertEqual(res["tipRunStop"], "停止")

        self.assertEqual(res["gcpProjText"], "Settings")
        self.assertEqual(res["gcpProjTitle"], "Settings")
        self.assertEqual(res["normalSelectItem"], "系统默认")

        self.assertEqual(res["dynTurnInitial"], "设置")
        self.assertEqual(res["dynTurnAfter"], "Settings")
        self.assertEqual(res["agyPrefixGuard"], "Settings")

        self.assertEqual(res["lateDlgBefore"], "Settings")
        self.assertEqual(res["lateDlgAfter"], "设置")

        self.assertEqual(res["nestedArtName"], "Settings")
        self.assertEqual(res["nestedArtClose"], "关闭")
        self.assertEqual(res["nestedArtCloseTitle"], "关闭")
        self.assertEqual(res["nestedArtContentBtn"], "Review")
        self.assertEqual(res["proseFakeArtText"], "Close")
        self.assertEqual(res["proseFakeArtTitle"], "Copy")
        self.assertEqual(res["dynProseArtInitial"], "关闭")
        self.assertEqual(res["dynProseArtAfter"], "Close")
        self.assertEqual(res["dynProseArtTitleAfter"], "Copy")

        self.assertEqual(res["tipOvText"], "切换概览面板")
        self.assertEqual(res["tipOvKbd"], "Review")
        self.assertEqual(res["tipDupText"], "Settings")
        self.assertEqual(res["tipProseText"], "Open")
        self.assertEqual(res["tipRevokeInitial"], "新建终端")
        self.assertEqual(res["tipRevokeAfter"], "New Terminal")
        self.assertEqual(res["tipProjText"], "Settings")
        self.assertEqual(res["browserReload"], "重新加载")
        self.assertEqual(res["browserReloadTitle"], "重新加载")
        self.assertEqual(res["termTitle"], "终端")
        self.assertEqual(res["guardedWrites"], 0)

    def test_chromium_perf_stress_and_deep_tree(self):
        html = (FIXTURES_DIR / "perf_stress.html").read_text(encoding="utf-8")
        res = self._run_in_headless_chromium(html)

        self.assertTrue(res["reportsLongTasks"])
        self.assertEqual(res["longTasks"], [])
        self.assertTrue(res["rootStormOk"])
        self.assertGreaterEqual(res["lateTranslatedInFrames"], 0)
        self.assertLessEqual(res["lateTranslatedInFrames"], 3)
        self.assertLessEqual(res["batchMedianMs"], 15.0)
        self.assertTrue(res["deep1000SettledOk"])
        self.assertLessEqual(res["deep1000TotalMs"], 1000.0)
        self.assertEqual(res["artCloseText"], "关闭")
        self.assertTrue(res["artBodyUntouched"])
        self.assertEqual(res["artBodyWrites"], 0)
        self.assertTrue(res["artDelayedUntouched"])
        self.assertEqual(res["artDelayedWrites"], 0)
        self.assertTrue(res["tooltipsAllTranslated"])
        self.assertGreaterEqual(res["qsaDeltaFor60Tooltips"], 1)
        self.assertLessEqual(res["qsaDeltaFor60Tooltips"], 130)
        self.assertEqual(res["qsaDeltaForUnrelated"], 0)
        self.assertTrue(res["openTipStayedTranslated"])
        self.assertTrue(res["p1StormOk"])
        self.assertGreaterEqual(res["p1LateTranslatedInFrames"], 0)
        self.assertLessEqual(res["p1LateTranslatedInFrames"], 3)

    def test_native_patch_plan_builds_valid_javascript(self):
        import shutil
        import subprocess
        with tempfile.TemporaryDirectory() as tmp:
            app_dir = Path(tmp) / "app"
            dist = app_dir / "dist"
            dist.mkdir(parents=True)
            preload_p = dist / "preload.js"
            menu_p = dist / "menu.js"
            updater_p = dist / "updater.js"
            ls_p = dist / "languageServer.js"
            tray_p = dist / "tray.js"
            main_p = dist / "main.js"
            splash_p = dist / "provisionSplash.js"

            preload_p.write_text("// preload\n", encoding="utf-8")
            menu_p.write_text(
                "function addItemToSubmenu(appMenu, submenuLabel) {\n"
                "  const submenuItem = appMenu.items.find((item) => item.label === submenuLabel);\n"
                "}\n"
                "function configureViewZoomMenu(appMenu) {\n"
                "  const viewMenuItem = appMenu.items?.find((item) => item.label === 'View');\n"
                "}\n"
                "function clickItem(menuItem) {\n"
                "  const action = updater_1.updateActions[menuItem.label];\n"
                "}\n",
                encoding="utf-8",
            )
            updater_p.write_text(
                "function updateMenuState(step) {\n"
                "    const item = null;\n"
                "    if (true) {\n"
                "        if (item) {\n"
                "            item.label = step;\n"
                "            item.enabled = exports.updateActions[step] !== undefined;\n"
                "        }\n"
                "    }\n"
                "}\n",
                encoding="utf-8",
            )
            ls_p.write_text("var env = { PATH: '' };\n", encoding="utf-8")
            tray_p.write_text("const s = 'No';\n", encoding="utf-8")
            main_p.write_text("const l = 'Quit';\n", encoding="utf-8")
            splash_p.write_text("const p = 'Setting up WSL: ';\n", encoding="utf-8")

            official = {p.relative_to(app_dir).as_posix(): p.read_bytes() for p in dist.glob("*.js")}
            patched = patched_sources(official)
            self.assertEqual(patched_sources(official), patched)
            for name, content in patched.items():
                (app_dir / name).write_bytes(content)

            menu_txt = menu_p.read_text(encoding="utf-8")
            updater_txt = updater_p.read_text(encoding="utf-8")
            self.assertEqual(menu_txt.count("role?.toLowerCase() === 'viewmenu'"), 1)
            self.assertEqual(menu_txt.count("menuItem.__agUpdateStep ?? menuItem.__agOrigLabel ?? menuItem.label"), 1)
            self.assertEqual(menu_txt.count("Antigravity Chinese Localization Engine - Menu"), 1)
            self.assertEqual(updater_txt.count("item.__agUpdateStep = step;"), 1)
            self.assertIn("exports._agTranslateUpdateStep?.(step) ?? step", updater_txt)
            self.assertIn("'Checking for Updates...': '正在检查更新...'", menu_txt)

            node = shutil.which("node")
            if node:
                for p in (preload_p, menu_p, updater_p):
                    subprocess.run([node, "--check", str(p)], check=True)


if __name__ == "__main__":
    unittest.main()

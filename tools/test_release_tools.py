# SPDX-License-Identifier: GPL-3.0-or-later
"""测试打包命名、macOS .app 组装、CI 摘要生成与双语发行说明工具。"""

import json
from pathlib import Path
import plistlib
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from ci_summary import (
    parse_cargo_test_log,
    parse_pytest_log,
    parse_python_unittest_log,
    render_resolve_summary,
    render_test_summary,
)
from distribution import render_source_md
from package import (
    artifact_filename,
    assemble_macos_app,
    locate_binary,
    resolve_version_label,
    run_hdiutil_create,
)
from release_notes import (
    encode_lock_marker,
    extract_lock_from_body,
    render_release_notes,
)

SAMPLE_LOCK = {
    "schema": 1,
    "product": "v0.2.0",
    "workspace": "1" * 40,
    "desktop": {"commit": "2" * 40, "dirty": False},
    "emulator": {
        "repo": "rainafter-labs/bbk-cappuccino-emulator",
        "version": "0.2.3",
        "git_tag": "v0.2.3",
        "commit": "3" * 40,
        "protocolVersion": "1.0",
        "artifacts": {
            "x86_64-unknown-linux-gnu": "sha256:" + "a" * 64,
            "aarch64-unknown-linux-gnu": "sha256:" + "b" * 64,
            "x86_64-apple-darwin": "sha256:" + "c" * 64,
            "aarch64-apple-darwin": "sha256:" + "d" * 64,
            "x86_64-pc-windows-msvc": "sha256:" + "e" * 64,
        },
    },
    "blender": {
        "repo": "rainafter-labs/bbk-cappuccino-blender",
        "version": "1.0.1",
        "git_tag": "v1.0.1",
        "commit": "4" * 40,
        "manifestVersion": 1,
    },
}


class ReleaseToolsTests(unittest.TestCase):
    def test_short_artifact_filenames_and_version_resolution(self):
        tauri_conf = {"version": "0.1.0", "productName": "BBK Cappuccino", "identifier": "io.github.rainafterlabs.bbk-cappuccino"}
        self.assertEqual(resolve_version_label(SAMPLE_LOCK, tauri_conf), "v0.2.0")
        self.assertEqual(resolve_version_label({"product": "main"}, tauri_conf), "v0.1.0")
        self.assertEqual(artifact_filename("aarch64-apple-darwin", "v0.2.0"), "BBK-Cappuccino-v0.2.0-macos-arm64.dmg")
        self.assertEqual(artifact_filename("x86_64-apple-darwin", "v0.2.0"), "BBK-Cappuccino-v0.2.0-macos-x64.dmg")
        self.assertEqual(artifact_filename("x86_64-pc-windows-msvc", "v0.2.0"), "BBK-Cappuccino-v0.2.0-windows-x64.zip")
        self.assertEqual(artifact_filename("x86_64-unknown-linux-gnu", "v0.2.0"), "BBK-Cappuccino-v0.2.0-linux-x64.tar.gz")
        self.assertEqual(artifact_filename("aarch64-unknown-linux-gnu", "v0.2.0"), "BBK-Cappuccino-v0.2.0-linux-arm64.tar.gz")

    def test_locate_binary_prefers_cross_target_then_native(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = Path(tmp)
            native = app / "target/release/bbk-cappuccino-desktop"
            native.parent.mkdir(parents=True)
            native.write_bytes(b"native")
            self.assertEqual(locate_binary(app, "release", "x86_64-apple-darwin"), native)

            cross = app / "target/x86_64-apple-darwin/release/bbk-cappuccino-desktop"
            cross.parent.mkdir(parents=True)
            cross.write_bytes(b"cross")
            self.assertEqual(locate_binary(app, "release", "x86_64-apple-darwin"), cross)

    def test_assemble_macos_app_bundle_structure(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            binary = root / "bbk-cappuccino-desktop"
            binary.write_bytes(b"macho")
            icon = root / "icon.icns"
            icon.write_bytes(b"icns")
            res_src = root / "res"
            res_src.mkdir()
            (res_src / "upstreams.toml").write_text("[emulator]\n", encoding="utf-8")

            app_bundle = root / "BBK Cappuccino.app"
            tauri_conf = {"productName": "BBK Cappuccino", "identifier": "io.github.rainafterlabs.bbk-cappuccino"}
            assemble_macos_app(app_bundle, binary, res_src, tauri_conf, "v0.2.0", icon)

            self.assertTrue((app_bundle / "Contents/MacOS/bbk-cappuccino-desktop").is_file())
            self.assertTrue((app_bundle / "Contents/Resources/icon.icns").is_file())
            self.assertTrue((app_bundle / "Contents/Resources/upstreams.toml").is_file())
            plist = plistlib.loads((app_bundle / "Contents/Info.plist").read_bytes())
            self.assertEqual(plist["CFBundleShortVersionString"], "0.2.0")
            self.assertEqual(plist["CFBundleExecutable"], "bbk-cappuccino-desktop")
            self.assertEqual(plist["CFBundleIconFile"], "icon.icns")

    def test_source_md_links_exact_commits_without_sources_zip(self):
        md = render_source_md("1" * 40, SAMPLE_LOCK, "vendor/emulator/sidecar/x86_64-apple-darwin/mtk6235-sidecar")
        self.assertIn("bbk-cappuccino-desktop/tree/" + "2" * 40, md)
        self.assertIn("releases/tag/v0.2.3", md)
        self.assertNotIn("-sources.zip", md)

    def test_ci_summary_resolve_and_test_parsers(self):
        md = render_resolve_summary(SAMPLE_LOCK)
        self.assertIn("## Release Version Lock Summary", md)
        self.assertIn("```json", md)
        self.assertIn("protocol `v1.0`", md)

        cargo = parse_cargo_test_log("Rust protocol", "test result: ok. 3 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.12s\n")
        self.assertEqual((cargo["passed"], cargo["failed"], cargo["ok"]), (3, 0, True))

        py = parse_python_unittest_log("Packaging tools", "Ran 6 tests in 0.045s\n\nOK\n")
        self.assertEqual((py["passed"], py["failed"], py["ok"]), (6, 0, True))

        pt = parse_pytest_log("Emulator protocol", "14 passed, 1 skipped in 0.85s\n")
        self.assertEqual((pt["passed"], pt["skipped"], pt["ok"]), (14, 1, True))

        with tempfile.TemporaryDirectory() as tmp:
            vdir = Path(tmp)
            (vdir / "bbk-cappuccino__audio.json").write_text(json.dumps({
                "success": True,
                "numPassedTests": 5,
                "numFailedTests": 0,
                "numPendingTests": 0,
                "numTodoTests": 0,
                "testResults": [{"name": str(vdir / "audio.test.ts"), "status": "passed", "startTime": 100, "endTime": 140, "assertionResults": [{}] * 5}],
            }), encoding="utf-8")
            report = render_test_summary("Unified Report", vitest_dir=vdir, workspace_root=vdir)
            self.assertIn("`@bbk-cappuccino/audio`", report)
            self.assertIn("audio.test.ts", report)

    def test_bilingual_release_notes_and_lock_marker_roundtrip(self):
        marker = encode_lock_marker(SAMPLE_LOCK)
        self.assertEqual(extract_lock_from_body(f"hello\n{marker}\nworld"), SAMPLE_LOCK)

        changes = {
            "Desktop": {
                "repo": "rainafter-labs/bbk-cappuccino-desktop",
                "prev": "9" * 40,
                "cur": "2" * 40,
                "commits": [
                    {"sha": "abcdef1", "subject": "feat(desktop): ✨ 支持 macOS DMG 打包", "repo": "rainafter-labs/bbk-cappuccino-desktop"},
                    {"sha": "1234567", "subject": "fix(gpu): 🐛 清理 macOS 编译警告", "repo": "rainafter-labs/bbk-cappuccino-desktop"},
                ],
            }
        }
        notes = render_release_notes(
            SAMPLE_LOCK,
            checksums=[("BBK-Cappuccino-v0.2.0-macos-arm64.dmg", "f" * 64)],
            changes=changes,
            previous_tag="v0.1.0",
        )
        self.assertIn("## 简体中文", notes)
        self.assertIn("## English", notes)
        self.assertIn("BBK-Cappuccino-v0.2.0-macos-arm64.dmg", notes)
        self.assertIn("xattr -cr", notes)
        self.assertEqual(extract_lock_from_body(notes), SAMPLE_LOCK)

    def test_hdiutil_retries_on_resource_busy(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dmg = root / "out.dmg"
            calls = []

            def fake_run(cmd, **_kwargs):
                calls.append(cmd)
                if len(calls) < 3:
                    dmg.write_bytes(b"partial")
                    return subprocess.CompletedProcess(cmd, 1, "", "hdiutil: create failed - Resource busy\n")
                dmg.write_bytes(b"ok")
                return subprocess.CompletedProcess(cmd, 0, "created\n", "")

            with patch("package.subprocess.run", side_effect=fake_run), patch("package.time.sleep"):
                run_hdiutil_create("BBK Cappuccino", root, dmg, attempts=4, backoff_seconds=0.1)
            self.assertEqual(len(calls), 3)
            self.assertEqual(dmg.read_bytes(), b"ok")

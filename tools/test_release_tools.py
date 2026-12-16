# SPDX-License-Identifier: GPL-3.0-or-later
"""测试打包命名、macOS .app 组装、CI 摘要生成与双语发行说明工具。"""

import hashlib
import io
import json
from pathlib import Path
import plistlib
import subprocess
import sys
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
    PACKAGE_SPECS,
    artifact_filename,
    artifact_filenames,
    assemble_macos_app,
    locate_binary,
    resolve_version_label,
    run_hdiutil_create,
    verify_stage,
)
from release_notes import (
    build_compare_links,
    encode_lock_marker,
    extract_changelog_section,
    extract_lock_from_body,
    load_bilingual_changelog,
    main as release_notes_main,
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
        self.assertEqual(artifact_filename("x86_64-unknown-linux-gnu", "v0.2.0"), "BBK-Cappuccino-v0.2.0-linux-x64.AppImage")
        self.assertEqual(artifact_filename("aarch64-unknown-linux-gnu", "v0.2.0"), "BBK-Cappuccino-v0.2.0-linux-arm64.AppImage")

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

    def test_verify_stage_requires_seven_matching_files_and_checksums(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            packages = root / "release-packages"
            checksums = root / "release-checksums"
            packages.mkdir()
            checksums.mkdir()
            tag = "v0.2.0"
            names = [name for triple in PACKAGE_SPECS for name in artifact_filenames(triple, tag)]
            self.assertEqual(len(set(names)), 7)
            for name in names:
                (packages / name).write_bytes(name.encode())
                digest = hashlib.sha256(name.encode()).hexdigest()
                (checksums / (name + ".sha256")).write_text(f"{digest}  {name}\n")
            verify_stage(root, tag)
            full = packages / "BBK-Cappuccino-v0.2.0-linux-arm64-full.AppImage"
            full.write_bytes(b"corrupt")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                verify_stage(root, tag)
            full.rename(packages / "wrong.AppImage")
            with self.assertRaisesRegex(ValueError, "制品不匹配"):
                verify_stage(root, tag)

    def test_extract_changelog_section_variants_and_errors(self):
        sample = """# Changelog

## [Unreleased]

### Added
- Pending item

## [v0.2.0] - 2026-12-16

### Added
- Add Linux Standard and Full AppImages.

```sh
## fake heading inside code fence
# another comment
```

## [0.1.0](https://example.com/v0.1.0) - 2026-12-14

### Added
- Initial release.

[v0.2.0]: https://example.com/compare/v0.1.0...v0.2.0
[0.1.0]: https://example.com/releases/tag/v0.1.0
"""
        v020 = extract_changelog_section(sample, "v0.2.0")
        self.assertIn("#### Added", v020)
        self.assertIn("Add Linux Standard and Full AppImages.", v020)
        self.assertIn("## fake heading inside code fence", v020)
        self.assertIn("# another comment", v020)
        self.assertNotIn("Pending item", v020)
        self.assertNotIn("Initial release.", v020)

        # 不带 v 前缀与带 v 前缀均可匹配，且剥离文末引用链接定义
        v010 = extract_changelog_section(sample, "v0.1.0")
        self.assertEqual(v010, "#### Added\n- Initial release.")
        self.assertEqual(extract_changelog_section(sample, "0.1.0"), v010)

        with self.assertRaisesRegex(ValueError, "未在更新日志中找到"):
            extract_changelog_section(sample, "v9.9.9")

        with self.assertRaisesRegex(ValueError, "内容为空"):
            extract_changelog_section("## [v0.3.0] - 2026-12-20\n\n## [v0.2.0]\n- ok\n", "v0.3.0")

        with self.assertRaisesRegex(ValueError, "重复"):
            extract_changelog_section("## [v0.2.0]\n- a\n## [0.2.0]\n- b\n", "v0.2.0")

    def test_bilingual_release_notes_and_lock_marker_roundtrip(self):
        marker = encode_lock_marker(SAMPLE_LOCK)
        self.assertEqual(extract_lock_from_body(f"hello\n{marker}\nworld"), SAMPLE_LOCK)

        zh_changelog = "# 更新日志\n\n## [v0.2.0] - 2026-12-16\n\n### 新增\n- 新增双规格 Linux AppImage 安装包。\n"
        en_changelog = "# Changelog\n\n## [v0.2.0] - 2026-12-16\n\n### Added\n- Add Standard and Full Linux AppImage packages.\n"
        zh_section = extract_changelog_section(zh_changelog, "v0.2.0")
        en_section = extract_changelog_section(en_changelog, "v0.2.0")

        prev_lock = {
            "desktop": {"commit": "9" * 40},
            "emulator": {"git_tag": "v0.2.1", "commit": "8" * 40},
            "blender": {"git_tag": "v1.0.1", "commit": "4" * 40},
        }
        compare_links = build_compare_links(SAMPLE_LOCK, prev_lock)
        self.assertEqual([item[0] for item in compare_links], ["Desktop", "Emulator"])
        self.assertEqual(compare_links[1][1], "v0.2.1...v0.2.3")

        notes = render_release_notes(
            SAMPLE_LOCK,
            changelog_zh=zh_section,
            changelog_en=en_section,
            checksums=[("BBK-Cappuccino-v0.2.0-macos-arm64.dmg", "f" * 64)],
            previous_tag="v0.1.0",
            previous_lock=prev_lock,
        )
        self.assertIn("## 简体中文", notes)
        self.assertIn("## English", notes)
        zh, en = notes.split("## English")
        self.assertIn("#### 新增", zh)
        self.assertIn("新增双规格 Linux AppImage 安装包。", zh)
        self.assertIn("#### Added", en)
        self.assertIn("Add Standard and Full Linux AppImage packages.", en)
        self.assertNotRegex(en, r"[\u3400-\u9fff]")
        self.assertIn("compare/v0.1.0...v0.2.0", notes)
        self.assertIn("Desktop ([`9999999...2222222`]", notes)
        self.assertIn("Emulator ([`v0.2.1...v0.2.3`]", notes)
        self.assertNotIn("Blender ([`", notes)
        self.assertIn("BBK-Cappuccino-v0.2.0-macos-arm64.dmg", notes)
        for cpu, arch in (("x86_64", "x64"), ("aarch64", "arm64")):
            base = f"BBK-Cappuccino-v0.2.0-linux-{arch}"
            standard, full = artifact_filenames(f"{cpu}-unknown-linux-gnu", "v0.2.0")
            self.assertEqual((standard, full), (base + ".AppImage", base + "-full.AppImage"))
            self.assertIn(f"普通版** | `{standard}`", zh)
            self.assertIn(f"完整版** | `{full}`", zh)
            self.assertIn(f"Standard** | `{standard}`", en)
            self.assertIn(f"Full** | `{full}`", en)
            self.assertNotIn(f"linux-{arch}.tar.gz", notes)
        self.assertIn("xattr -cr", notes)
        self.assertEqual(extract_lock_from_body(notes), SAMPLE_LOCK)

    def test_release_notes_cli_check_generate_and_repo_changelogs(self):
        # 校验仓库自带双语 CHANGELOG 对已有发行标签 v0.1.0 可解析且英文区无中文字符
        zh_v010, en_v010 = load_bilingual_changelog("v0.1.0")
        self.assertIn("#### 新增", zh_v010)
        self.assertIn("#### Added", en_v010)
        self.assertNotRegex(en_v010, r"[\u3400-\u9fff]")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            zh_file = root / "CHANGELOG.md"
            en_file = root / "CHANGELOG.en.md"
            lock_file = root / "release.lock.json"
            out_file = root / "release-notes.md"
            zh_file.write_text("# 更新日志\n\n## [v0.2.0] - 2026-12-16\n\n### 修复\n- 修复图标。\n", encoding="utf-8")
            en_file.write_text("# Changelog\n\n## [v0.2.0] - 2026-12-16\n\n### Fixed\n- Fix app icon.\n", encoding="utf-8")
            lock_file.write_text(json.dumps(SAMPLE_LOCK), encoding="utf-8")

            release_notes_main([
                "check-changelog", "v0.2.0",
                "--changelog-zh", str(zh_file),
                "--changelog-en", str(en_file),
            ])
            release_notes_main([
                "generate", str(lock_file),
                "--changelog-zh", str(zh_file),
                "--changelog-en", str(en_file),
                "--no-gh",
                "--output", str(out_file),
            ])
            generated = out_file.read_text(encoding="utf-8")
            self.assertIn("修复图标。", generated)
            self.assertIn("Fix app icon.", generated)

            with self.assertRaises(SystemExit):
                release_notes_main([
                    "check-changelog", "v9.9.9",
                    "--changelog-zh", str(zh_file),
                    "--changelog-en", str(en_file),
                ])

            # 模拟 Windows runner 默认 cp1252 控制台编码，确保中文日志输出不会抛出 UnicodeEncodeError
            buf = io.BytesIO()
            cp1252_stdout = io.TextIOWrapper(buf, encoding="cp1252", errors="strict")
            with patch.object(sys, "stdout", cp1252_stdout):
                release_notes_main([
                    "check-changelog", "v0.2.0",
                    "--changelog-zh", str(zh_file),
                    "--changelog-en", str(en_file),
                ])
                cp1252_stdout.flush()
            self.assertIn("v0.2.0", buf.getvalue().decode("utf-8"))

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

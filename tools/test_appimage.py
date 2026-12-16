# SPDX-License-Identifier: GPL-3.0-or-later
"""覆盖 Linux 发行包身份、图标、工具摘要和架构边界。"""

import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from appimage import TOOLS, desktop_files, fetch, package_appimage


class AppImageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def test_tool_hashes_cover_both_builders(self):
        for _, _, hashes in TOOLS.values():
            self.assertEqual(set(hashes), {"aarch64", "x86_64"})
            for digest in hashes.values():
                self.assertRegex(digest, r"^[a-f0-9]{64}$")

    def test_verify_download_and_cache_before_execution(self):
        source = self.root / "source"
        source.write_bytes(b"tool")
        cache = self.root / "cache"
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            fetch(cache, "tool", source.as_uri(), "0" * 64)
        self.assertFalse((cache / "tool").exists())
        digest = hashlib.sha256(b"tool").hexdigest()
        artifact = fetch(cache, "tool", source.as_uri(), digest)
        artifact.write_bytes(b"modified")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            fetch(cache, "tool", source.as_uri(), digest)

    @patch("appimage.platform.machine", return_value="x86_64")
    @patch("appimage.platform.system", return_value="Linux")
    def test_no_cross_packaging(self, *_):
        with self.assertRaisesRegex(ValueError, "aarch64"):
            package_appimage(self.root, None, None, "aarch64-unknown-linux-gnu", None, None, "")

    @unittest.skipIf(os.name == "nt", "AppDir 需要 Unix 符号链接")
    def test_appdir_metadata_and_icons(self):
        icons = self.root / "icons"
        icons.mkdir()
        for name in ("32x32", "128x128", "128x128@2x", "icon"):
            (icons / f"{name}.png").write_bytes(name.encode())
        appdir = self.root / "BBK.AppDir"
        identifier = "io.github.rainafterlabs.bbk-cappuccino"
        entry = desktop_files(appdir, icons, {"identifier": identifier, "productName": "BBK Cappuccino"})
        self.assertEqual(entry.name, identifier + ".desktop")
        self.assertEqual((appdir / entry.name).resolve(), entry.resolve())
        self.assertFalse(os.readlink(appdir / entry.name).startswith("/"))
        for line in ("Exec=bbk-cappuccino-desktop", f"Icon={identifier}", f"StartupWMClass={identifier}"):
            self.assertIn(line, entry.read_text(encoding="utf-8").splitlines())
        self.assertTrue(os.access(appdir / "AppRun", os.X_OK))
        self.assertEqual((appdir / ".DirIcon").read_bytes(), b"icon")
        self.assertEqual(len(list(appdir.glob("usr/share/icons/hicolor/*/apps/*.png"))), 4)
        full = self.root / "Full.AppDir"
        full_entry = desktop_files(full, icons, {"identifier": identifier, "productName": "BBK Cappuccino"}, full=True)
        self.assertEqual(entry.read_bytes(), full_entry.read_bytes())
        self.assertEqual((full / ".DirIcon").read_bytes(), b"icon")
        self.assertIn("-full.AppImage", (appdir / "AppRun").read_text(encoding="utf-8"))
        self.assertIn("WEBKIT_INJECTED_BUNDLE_PATH", (full / "AppRun").read_text(encoding="utf-8"))

    @unittest.skipUnless(sys.platform.startswith("linux"), "普通版启动脚本仅适用于 Linux")
    def test_standard_checks_libraries_and_forwards_arguments(self):
        app = self.root / "usr/bin/bbk-cappuccino-desktop"
        app.parent.mkdir(parents=True)
        app.write_text('#!/bin/sh\nprintf "%s\\n" "$@"\n')
        app.chmod(0o755)
        probe = self.root / "ldd"
        probe.write_text('#!/bin/sh\necho "$RESULT"\n')
        probe.chmod(0o755)
        launcher = Path(__file__).with_name("AppRun-standard.sh")
        env = {"APPDIR": str(self.root), "PATH": f"{self.root}:/usr/bin:/bin"}

        def launch(result, lang):
            return subprocess.run(["sh", launcher, "a b", "c"], capture_output=True, text=True,
                                  env={**env, "RESULT": result, "LANG": lang})

        ok = launch("libgtk-3.so => /usr/lib/libgtk-3.so", "C")
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertEqual(ok.stdout, "a b\nc\n")
        for locale, problem, hint in [("zh_CN.UTF-8", "libwebkit.so => not found", "普通版"),
                                      ("C", "libwebkit.so: version 'X' not found", "standard build")]:
            result = launch(problem, locale)
            self.assertEqual(result.returncode, 1)
            self.assertFalse(result.stdout)
            self.assertIn(hint, result.stderr)
            self.assertIn("-full.AppImage", result.stderr)
            self.assertIn("libwebkit.so", result.stderr)

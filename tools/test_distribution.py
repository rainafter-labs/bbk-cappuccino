# SPDX-License-Identifier: GPL-3.0-or-later
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from distribution import check_sidecar, check_sources, notice, verify_checksum


class DistributionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.pin = {"commit": "a" * 40, "version": "0.2.1"}
        self.sources = self.root / "SOURCES"
        self.sources.mkdir()
        for name in ("emulator.tar.gz", "unicorn-2.tar.gz"):
            (self.sources / name).write_bytes(b"source")
        digest = hashlib.sha256(b"source").hexdigest()
        (self.sources / "SHA256SUMS").write_text("".join(
            f"{digest}  {p.name}\n" for p in self.sources.glob("*.gz")
        ))

    def test_slim_sidecar_without_embedded_sources_is_accepted(self):
        slim = self.root / "slim"
        slim.mkdir()
        (slim / "sidecar.json").write_text(json.dumps({
            "git_sha": self.pin["commit"], "version": "0.2.1", "target_triple": "linux"
        }))
        for rel, content in (
            ("LICENSE", "GPL-2.0-only"),
            ("LICENSES/Python.txt", "PSF"),
            ("LICENSES/unicorn/COPYING", "GPL-2.0"),
            ("THIRD-PARTY-NOTICES.md", "# notices"),
            ("SOURCE.md", f"commit {self.pin['commit']} unicorn-2.1.4.tar.gz"),
        ):
            p = slim / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")
        self.assertEqual(check_sidecar(slim, self.pin, "linux"), slim)

        (slim / "SOURCE.md").write_text("incomplete", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "SOURCE.md"):
            check_sidecar(slim, self.pin, "linux")

    def test_sources_require_all_hashes_and_reject_substitution(self):
        check_sources(self.sources)
        (self.sources / "emulator.tar.gz").write_bytes(b"other")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            check_sources(self.sources)

    def test_missing_unicorn_or_unsafe_name(self):
        (self.sources / "unicorn-2.tar.gz").unlink()
        with self.assertRaises(ValueError):
            check_sources(self.sources)
        (self.sources / "SHA256SUMS").write_text("a" * 64 + "  ../outside\n")
        with self.assertRaises(ValueError):
            check_sources(self.sources)

    def test_reject_missing_notices_and_unlocked_commit(self):
        meta = self.root / "sidecar.json"
        meta.write_text(json.dumps({"git_sha": self.pin["commit"], "version": "0.2.1", "target_triple": "linux"}))
        with self.assertRaisesRegex(ValueError, "LICENSE"):
            check_sidecar(self.root, self.pin, "linux")
        with self.assertRaisesRegex(ValueError, "Sidecar"):
            check_sidecar(self.root, dict(self.pin, commit="b" * 40), "linux")

    def test_tampered_crate(self):
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            verify_checksum(self.sources / "emulator.tar.gz", "0" * 64)

    def test_missing_or_changed_license_needs_review(self):
        for name, expression in (("unknown", "MIT"), ("maath", "ISC")):
            with self.assertRaisesRegex(ValueError, "许可正文"):
                notice([], self.root, self.sources, name, "1", expression, "", "")
        lines = []
        notice(lines, self.root, self.sources, "maath", "1", "MIT", "", "")
        self.assertIn("LICENSES/MIT.txt", lines[0])
